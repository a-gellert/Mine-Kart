#!/usr/bin/env python3
"""
Сборка «Лапы на руль» (Turbo Paws) для веба.

  python tools/kart/build.py bridge            Яндекс Игры, CrazyGames, VK (Playgama Bridge) -> dist/web/bridge
  python tools/kart/build.py poki              Poki (Poki SDK)                               -> dist/web/poki
  ... --debug                             отладочная сборка                             -> dist/web/<площадка>_debug
  ... --bench                             релизный движок с командами проверок, для замера FPS -> dist/web/<площадка>_bench
  ... --zip                               ещё и архив для загрузки, index.html в корне
  ... --stage=имя                         своя папка сборки и dist/web/<имя>: можно собирать параллельно
  ... --onefile                           все трассы внутри основного архива, без packs/
  ... --main=/scenes/viewer/viewer.collection   другая стартовая коллекция (осмотр моделей)

Проект копируется в отдельную папку, и там правятся зависимости и HTML-шаблон: game.project репозитория
не меняется, открытый редактор Defold не мешает, повторная сборка пересобирает только изменившееся.
Трассы, кроме первой, лежат отдельно: packs/<трасса>.zip рядом с index.html, игра докачивает их сама
(src/view/packs.lua). Ресурсы берутся у Bob несжатыми: пакеты сжимаются в zip, а части основного архива в gzip
(<часть>.z), страница распаковывает их сама (webres/web/kart_load.js). Это на четверть меньше, чем LZ4 движка.
Атласы меню в архиве заменены крошечными заготовками, настоящие лежат рядом в WebP (atlas/), нужен ffmpeg.
Defold ищется в DEFOLD_HOME и обычных местах установки.
"""
import glob
import gzip
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zipfile

import tracks

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEPS = []
TARGETS = {
    "bridge": {
        "template": "/webres/web/engine_template.html",
        "dep": "https://github.com/playgama/bridge-defold/archive/refs/tags/v2.5.0.zip",
        "zip": "turbo_paws_yandex.zip",
        "must": ["playgama-bridge.js", "dmloader.js", "canvas-container", "/*kart-load*/", "kartReady"],
        "never": ["poki-sdk"],
        "drop": ["poki_template.html", "engine_template.html", "kart_load.js", ".gitattributes"],
    },
    "poki": {
        "template": "/webres/web/poki_template.html",
        "dep": "https://github.com/defold/extension-poki-sdk/archive/3e0c3296e6c4a27b99387d9c54d06626daa94b89.zip",
        "zip": "turbo_paws_poki.zip",
        "stub": "bridge/bridge.lua",
        "must": ["poki-sdk.js", "PokiSDK.init()", "dmloader.js", "poki-sdk-setup", "/*kart-load*/"],
        "never": ["playgama-bridge.js"],
        "drop": ["poki_template.html", "engine_template.html", "kart_load.js", "playgama-bridge-config.json", ".gitattributes"],
    },
}
SKIP = {".git", ".internal", "build", "dist", "bundle", "tools", "docs", "store", "store_assets", "release_build", "captures", ".agents"}


ATLAS = {"ui": (16, ["-lossless", "1"]), "icons": (64, ["-quality", "88", "-preset", "drawing"])}  # до скольки точек ужать в архиве (таких картинок в игре больше нет), как сжать


def find_defold():
    places = [os.environ.get("DEFOLD_HOME"), "D:/Programs/Defold", "C:/Program Files (x86)/Defold",
              "C:/Program Files/Defold", os.path.join(os.environ.get("LOCALAPPDATA", ""), "Defold")]
    for home in filter(None, places):
        java = glob.glob(os.path.join(home, "packages", "jdk-*", "bin", "java.exe"))
        jar = glob.glob(os.path.join(home, "packages", "defold-*.jar"))
        if java and jar:
            return java[0], jar[0]
    sys.exit("Defold не найден. Укажите папку установки в переменной DEFOLD_HOME.")


def sync(src, dst):
    """Копия проекта: переписываются только изменившиеся файлы, лишние удаляются."""
    seen = set()
    for base, dirs, files in os.walk(src):
        rel = os.path.relpath(base, src)
        if rel == ".":
            dirs[:] = [d for d in dirs if d not in SKIP]
        for name in files:
            path = os.path.normpath(os.path.join(rel, name))
            if rel == "." and name != "game.project":
                continue
            seen.add(path)
            a, b = os.path.join(src, path), os.path.join(dst, path)
            sa = os.stat(a)
            if os.path.exists(b):
                sb = os.stat(b)
                if sb.st_size == sa.st_size and int(sb.st_mtime) == int(sa.st_mtime):
                    continue
            os.makedirs(os.path.dirname(b), exist_ok=True)
            shutil.copy2(a, b)
    for base, dirs, files in os.walk(dst):
        rel = os.path.relpath(base, dst)
        if rel == ".":
            dirs[:] = [d for d in dirs if d not in SKIP]
        for name in files:
            path = os.path.normpath(os.path.join(rel, name))
            if path not in seen and path not in ("game.project", "packs.zip"):  # packs.zip: движок не делает его заново, если ничего не менялось
                os.remove(os.path.join(dst, path))


def packs_version(stage):
    """Меняется вместе с содержимым трасс: браузер не возьмёт старый пакет из кеша."""
    h = hashlib.sha1()
    for base, dirs, files in os.walk(os.path.join(stage, "art")):
        dirs.sort()
        for f in sorted(files):
            h.update(open(os.path.join(base, f), "rb").read())
    return h.hexdigest()[:10]


def configure(stage, target, bench=False, main=None, packs=True, compress=True):
    path = os.path.join(stage, "game.project")
    text = open(os.path.join(ROOT, "game.project"), encoding="utf-8").read()
    text = re.sub(r"htmlfile\s*=[^\r\n]*", "htmlfile = " + target["template"], text)
    text = re.sub(r"dependencies#\d+\s*=[^\r\n]*\r?\n", "", text)
    deps = "".join("dependencies#%d = %s\n" % (i, d) for i, d in enumerate(DEPS + [target["dep"]]))
    text = text.replace("[project]\n", "[project]\n" + deps, 1)
    if target.get("stub"):
        # The code asks for the Bridge by name and Bob wants to find every module it reads about.
        stub = os.path.join(stage, *target["stub"].split("/"))
        os.makedirs(os.path.dirname(stub), exist_ok=True)
        open(stub, "w", encoding="utf-8", newline="\n").write("return false\n")
    if packs:
        text = re.sub(r"custom_resources\s*=[^\r\n]*", "custom_resources = /art/thumbs,/art/light/%s.jpg" % tracks.BASE, text)
        text += "\n[liveupdate]\nsettings = /liveupdate.settings\nenabled = 1\n\n[packs]\nversion = %s\n" % packs_version(stage)
        open(os.path.join(stage, "liveupdate.settings"), "w", newline="\n").write(
            "[liveupdate]\nmode = Zip\nzip-filepath = %s\nzip-filename = packs\nsave-zip-in-bundle-folder = 0\n" % stage.replace("\\", "/"))
    text = re.sub(r"compress_archive\s*=[^\r\n]*\r?\n", "", text)
    text = text.replace("[project]\n", "[project]\ncompress_archive = %d\n" % compress, 1)
    if bench:
        text += "\n[game]\nbench = 1\n"
    if main:
        text = re.sub(r"main_collection\s*=[^\r\n]*", "main_collection = " + main.replace(".collection", ".collectionc"), text)
    open(path, "w", encoding="utf-8", newline="\n").write(text)


def libs_ready(stage, target):
    """Библиотеки уже скачаны? Имя файла начинается с SHA-1 адреса."""
    lib = os.path.join(stage, ".internal", "lib")
    os.makedirs(lib, exist_ok=True)
    ready = True
    for url in DEPS + [target["dep"]]:
        prefix = hashlib.sha1(url.encode()).hexdigest()
        if glob.glob(os.path.join(lib, prefix + "-*.zip")):
            continue
        found = glob.glob(os.path.join(ROOT, ".internal", "lib", prefix + "-*.zip"))
        if found:
            shutil.copy2(found[0], lib)
        else:
            ready = False
    return ready


def split_packs(stage, dest):
    """Общий архив докачки -> по одному на трассу: список ресурсов (манифест) целиком, файлы только свои."""
    graph = json.load(open(os.path.join(stage, "build", "default", "game.graph.json"), encoding="utf-8"))
    nodes = {n["path"]: n for n in graph}
    os.makedirs(os.path.join(dest, "packs"), exist_ok=True)
    made = []
    with zipfile.ZipFile(os.path.join(stage, "packs.zip")) as z:
        names = {n.strip("/"): n for n in z.namelist()}
        manifest = [n for n in names if n.endswith("dmanifest")]
        for t in tracks.ready():
            if t == tracks.BASE:
                continue
            mine, todo = set(), ["/app/tracks/%s.collectionc" % t]
            while todo:
                p = todo.pop()
                if p in mine or p not in nodes:
                    continue
                mine.add(p)
                todo += nodes[p].get("children", [])
            files = sorted({names[nodes[p]["hexDigest"]] for p in mine if nodes[p].get("hexDigest") in names})
            if not files:
                sys.exit("Пустой пакет трассы " + t)
            path = os.path.join(stage, t + ".zip")  # без сжатия: его делает squeeze.js
            with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as out:
                for n in [names[m] for m in manifest] + files:
                    out.writestr(zipfile.ZipInfo(n.strip("/")), z.read(n), zipfile.ZIP_STORED)
                out.write(os.path.join(stage, "art", "light", t + ".jpg"), "art/light/%s.jpg" % t, zipfile.ZIP_STORED)
            made.append((path, os.path.join(dest, "packs", t + ".z")))
    return made


def squeeze(pairs):
    """Файлы -> .z (tools/kart/squeeze.js), по нескольку сразу."""
    pairs = sorted(pairs, key=lambda q: -os.path.getsize(q[0]))
    lanes = [pairs[i::4] for i in range(4)]
    jobs = [subprocess.Popen(["node", os.path.join(ROOT, "tools", "kart", "squeeze.js"), *[p for q in lane for p in q]], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
            for lane in lanes if lane]
    for j in jobs:
        text = j.communicate()[0]
        if j.returncode:
            sys.exit("squeeze.js: " + text)
        print("".join("  %s\n" % l for l in text.splitlines() if not l.startswith("game")), end="")


def profiles(stage, tiny):
    """Настройки картинок: настоящие атласы или заготовки вместо них."""
    text = open(os.path.join(ROOT, "art", "game.texture_profiles"), encoding="utf-8").read()
    if tiny:
        one = 'profiles {\n  name: "tiny_%s"\n  platforms {\n    os: OS_ID_GENERIC\n    formats {\n      format: TEXTURE_FORMAT_RGBA\n      compressor: "Uncompressed"\n      compressor_preset: "UNCOMPRESSED"\n    }\n    mipmaps: false\n    max_texture_size: %d\n  }\n}\n'
        text = "".join('path_settings {\n  path: "/art/ui/%s.atlas"\n  profile: "tiny_%s"\n}\n' % (n, n) for n in ATLAS) + text + "".join(one % (n, q[0]) for n, q in ATLAS.items())
    open(os.path.join(stage, "art", "game.texture_profiles"), "w", encoding="utf-8", newline="\n").write(text)


def texture(path):
    """Ширина, высота и точки из собранной движком картинки."""
    d = open(path, "rb").read()
    n = struct.unpack("<I", d[:4])[0]
    q, at = [], 6
    while len(q) < 2:  # заголовок начинается с ширины и высоты
        at, v, shift = at + 1, 0, 0
        while True:
            v |= (d[at] & 127) << shift
            at, shift = at + 1, shift + 7
            if not d[at - 1] & 128:
                break
        q.append(v)
    return q[0], q[1], d[4 + n:]


def atlases(stage, bob):
    """Настоящие атласы в WebP. Картинки раскладывает движок, поэтому точки берутся из его сборки; хранятся, пока не изменится art/ui."""
    h = hashlib.sha1(repr(ATLAS).encode())
    for base, dirs, files in os.walk(os.path.join(ROOT, "art", "ui")):
        dirs.sort()
        for f in sorted(files):
            h.update(f.encode() + open(os.path.join(base, f), "rb").read())
    cache = os.path.join(ROOT, "dist", "atlas", h.hexdigest()[:12])
    if not os.path.exists(os.path.join(cache, "ok")):
        os.makedirs(cache, exist_ok=True)
        profiles(stage, False)
        bob(os.path.join(stage, "full"), "build")
        for n, (_, how) in ATLAS.items():
            w, hh, px = texture(os.path.join(stage, "build", "default", "art", "ui", n + ".texturec"))
            if len(px) != w * hh * 4:
                sys.exit("Атлас %s: %d байт вместо %d" % (n, len(px), w * hh * 4))
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "%dx%d" % (w, hh), "-i", "-", "-vf", "format=gbrap,unpremultiply=inplace=1,format=bgra",
                            "-c:v", "libwebp", "-compression_level", "6", *how, os.path.join(cache, n + ".webp")], input=px, check=True)
        open(os.path.join(cache, "ok"), "w").close()
    profiles(stage, True)
    return cache


def scrambled(stage):
    """Зашифрован ли код в архиве. Defold шифрует скрипты, которые собрал заново, а нетронутые кладёт как есть.
    Ключ у шифра общий для всех игр, пользы от него нет, а сжать зашифрованное нельзя: это лишние 0,45 МБ."""
    arci = open(os.path.join(stage, "build", "default", "game.arci"), "rb").read()
    count, first = struct.unpack(">II", arci[16:24])
    return any(struct.unpack(">I", arci[first + i * 16:first + i * 16 + 4])[0] & 0x10000000 for i in range(count))


def recut(arc, about):
    """Режет архив между файлами: Defold режет ровно по 2 МБ, и модель, попавшая на стык, сжимается вдвое хуже."""
    arci = b"".join(open(os.path.join(arc, q["name"]), "rb").read() for f in about["content"] if f["name"].endswith(".arci") for q in f["pieces"])
    count, first = struct.unpack(">II", arci[16:24])
    starts = sorted(struct.unpack(">I", arci[first + i * 16 + 4:first + i * 16 + 8])[0] for i in range(count))  # запись: флаги, место, размер, сжатый размер
    if starts[0] != 0 or starts[len(starts) // 2] < 100000:
        sys.exit("Опись архива устроена иначе: %s" % starts[:4])
    for f in about["content"]:
        if not f["name"].endswith(".arcd"):
            continue
        data = b"".join(open(os.path.join(arc, q["name"]), "rb").read() for q in f["pieces"])
        for q in f["pieces"]:
            os.remove(os.path.join(arc, q["name"]))
        cuts = [0]
        for at in starts:
            if at - cuts[-1] >= 1900000:
                cuts.append(at)
        f["pieces"] = [{"name": "game%d.arcd" % i, "offset": at} for i, at in enumerate(cuts)]
        for q, end in zip(f["pieces"], cuts[1:] + [len(data)]):
            open(os.path.join(arc, q["name"]), "wb").write(data[q["offset"]:end])


def finish(stage, dest, cache, pairs):
    """Части архива и пакеты трасс -> <имя>.z, движок -> .z, картинки меню рядом, списки в страницу."""
    exe = os.path.splitext(os.path.basename(glob.glob(os.path.join(dest, "*.wasm"))[0]))[0]
    arc = os.path.join(dest, "archive")
    about = json.load(open(os.path.join(arc, "archive_files.json"), encoding="utf-8"))
    recut(arc, about)
    packed, files, keys = {}, {}, {}
    for f in about["content"]:
        for q in f["pieces"]:
            packed["archive/" + q["name"]] = 0
    here = [(os.path.join(dest, *n.split("/")), os.path.join(dest, *n.split("/")) + ".z") for n in packed]
    squeeze(here + pairs)
    for n, (path, z) in zip(packed, here):
        os.remove(path)
        packed[n] = os.path.getsize(z)
    wasm = os.path.join(dest, exe + ".wasm")
    open(wasm + ".z", "wb").write(gzip.compress(open(wasm, "rb").read(), 9, mtime=0))
    os.remove(wasm)
    os.remove(os.path.join(arc, "archive_files.json"))
    os.makedirs(os.path.join(dest, "atlas"), exist_ok=True)
    built = os.path.join(stage, "build", "default")
    for n in ATLAS:
        shutil.copy2(os.path.join(cache, n + ".webp"), os.path.join(dest, "atlas"))
        files["atlas/%s.webp" % n] = os.path.getsize(os.path.join(cache, n + ".webp"))
        keys["%dx%d" % texture(os.path.join(built, "art", "ui", n + ".texturec"))[:2]] = "atlas/%s.webp" % n
    if len(keys) != len(ATLAS):
        sys.exit("Заготовки атласов одного размера: %s" % keys)
    for p in glob.glob(os.path.join(built, "**", "*.texturec"), recursive=True):
        size = "%dx%d" % texture(p)[:2]
        if size in keys and os.path.basename(p)[:-9] not in ATLAS:
            sys.exit("Картинка %s того же размера, что заготовка атласа: %s" % (p, size))
    js = open(os.path.join(ROOT, "webres", "web", "kart_load.js"), encoding="utf-8").read().replace("{{exe-name}}", exe)
    dump = lambda q: json.dumps(q, separators=(",", ":"))
    for mark, value in (("'/*archive*/'", dump(dump(about))), ("{/*packed*/}", dump(packed)), ("{/*files*/}", dump(files)), ("{/*atlases*/}", dump(keys)),
                        ("/*wasm*/1200000", str(os.path.getsize(wasm + ".z")))):
        if mark not in js:
            sys.exit("В kart_load.js нет «%s»" % mark)
        js = js.replace(mark, value)
    page = os.path.join(dest, "index.html")
    html = open(page, encoding="utf-8").read().replace("/*kart-load*/", js)
    open(page, "w", encoding="utf-8", newline="\n").write(html)


def main():
    args = sys.argv[1:]
    names = [a for a in args if not a.startswith("--")]
    if len(names) != 1 or names[0] not in TARGETS:
        sys.exit(__doc__)
    name, debug, bench = names[0], "--debug" in args, "--bench" in args
    if bench and "--zip" in args:
        sys.exit("Замерную сборку не выкладывают: --bench без --zip")
    target = TARGETS[name]
    tracks.main()  # the lists of parts follow the folders art/tracks
    opt = dict(a[2:].split("=", 1) for a in args if a.startswith("--") and "=" in a)
    java, jar = find_defold()
    start = time.time()

    stage = os.path.join(tempfile.gettempdir(), "coco-kart-build", opt.get("stage", name))
    os.makedirs(stage, exist_ok=True)
    sync(ROOT, stage)
    packs = "--onefile" not in args and not opt.get("main")
    configure(stage, target, bench, opt.get("main"), packs, compress=False)
    out = os.path.join(stage, "dist")
    shutil.rmtree(out, ignore_errors=True)
    base = [java, "-cp", jar, "com.dynamo.bob.Bob", "--root", stage, "--platform", "wasm-web",
            "--architectures", "wasm-web", "--archive", "--texture-compression", "true", "--variant", "debug" if debug else "release",
            "--liveupdate", "yes" if packs else "no"]

    def bob(folder, *steps):
        res = subprocess.run(base + ["--bundle-output", folder] + list(steps), cwd=stage, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode != 0:
            print((res.stdout + "\n" + res.stderr)[-6000:])
            sys.exit("Сборка не прошла, код %d" % res.returncode)

    if not libs_ready(stage, target):
        bob(out, "resolve")
    cache = atlases(stage, bob)
    bob(out, *(["--build-report-json", os.path.join(stage, "report.json")] if "--report" in args else []),
        "build", "bundle")
    if scrambled(stage):
        # второй проход: скрипты уже собраны, архив складывается заново
        for f in glob.glob(os.path.join(stage, "build", "default", "game.*")):
            os.remove(f)
        shutil.rmtree(out, ignore_errors=True)
        bob(out, "build", "bundle")
        if scrambled(stage):
            sys.exit("Код в архиве остался зашифрованным")

    index = glob.glob(os.path.join(out, "*", "index.html"))
    if not index:
        sys.exit("В сборке нет index.html")
    html = open(index[0], encoding="utf-8").read()
    for text in target["must"]:
        if text not in html:
            sys.exit("В index.html нет «%s»" % text)
    for text in target["never"]:
        if text in html:
            sys.exit("В index.html лишнее: «%s»" % text)

    dest = os.path.join(ROOT, "dist", "web", opt.get("stage") or name + ("_debug" if debug else "_bench" if bench else ""))
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(os.path.dirname(index[0]), dest)
    for extra in target["drop"]:
        if os.path.exists(os.path.join(dest, extra)):
            os.remove(os.path.join(dest, extra))
    finish(stage, dest, cache, split_packs(stage, dest) if packs else [])
    files = [os.path.join(b, f) for b, _, fs in os.walk(dest) for f in fs]
    size = lambda list_: sum(map(os.path.getsize, list_)) / 1048576
    print("%s: %.1f МБ, до первой гонки %.1f МБ, %.0f с" % (dest, size(files), size([f for f in files if os.sep + "packs" + os.sep not in f]), time.time() - start))

    if "--zip" in args:
        path = os.path.join(ROOT, target["zip"])
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for f in sorted(files):
                z.write(f, os.path.relpath(f, dest).replace("\\", "/"))
        print("%s: %.2f МБ" % (path, os.path.getsize(path) / 1048576))


if __name__ == "__main__":
    main()
