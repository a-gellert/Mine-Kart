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
(src/view/packs.lua). Поэтому Bob запускается дважды: основной архив сжат LZ4, а для пакетов ресурсы берутся
несжатыми и сжимаются в zip, это на треть меньше.
Defold ищется в DEFOLD_HOME и обычных местах установки.
"""
import glob
import hashlib
import json
import os
import re
import shutil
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
        "must": ["playgama-bridge.js", "dmloader.js", "canvas-container"],
        "never": ["poki-sdk"],
        "drop": ["poki_template.html", "engine_template.html", ".gitattributes"],
    },
    "poki": {
        "template": "/webres/web/poki_template.html",
        "dep": "https://github.com/defold/extension-poki-sdk/archive/3e0c3296e6c4a27b99387d9c54d06626daa94b89.zip",
        "zip": "turbo_paws_poki.zip",
        "stub": "bridge/bridge.lua",
        "must": ["poki-sdk.js", "PokiSDK.init()", "dmloader.js", "poki-sdk-setup"],
        "never": ["playgama-bridge.js"],
        "drop": ["poki_template.html", "engine_template.html", "playgama-bridge-config.json", ".gitattributes"],
    },
}
SKIP = {".git", ".internal", "build", "dist", "bundle", "tools", "docs", "store", "store_assets", "release_build", "captures", ".agents"}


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
            if path not in seen and path != "game.project":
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
            path = os.path.join(dest, "packs", t + ".zip")
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as out:
                for n in [names[m] for m in manifest] + files:
                    out.writestr(zipfile.ZipInfo(n.strip("/")), z.read(n), zipfile.ZIP_DEFLATED, 9)
                out.write(os.path.join(stage, "art", "light", t + ".jpg"), "art/light/%s.jpg" % t, zipfile.ZIP_STORED)
            print("  packs/%s.zip: %.2f МБ, файлов %d" % (t, os.path.getsize(path) / 1048576, len(files)))


def main():
    args = sys.argv[1:]
    names = [a for a in args if not a.startswith("--")]
    if len(names) != 1 or names[0] not in TARGETS:
        sys.exit(__doc__)
    name, debug, bench = names[0], "--debug" in args, "--bench" in args
    if bench and "--zip" in args:
        sys.exit("Замерную сборку не выкладывают: --bench без --zip")
    target = TARGETS[name]
    opt = dict(a[2:].split("=", 1) for a in args if a.startswith("--") and "=" in a)
    java, jar = find_defold()
    start = time.time()

    stage = os.path.join(tempfile.gettempdir(), "coco-kart-build", opt.get("stage", name))
    os.makedirs(stage, exist_ok=True)
    sync(ROOT, stage)
    packs = "--onefile" not in args and not opt.get("main")
    configure(stage, target, bench, opt.get("main"), packs)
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

    bob(out, *(["--build-report-json", os.path.join(stage, "report.json")] if "--report" in args else []),
        *([] if libs_ready(stage, target) else ["resolve"]), "build", "bundle")
    if packs:
        configure(stage, target, bench, opt.get("main"), packs, compress=False)
        bob(os.path.join(stage, "raw"), "build", "bundle")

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
    if packs:
        split_packs(stage, dest)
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
