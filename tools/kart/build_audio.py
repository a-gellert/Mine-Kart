#!/usr/bin/env python3
"""Собирает art/audio/*.ogg и art/audio/CREDITS.md из скачанных записей CC0.

    python -B tools/kart/build_audio.py <папка с записями> [имя ...]

В папке — по каталогу на запись (имя = slug на OpenGameArt или fs_<номер> на freesound).
Внутри каталога — скачанные файлы (zip распакованы в x/) и _meta.json: {"url", "author", "lic"}.
Нужны только Python и ffmpeg. Содержимое записей только читается.
"""
import array, concurrent.futures as cf, json, math, os, re, subprocess, sys, tempfile, wave

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "art", "audio")
SRC = os.path.abspath(sys.argv[1])
ONLY = sys.argv[2:]
SR = 32000          # звуки: моно 32 кГц
MSR = 44100         # музыка: стерео 44.1 кГц
PEAK_SFX, PEAK_MUS = -1.5, -2.0
MUSIC_LUFS = -15.0

# ---------- короткие имена файлов ----------
def B(n): return "100-cc0-sfx/x/%s.ogg" % n
def B2(n): return "100-cc0-sfx-2/x/sfx100v2_%s.ogg" % n
def WAT(n): return "40-cc0-water-splash-slime-sfx/x/%s.ogg" % n
def HIT(n): return "75-cc0-breaking-falling-hit-sfx/x/bfh1_%s.ogg" % n
def DIG(n): return "63-digital-sound-effects-lasers-phasers-space-etc/x/%s.mp3" % n
def UI(n): return "ui-sound-effects-button-clicks-user-feedback-notifications/x/ui_wav/%s.wav" % n
def KI(n): return "interface-sounds/x/Audio/%s.ogg" % n
def JG(k, n): return "85-short-music-jingles/x/OGG/jingles_%s/jingles_%s%02d.ogg" % (k, k, n)
def FS(i): return "fs_%d/a.mp3" % i
def MAG(n): return "magic-spell-sfx/%s.ogg" % n
def RPG(n): return "rpg-sound-pack/x/RPG Sound Pack/%s.wav" % n
def MECH(n): return "mechanical-sounds/%s.wav" % n
def SW(n): return "swishes-sound-pack/x/swishes/swish-%d.wav" % n
DING = UI("Ding")
SPARK = "electricity-sound-effects-0/continuousspark.wav"
BOING = "boings/bung_01.mp3"
BOING2 = "boings/bing_02.mp3"
WHISTLE = FS(497093)
GULL = "solo-seagull-sound-effects/Seagull Ambient 3.wav"
ICE = "ice-breakingshattering/x/IceShatters/LedasLuzta%s.ogg"


def L(f, speed=1.0, vol=1.0, at=0, flt="", ss=None, dur=None, fade=None):
    """Слой: файл, скорость, громкость (после выравнивания пика), задержка мс, фильтр, начало и длина в источнике."""
    return dict(f=f, speed=speed, vol=vol, at=at, flt=flt, ss=ss, dur=dur, fade=fade)


# имя: (длина, с; слои)
S = {
    "boost": (0.8, [L("thruster/space_ship_0.ogg", 1.35, 0.9, flt="highpass=f=150", ss=0.7), L(SW(9), 0.75, 0.8), L(DIG("phaserUp4"), 0.9, 0.28)]),
    "boost_big": (1.3, [L("thruster/space_ship_0.ogg", 1.05, 1.0, ss=0.7), L("25-cc0-bang-firework-sfx/x/cannon_02.ogg", 1.1, 0.8, flt="lowpass=f=2500", dur=0.7),
                        L(SW(9), 0.55, 0.8), L(DIG("phaserUp6"), 0.8, 0.3, 60), L(MAG("magical_5"), 1.1, 0.25, 150)]),
    "spark1": (0.24, [L(DIG("phaserUp2"), 1.15, 0.8, dur=0.24), L(SPARK, 1.0, 0.7)]),
    "spark2": (0.30, [L(DIG("phaserUp2"), 1.45, 0.8, dur=0.3), L(SPARK, 1.2, 0.7), L(DING, 1.2, 0.35, 60)]),
    "spark3": (0.45, [L(DIG("phaserUp2"), 1.8, 0.8, dur=0.3), L(SPARK, 1.4, 0.7), L(DING, 1.5, 0.45, 60), L(DING, 2.0, 0.35, 130)]),
    "hop": (0.22, [L(BOING2, 1.35, 0.8), L(SW(3), 1.2, 0.5)]),
    "land": (0.28, [L(B2("hit_01"), 0.8, 1.0, flt="lowpass=f=2500"), L(RPG("inventory/cloth-heavy"), 1.0, 0.4)]),
    "bump": (0.32, [L(BOING, 0.9, 1.0), L(HIT("hit_02"), 0.85, 0.5, flt="lowpass=f=2000")]),
    "crash": (0.75, [L(HIT("wood_breaking_01"), 0.95, 0.8), L(B("slam_04"), 0.85, 1.0), L(HIT("metal_hit_02"), 0.9, 0.45, 20)]),
    "spinout": (1.15, [L(WHISTLE, 1.1, 0.75), L(FS(752837), 1.15, 0.5, flt="lowpass=f=3500", ss=3.3, dur=0.9), L(BOING, 0.8, 0.8)]),
    "splash": (0.85, [L(WAT("splash_03"), 0.9, 1.0), L(WAT("splash_09"), 0.8, 0.6, 40)]),
    "respawn": (0.9, [L(MAG("magical_1_0"), 1.3, 0.8), L(SW(7), 0.7, 0.7), L(DING, 1.1, 0.3, 450)]),
    "coin": (0.3, [L(DING, 1.5, 0.9), L(RPG("inventory/coin3"), 1.3, 0.45, dur=0.15)]),
    "box": (0.7, [L(HIT("glass_breaking_02"), 1.15, 0.8), L(MAG("magical_5"), 1.25, 0.65, 30), L(DING, 2.0, 0.3, 90)]),
    "tick": (0.05, [L(KI("tick_002"), 1.0, 1.0)]),
    "item": (0.6, [L(DING, 0.9, 0.8), L(DING, 1.135, 0.8, 80), L(DING, 1.35, 0.9, 160)]),
    "throw": (0.3, [L(SW(7), 1.0, 1.0), L(BOING2, 1.6, 0.25)]),
    "bonk": (0.35, [L("100-cc0-metal-and-wood-sfx/x/wood_hit_02.ogg", 0.9, 1.0), L(BOING, 1.25, 0.65)]),
    "explosion": (1.2, [L("25-cc0-bang-firework-sfx/x/bang_03.ogg", 0.75, 1.0, flt="lowpass=f=3500"), L(B("slam_02"), 0.7, 0.7), L(BOING, 0.55, 0.55)]),
    "shield": (0.85, [L("bubble-sound-effects/bubbles-single2.wav", 0.8, 0.9), L(MAG("magical_6_0"), 1.2, 0.7, 30)]),
    "pop": (0.18, [L(B("plop_01"), 1.2, 1.0), L(KI("drop_002"), 1.0, 0.5)]),
    "freeze": (1.2, [L("freeze-spell-0/freeze.wav", 1.3, 0.8), L(ICE % "4", 1.0, 0.8, 80)]),
    "thunder": (2.4, [L(B2("thunder_01"), 1.0, 1.0), L(SPARK, 0.7, 0.35)]),
    "slime": (0.55, [L(WAT("slime_05"), 0.95, 1.0), L("25-cc0-mud-sfx/x/mud_04.ogg", 1.0, 0.6)]),
    "gull": (0.75, [L(GULL, 1.0, 1.0, flt="highpass=f=500")]),
    "magnet": (0.7, [L(DIG("phaserUp5"), 0.75, 0.7), L(SPARK, 0.6, 0.55), L(SPARK, 0.75, 0.5, 220), L(SPARK, 0.95, 0.45, 390)]),
    "trick": (0.65, [L(SW(9), 1.15, 0.9), L(MAG("magical_5"), 1.5, 0.55, 80), L(DING, 2.0, 0.3, 170)]),
    "count": (0.34, [L(DING, 0.55, 1.0), L(UI("dum"), 2.0, 0.25)]),
    "go": (0.85, [L(DING, 1.1, 1.0), L(DING, 0.825, 0.8), L(DING, 0.55, 0.8), L(SW(9), 1.0, 0.35)]),
    "lap": (0.8, [L(DING, 0.99, 1.0), L(DING, 1.32, 0.9, 130), L(B("bell_01"), 1.5, 0.3)]),
    "final_lap": (1.9, [L(JG("PIZZA", 10), 1.12, 0.9), L(JG("PIZZA", 10), 1.335, 0.9, 420), L(JG("STEEL", 2), 1.5, 1.0, 850), L(DING, 1.5, 0.3, 850)]),
    "win": (3.2, [L(JG("SAX", 2), 1.0, 0.85), L(JG("SAX", 7), 1.19, 0.8, 800), L(JG("STEEL", 2), 1.0, 0.85, 800), L(JG("STEEL", 10), 1.335, 0.8, 1750),
                  L(FS(267249), 1.0, 0.3, 700, ss=0.7, dur=2.4, fade=0.8)]),
    "lose": (2.4, [L(JG("PIZZA", 1), 0.95, 1.0), L(JG("SAX", 7), 0.75, 0.7, 800, dur=1.4), L(WHISTLE, 0.75, 0.25, 900)]),
    "place_up": (0.2, [L(KI("pluck_001"), 1.0, 0.8), L(DING, 1.5, 0.5, 60, dur=0.14)]),
    "place_down": (0.2, [L(KI("pluck_001"), 0.8, 1.0), L(KI("pluck_001"), 0.63, 0.9, 65)]),
    "cheer": (2.0, [L(FS(267249), 1.0, 1.0, ss=0.8), L(FS(346689), 1.05, 0.6, ss=15.0, dur=2.2)]),
    "click": (0.08, [L(KI("click_001"), 1.0, 1.0)]),
    "back": (0.16, [L(KI("back_001"), 1.0, 1.0)]),
    "deny": (0.3, [L(KI("error_004"), 0.85, 1.0)]),
    "buy": (0.75, [L(RPG("inventory/coin2"), 1.0, 1.0), L(DING, 1.135, 0.6, 130), L(DING, 1.5, 0.6, 210)]),
    "upgrade": (0.95, [L(MECH("squeakyclick2"), 1.0, 0.8), L(MECH("squeakyclick1"), 1.15, 0.8, 200), L(MECH("lightclunk2"), 1.0, 0.7, 360),
                       L(MAG("magical_5"), 1.3, 0.55, 420), L(DING, 1.5, 0.45, 430)]),
    "unlock": (1.8, [L(MECH("rattle1"), 1.0, 0.7), L("25-cc0-bang-firework-sfx/x/cannon_01.ogg", 1.0, 0.45, 300, flt="lowpass=f=1800", dur=0.6),
                     L(JG("STEEL", 2), 1.19, 0.9, 330), L(MAG("magical_3"), 1.0, 0.7, 340)]),
    "star": (0.8, [L(DING, 1.2, 0.9), L(DING, 1.8, 0.6, 90), L(MAG("magical_5"), 1.6, 0.4, 40)]),
    "whoosh": (0.4, [L("wind-whoosh-loop/wind woosh loop.ogg", 1.8, 0.7, ss=2.5, dur=0.4, fade=0.2), L(SW(9), 0.8, 0.8)]),
}

# перегруз с мягким ограничением: делает плотнее звуки из одного резкого щелчка
DRIVE = {"splash": 3.0, "crash": 2.2, "slime": 2.5, "thunder": 1.8, "explosion": 2.0, "bonk": 1.8, "pop": 1.6, "freeze": 1.5}

# петли: длина, перехлёст, выравнивание громкости (0..1), слои (источник берётся с запасом)
LOOPS = {
    "engine": (1.5, 0.25, 0.9, [L("racing-car-engine-sound-loops/loop_5_0.wav", 1.45, 1.0),
                                L("car-sound-effects-pack-low-quality/x/Car_Engine_Loop.ogg", 1.15, 0.45, flt="lowpass=f=2800"),
                                L(FS(773004), 0.9, 0.18, flt="highpass=f=250,lowpass=f=3000", ss=2.4)]),
    "drift": (1.3, 0.25, 0.8, [L(FS(752837), 1.0, 1.0, flt="highpass=f=500,lowpass=f=3200", ss=3.3, dur=2.2)]),
    "offroad": (1.8, 0.3, 0.7, [L(FS(718299), 1.25, 1.0, flt="highpass=f=60,lowpass=f=3500", ss=10.5, dur=3.2),
                                L("30-cc0-sfx-loops/x/rolling.ogg", 1.0, 0.35)]),
    "rocket": (2.0, 0.35, 0.7, [L(FS(347576), 1.3, 1.0, ss=4.2, dur=3.6), L("thruster/space_ship_0.ogg", 1.0, 0.45, flt="highpass=f=400", ss=1.3, dur=3.0)]),
    "wind": (2.6, 0.6, 0.6, [L("wind-whoosh-loop/wind woosh loop.ogg", 1.0, 1.0, ss=0.5, dur=3.6, flt="lowpass=f=3000")]),
}

# музыка: файл, начало (с), длина петли (с; None — файл целиком, он уже петля)
MUSIC = {
    "music_menu": ("feel-good-island-loop/feel_good_island_loop_0.ogg", 0, None),
    "music_beach": ("sky-blue-street/sky_blue_street_bpm165_0.ogg", 0, 44 * 240 / 165),
    "music_jungle": ("bamboo-blitz/bamboo_blitz.flac", 0, None),
    "music_candy": ("a-respectable-amount-of-bounce/a_respectable_amount_of_bounce_0.ogg", 0, None),
    "music_snow": ("black-diamond/Black Diamond.mp3", 16 * 240 / 143, 32 * 240 / 143),
    "music_mine": ("unchained-destiny-rock/unchained_destiny_loop.wav", 0, None),
    "music_neon": ("neon-sign-circuit/neon_sign_circuit_climax_bpm160_0.ogg", 0, 40 * 240 / 160),
    "music_desert": ("king-crumble/kingcrumble_0.mp3", 32.0, 32 * 240 / 120),
    "music_castle": ("spooky-action-loop-hallow-quest/x/Hallow Quest_2.ogg", 0, None),
    "music_farm": ("gone-fishin/gone_fishin_by_memoraphile_CC0_0.mp3", 0, 24 * 240 / 107),
    "music_sky": ("blossom-mountainremake/blossom_mountain_climax_remake_bpm155_0.ogg", 0, 40 * 240 / 155),
}
TITLES = {  # названия для CREDITS
    "king-crumble": "King Crumble",
    "spooky-action-loop-hallow-quest": "Hallow Quest (Spooky Action Loop)",
    "gone-fishin": "Gone Fishin'",
    "blossom-mountainremake": "Blossom Mountain (remake, climax)",
    "feel-good-island-loop": "Feel Good Island (петля; оригинал Brandon Morris)", "sky-blue-street": "Sky Blue Street",
    "bamboo-blitz": "Bamboo Blitz", "a-respectable-amount-of-bounce": "A Respectable Amount of Bounce", "black-diamond": "Black Diamond",
    "unchained-destiny-rock": "Unchained Destiny", "neon-sign-circuit": "Neon Sign Circuit (climax)",
}


def run(args):
    r = subprocess.run(args, capture_output=True)
    if r.returncode:
        raise SystemExit(" ".join(args) + "\n" + r.stderr.decode("utf-8", "replace"))
    return r


def decode(path, sr, ch, filters="", ss=None, dur=None):
    a = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + (["-t", str(dur)] if dur else [])
    a += ["-i", path, "-vn"] + (["-af", filters] if filters else []) + ["-ac", str(ch), "-ar", str(sr), "-f", "f32le", "-"]
    x = array.array("f")
    x.frombytes(run(a).stdout)
    return x


def top(x):
    return max(max(x), -min(x)) or 1e-9


def trim(x, db=-34):
    """Срезает тишину в начале."""
    t = top(x) * 10 ** (db / 20)
    i = next((i for i, v in enumerate(x) if abs(v) > t), 0)
    return x[max(0, i - 16):]


def layer(l):
    f = []
    if l["speed"] != 1.0:
        f += ["aresample=%d" % SR, "asetrate=%d" % round(SR * l["speed"]), "aresample=%d" % SR]
    if l["flt"]:
        f.append(l["flt"])
    x = decode(os.path.join(SRC, l["f"]), SR, 1, ",".join(f), l["ss"])
    x = trim(x)
    if l["dur"]:
        x = x[:int(l["dur"] * SR)]
        n = min(len(x), int(SR * (l["fade"] or min(0.08, l["dur"] * 0.3))))
        for i in range(n):
            x[len(x) - n + i] *= 1 - (i + 1) / n
    g = l["vol"] / top(x)
    return array.array("f", (v * g for v in x))


def mix(layers, n):
    out = array.array("f", bytes(4 * n))
    for l in layers:
        x, o = layer(l), int(l["at"] * SR / 1000)
        for i in range(min(len(x), n - o)):
            out[o + i] += x[i]
    return out


def highpass(x, hz=35):
    k = math.exp(-2 * math.pi * hz / SR)
    y, prev, acc = array.array("f", x), 0.0, 0.0
    for i, v in enumerate(x):
        acc = k * (acc + v - prev)
        prev = v
        y[i] = acc
    return y


def one_shot(name):
    length, layers = S[name]
    x = highpass(mix(layers, int(length * SR)))
    if name in DRIVE:
        g = DRIVE[name] / top(x)
        x = array.array("f", (math.tanh(v * g) for v in x))
    x = trim(x)
    n = len(x)
    fin = min(n, int(0.0015 * SR))
    fout = int(SR * min(length * 0.4, 0.35))
    for i in range(fin):
        x[i] *= i / fin
    for i in range(min(fout, n)):
        x[n - 1 - i] *= (i / fout) ** 1.5
    return x


def level(x, amount, win=int(0.08 * SR)):
    """Выравнивает громкость петли, чтобы повтор не «дышал»."""
    rms = [math.sqrt(sum(v * v for v in x[i:i + win]) / len(x[i:i + win])) + 1e-6 for i in range(0, len(x), win)]
    mean = sum(rms) / len(rms)
    g = [min(3.0, (mean / r) ** amount) for r in rms]
    out = array.array("f", x)
    for i in range(len(x)):
        p = max(0.0, i / win - 0.5)
        k = min(int(p), len(g) - 1)
        nxt = g[min(k + 1, len(g) - 1)]
        out[i] *= g[k] + (nxt - g[k]) * (p - int(p))
    return out


def make_loop(x, length, over, search):
    """Возвращает петлю: длина подбирается по совпадению волны, хвост перехлёстывается с началом."""
    n, m = int(length * SR), int(over * SR)
    a = x[:m]
    ea = math.sqrt(sum(v * v for v in a)) or 1

    def corr(L_, step):
        b = x[L_:L_ + m]
        eb = math.sqrt(sum(b[i] ** 2 for i in range(0, len(b), step))) or 1
        return sum(a[i] * b[i] for i in range(0, len(b), step)) / (eb * ea / math.sqrt(step))

    lo, hi = max(m, n - int(search * SR)), min(len(x) - m, n + int(search * SR))
    best = max(range(lo, hi, 3), key=lambda k: corr(k, 8))
    best = max(range(best - 4, best + 5), key=lambda k: corr(k, 1))
    c = max(0.0, min(1.0, corr(best, 1)))
    out = x[:best]
    for i in range(m):
        t = (i + 0.5) / m
        # похожие куски складываем линейно, шум — по равной мощности
        fi = c * t + (1 - c) * math.sin(t * math.pi / 2)
        fo = c * (1 - t) + (1 - c) * math.cos(t * math.pi / 2)
        out[i] = x[i] * fi + x[best + i] * fo
    return out


def loop_sfx(name):
    length, over, amount, layers = LOOPS[name]
    need = int((length + over + 0.4) * SR)
    mixed = []
    for l in layers:
        y = layer(dict(l, vol=1.0))
        if len(y) < need:  # короткий источник (мотор, качение) сначала сам склеивается в петлю
            per = len(y) / SR
            y = make_loop(y, per - 0.08, 0.06, 0.02)
            y = y * (need // len(y) + 1)
        mixed.append((l["vol"], y[:need]))
    x = array.array("f", (sum(v * y[i] for v, y in mixed) for i in range(need)))
    x = highpass(x)[int(0.05 * SR):]
    return make_loop(level(x, amount), length, over, 0.15)


def close_seam(x, ch, n=256):
    """Убирает ступеньку между последним и первым отсчётом петли."""
    for c in range(ch):
        d = x[c] - x[len(x) - ch + c]
        for i in range(n):
            x[len(x) - ch * (n - i) + c] += d * ((i + 1) / n) ** 2
    return x


def write_wav(path, x, sr, ch):
    pcm = array.array("h", (max(-32767, min(32767, round(v * 32767))) for v in x))
    with wave.open(path, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def peak_db(path):
    r = run(["ffmpeg", "-i", path, "-af", "volumedetect", "-f", "null", "-"]).stderr.decode("utf-8", "replace")
    return float(re.search(r"max_volume: (-?[\d.]+) dB", r)[1])


def encode(x, sr, ch, name, rate, target, tmp):
    """Пишет ogg и поджимает громкость, пока пик готового файла не встанет у цели."""
    wav, ogg = os.path.join(tmp, name + ".wav"), os.path.join(OUT, name + ".ogg")
    goal = 10 ** (target / 20)
    g = goal / top(x) if target == PEAK_SFX else 1.0
    for _ in range(8):
        write_wav(wav, [v * g for v in x], sr, ch)
        run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-map_metadata", "-1", "-c:a", "libvorbis", "-b:a", rate, "-ar", str(sr), "-ac", str(ch), ogg])
        d = target - peak_db(ogg)
        if -0.25 <= d <= 0.4 or (target == PEAK_MUS and d > 0):
            break
        g *= 10 ** ((d - 0.05) / 20)


def music(name, tmp):
    f, start, length = MUSIC[name]
    path = os.path.join(SRC, f)
    x = decode(path, MSR, 2)
    frames = len(x) // 2
    if length is None:
        body = x
    else:
        s, n, m = int(start * MSR), int(length * MSR), int(0.06 * MSR)
        assert s + n + m <= frames, name
        # подстройка на ±60 мс: ищем шаг, при котором волна после конца совпадает с началом
        a = [x[2 * (s + i)] for i in range(0, int(0.5 * MSR), 7)]
        k = max(range(-2646, 2647, 9), key=lambda d: sum(p * x[2 * (s + n + d + i * 7)] for i, p in enumerate(a)))
        n += k
        body = x[2 * s:2 * (s + n)]
        for i in range(m):
            t = (i + 0.5) / m
            for c in (0, 1):
                body[2 * i + c] = x[2 * (s + i) + c] * t + x[2 * (s + n + i) + c] * (1 - t)
    # общая громкость и мягкий лимитер; обрабатываем три копии подряд и берём середину — стык не портится
    raw, three = os.path.join(tmp, name + ".raw"), os.path.join(tmp, name + "_3.raw")
    with open(raw, "wb") as h:
        h.write(body.tobytes())
    with open(three, "wb") as h:
        h.write(body.tobytes() * 3)
    fmt = ["-f", "f32le", "-ar", str(MSR), "-ac", "2"]
    r = run(["ffmpeg", *fmt, "-i", raw, "-af", "ebur128", "-f", "null", "-"]).stderr.decode("utf-8", "replace")
    gain = MUSIC_LUFS - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    flt = "highpass=f=30,volume=%.2fdB,alimiter=limit=%.3f:attack=3:release=60:level=disabled" % (gain, 10 ** ((PEAK_MUS - 0.8) / 20))
    y = array.array("f")
    y.frombytes(run(["ffmpeg", "-v", "error", *fmt, "-i", three, "-af", flt, *fmt, "-"]).stdout)
    n = len(body)
    encode(close_seam(y[n:2 * n], 2), MSR, 2, name, "48k", PEAK_MUS, tmp)


def build(name, tmp):
    if name in MUSIC:
        music(name, tmp)
    elif name in LOOPS:
        encode(close_seam(loop_sfx(name), 1, 64), SR, 1, name, "64k", PEAK_SFX, tmp)
    else:
        encode(one_shot(name), SR, 1, name, "64k", PEAK_SFX, tmp)
    return name


def credits():
    used = {}
    for n, (_, layers) in S.items():
        for l in layers:
            used.setdefault(l["f"].split("/")[0], []).append(n)
    for n, v in LOOPS.items():
        for l in v[3]:
            used.setdefault(l["f"].split("/")[0], []).append(n)
    for n, v in MUSIC.items():
        used.setdefault(v[0].split("/")[0], []).append(n)
    rows = []
    for d, names in used.items():
        with open(os.path.join(SRC, d, "_meta.json"), encoding="utf-8") as h:
            m = json.load(h)
        title = TITLES.get(d) or re.sub(r"^Freesound - | by [^ ]+$", "", m.get("title", d)).replace("|", "/")
        author = m["author"].replace("deleted_user_2104797", "удалённый пользователь freesound")
        rows.append((not names[0].startswith("music_"), title.lower(), "| %s | %s | %s | %s | %s |" % (
            title, m["url"], author, m["lic"], ", ".join(dict.fromkeys(names)))))
    text = """# Звук и музыка: источники

Все записи — CC0 1.0 (общественное достояние), указание автора не обязательно. Лицензия проверена на странице каждой записи.
С freesound взяты MP3-превью (hq), отдаваемые без входа в аккаунт; лицензия у них та же, что у записи.
Файлы обрезаны, смешаны и пережаты скриптом `tools/kart/build_audio.py`.
Звуки boo, sheep и shot сделаны без записей, их считает `tools/kart/synth_audio.py`.

| Запись | Страница | Автор | Лицензия | Где используется |
|---|---|---|---|---|
""" + "\n".join(r[2] for r in sorted(rows)) + "\n"
    with open(os.path.join(OUT, "CREDITS.md"), "w", encoding="utf-8", newline="\n") as h:
        h.write(text)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    names = [n for n in [*S, *LOOPS, *MUSIC] if not ONLY or n in ONLY]
    with tempfile.TemporaryDirectory() as tmp, cf.ProcessPoolExecutor(6) as ex:
        for j in cf.as_completed([ex.submit(build, n, tmp) for n in names]):
            print(j.result(), flush=True)
    if not ONLY:
        credits()  # по части файлов таблицу не пересобрать: строки дописываются руками
    size = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT) if f.endswith(".ogg"))
    print(len(names), "files,", size, "bytes total")
