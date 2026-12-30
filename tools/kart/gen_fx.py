"""Particles: pictures and effects. Use the python inside Blender (numpy):
    ../_tools/blender-5.2.6-windows-x64/5.2/python/bin/python.exe tools/kart/gen_fx.py -> art/fx/*
The pictures are white, colours come from the effects or from the constant "tint". An object with an effect is turned to the camera."""
import math
import os
import struct
import sys
import zlib

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "art", "fx")
os.makedirs(OUT, exist_ok=True)


SEEN, SHEET = [], next((a[8:] for a in sys.argv if a.startswith("--sheet=")), None)


# ------------------------------------------------------------------- pictures
CELLS = dict(soft=10, dot=1, flash=15, star=13, ring=16, puff=12, streak=4, drop=8, bit=1, snow=13, leaf=8, bolt=8, heart=12, flame=10)


def cells(name, a):
    """The picture out of big squares: the effects of a world of cubes."""
    n, (h, w) = CELLS[name], a.shape[:2]
    m = max(1, round(n * h / w))
    a = np.nan_to_num(a)
    i, j = np.minimum((np.arange(h) * m) // h, m - 1), np.minimum((np.arange(w) * n) // w, n - 1)
    k = i[:, None] * n + j[None, :]
    cnt = np.bincount(k.ravel(), minlength=m * n)
    al = np.bincount(k.ravel(), a[..., 3].ravel(), m * n) / cnt
    sh = np.bincount(k.ravel(), (a[..., 0] * a[..., 3]).ravel(), m * n) / np.maximum(al * cnt, 1e-6)
    if name in ("soft", "streak"):
        al = np.round(al * 8) / 8
    else:
        al, sh = (al > 0.42).astype(float), np.round(np.clip(sh, 0, 1) * 9) / 9
    al, sh = al[k], np.where(al[k] > 0, sh[k], 1.0)
    return np.stack([sh, sh, sh, al], -1)


def png(name, rgba):
    rgba = cells(name, rgba)
    a = (np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w = a.shape[:2]
    c = np.zeros((96, 96, 3)) + np.array([0.15, 0.3, 0.55])
    v = np.nan_to_num(rgba[:96, :96])
    c[:v.shape[0], :v.shape[1]] = c[:v.shape[0], :v.shape[1]] * (1 - v[..., 3:]) + v[..., :3] * v[..., 3:]
    SEEN.append(c)
    raw = b"".join(b"\0" + a[y].tobytes() for y in range(h))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    open(os.path.join(OUT, name + ".png"), "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 9)) + ch(b"IEND", b""))


def grid(n, m=None):
    m = m or n
    y, x = np.mgrid[0:m, 0:n]
    return (x + 0.5) / n * 2 - 1, 1 - (y + 0.5) / m * 2


def st(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def white(a, shade=None):
    s = np.ones_like(a) if shade is None else shade
    return np.stack([s, s, s, a], -1)


def pictures():
    x, y = grid(64)
    r = np.hypot(x, y)
    an = np.arctan2(y, x)
    png("soft", white(np.clip(1 - r, 0, 1) ** 1.7))
    png("dot", white(st(0.92, 0.80, r), 0.86 + 0.14 * st(0.5, -0.3, np.hypot(x + 0.25, y - 0.3))))
    x, y = grid(96)
    r = np.hypot(x, y)
    an = np.arctan2(y, x)
    k = 0.40 + 0.56 * np.abs(np.cos(an * 2)) ** 5 + 0.16 * np.abs(np.sin(an * 2)) ** 8
    png("flash", white(st(1.0, 0.72, r / k)))
    # a star with round tips: the edge goes from the tip (1, 0) to the inner corner at 36 degrees
    t = math.pi / 5
    q = np.abs((an - math.pi / 2 + t) % (2 * t) - t)
    bx, by = 0.52 * math.cos(t), 0.52 * math.sin(t)
    edge = by / (by * np.cos(q) + (1 - bx) * np.sin(q))
    png("star", white(st(0.97, 0.86, r / np.minimum(edge, 0.90)), 0.80 + 0.20 * st(-0.6, 0.6, y)))
    png("ring", white(st(0.98, 0.90, r) * st(0.62, 0.86, r)))
    # puff: three soft balls with a lit top
    rng = np.random.default_rng(3)
    a, s = np.zeros_like(x), np.zeros_like(x)
    for cx, cy, q in ((0, -0.1, 0.62), (-0.38, 0.02, 0.44), (0.38, 0.05, 0.46), (0.05, 0.32, 0.46), (-0.2, -0.38, 0.36), (0.3, -0.34, 0.36)):
        d = np.hypot(x - cx, y - cy) / q
        m = st(1.0, 0.72, d)
        l = 0.74 + 0.26 * st(-0.9, 0.9, (y - cy) / q - (x - cx) / q * 0.4)
        s = np.where(m > a, l * m + s * (1 - m), s)
        a = np.maximum(a, m)
    png("puff", white(a, np.clip(s / np.maximum(a, 0.01), 0, 1)))
    x, y = grid(24, 96)
    png("streak", white(np.clip(1 - np.abs(x) ** 1.6, 0, 1) * np.clip(1 - np.abs(y) ** 2.5, 0, 1) * (0.55 + 0.45 * st(-1, 1, y))))
    x, y = grid(32, 48)
    png("drop", white(st(1.0, 0.80, np.where(y < -0.2, np.hypot(x / 0.86, (y + 0.32) / 0.62), np.abs(x) / np.maximum(0.86 * np.clip(1 - (y + 0.2) / 1.16, 0, 1) ** 1.1, 0.02))), 0.78 + 0.22 * st(0.2, -0.5, x)))
    x, y = grid(32)
    png("bit", white(st(1.0, 0.86, np.maximum(np.abs(x) / 0.9, np.abs(y) / 0.62)), 0.78 + 0.22 * st(-0.4, 0.4, y + x * 0.4)))
    x, y = grid(64)
    r, an = np.hypot(x, y), np.arctan2(y, x)
    arm = np.zeros_like(x)
    for i in range(3):
        a0 = i * math.pi / 3
        u, v = x * math.cos(a0) + y * math.sin(a0), -x * math.sin(a0) + y * math.cos(a0)
        arm = np.maximum(arm, st(0.12, 0.05, np.abs(v)) * st(0.95, 0.88, np.abs(u)))
        for q in (0.45, 0.72):
            arm = np.maximum(arm, st(0.10, 0.04, np.abs(np.abs(v) - (q - np.abs(u) + 0.0) * 0 - np.clip(np.abs(u) - q + 0.26, 0, 1) * 0.9)) * st(0.0, 0.05, np.abs(u) - q + 0.24) * st(0.05, 0.0, np.abs(u) - q))
    png("snow", white(arm))
    w = 0.52 * np.sqrt(np.clip(1 - y * y, 0, 1)) * (0.85 + 0.15 * y)
    png("leaf", white(st(1.0, 0.80, np.abs(x) / np.maximum(w, 0.01)) * (np.abs(y) < 0.98), 0.80 + 0.20 * st(-0.05, 0.05, x)))
    # lightning
    x, y = grid(48, 96)
    b = np.zeros_like(x)
    pts = [(0.25, 0.98), (-0.35, 0.05), (0.10, 0.08), (-0.30, -0.98), (0.55, 0.22), (0.08, 0.20), (0.62, 0.98)]
    ins = np.zeros_like(x, bool)
    for i in range(len(pts)):
        (x0, y0), (x1, y1) = pts[i], pts[i - 1]
        ins ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-9) + x0)
    png("bolt", white(ins.astype(float)))
    x, y = grid(64)
    h = (x * 1.12) ** 2 + (y * 1.12 - 0.62 * np.sqrt(np.abs(x * 1.12)) + 0.12) ** 2
    png("heart", white(st(0.92, 0.76, h), 0.84 + 0.16 * st(0.3, -0.2, np.hypot(x + 0.35, y - 0.3))))
    f = np.hypot(x / np.maximum(0.60 * (1 - st(-0.1, 1.0, y)) ** 0.7 + 0.02, 0.02), np.minimum(y + 0.3, 0) / 0.66)
    png("flame", white(st(1.0, 0.55, f)))
    if SHEET:
        open(SHEET, "wb").write(b"P6 %d 96 255\n" % (96 * len(SEEN)) + (np.concatenate(SEEN, 1) * 255).astype(np.uint8).tobytes())
    names = sorted(q[:-4] for q in os.listdir(OUT) if q.endswith(".png"))
    open(os.path.join(OUT, "fx.atlas"), "w", newline="\n").write("".join('images {\n  image: "/art/fx/%s.png"\n}\n' % n for n in names) + "margin: 2\nextrude_borders: 2\ninner_padding: 1\n")


# ------------------------------------------------------------------- effects
def curve(key, pts, spread=0.0, tag="properties"):
    s = f"  {tag} {{\n    key: {key}\n"
    for i, (x, y) in enumerate(pts):
        a, b = pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)]
        dx, dy = a[0] - b[0], a[1] - b[1]
        if len(pts) == 1:
            dx, dy = 1.0, 0.0
        n = (dx * dx + dy * dy) ** 0.5 or 1.0
        s += f"    points {{\n      x: {x}\n      y: {y}\n      t_x: {dx / n:.4f}\n      t_y: {dy / n:.4f}\n    }}\n"
    if tag == "properties":
        s += f"    spread: {spread}\n"
    return s + "  }\n"


def E(img, n, life, speed, size, *, shape="CONE", dims=(20, 20, 0), loop=False, dur=0.06, color=(1, 1, 1), color2=None, scale=((0, 1), (1, 0.2)), alpha=((0, 1), (0.6, 1), (1, 0)),
      grav=0.0, drag=0.0, spin=0.0, spread=0.35, stretch=False, add=False, delay=0.0, pos=(0, 0, 0), rot=(0, 0, 0, 1), rot360=True, inherit=0.0, sv=0.45):
    """n: how many (once) or per second (loop)."""
    c2 = color2 or color
    s = "emitters {\n" + f'  id: "e{E.k}"\n  mode: {"PLAY_MODE_LOOP" if loop else "PLAY_MODE_ONCE"}\n  duration: {1.0 if loop else dur}\n  space: EMISSION_SPACE_WORLD\n'
    E.k += 1
    s += "  position {\n    x: %g\n    y: %g\n    z: %g\n  }\n" % pos + "  rotation {\n    x: %g\n    y: %g\n    z: %g\n    w: %g\n  }\n" % rot
    s += f'  tile_source: "/art/fx/fx.atlas"\n  animation: "{img}"\n  material: "/art/materials/particle.material"\n'
    s += f"  blend_mode: {'BLEND_MODE_ADD' if add else 'BLEND_MODE_ALPHA'}\n  particle_orientation: {'PARTICLE_ORIENTATION_MOVEMENT_DIRECTION' if stretch else 'PARTICLE_ORIENTATION_DEFAULT'}\n"
    s += f"  inherit_velocity: {inherit}\n" if inherit else ""
    s += f"  max_particle_count: {int(n * life * 1.6) + 3 if loop else max(3, int(n * 1.6))}\n  type: EMITTER_TYPE_{shape}\n  start_delay: {delay}\n"
    s += curve("EMITTER_KEY_SPAWN_RATE", [(0, n if loop else n / dur)])
    for ax, d in zip("XYZ", dims):
        s += curve(f"EMITTER_KEY_SIZE_{ax}", [(0, d)])
    s += curve("EMITTER_KEY_PARTICLE_LIFE_TIME", [(0, life)], life * spread) + curve("EMITTER_KEY_PARTICLE_SPEED", [(0, speed)], speed * sv) + curve("EMITTER_KEY_PARTICLE_SIZE", [(0, size)], size * 0.3 * (spread > 0))
    for k in ("RED", "GREEN", "BLUE", "ALPHA"):
        s += curve(f"EMITTER_KEY_PARTICLE_{k}", [(0, 1.0)])
    s += curve("EMITTER_KEY_PARTICLE_ROTATION", [(0, 0.0)], 180.0 if rot360 and not stretch else 0.0)
    if spin:
        s += curve("EMITTER_KEY_PARTICLE_ANGULAR_VELOCITY", [(0, 0.0)], spin)
    s += curve("PARTICLE_KEY_SCALE", scale, tag="particle_properties")
    for k, a, b in zip(("RED", "GREEN", "BLUE"), color, c2):
        s += curve(f"PARTICLE_KEY_{k}", ((0, a), (1, b)), tag="particle_properties")
    s += curve("PARTICLE_KEY_ALPHA", alpha, tag="particle_properties") + curve("PARTICLE_KEY_ROTATION", ((0, 0.0),), tag="particle_properties")
    mod = "  modifiers {\n    type: MODIFIER_TYPE_%s\n%s    properties {\n      key: MODIFIER_KEY_MAGNITUDE\n      points {\n        x: 0.0\n        y: %g\n        t_x: 1.0\n        t_y: 0.0\n      }\n    }\n  }\n"
    if grav:
        s += mod % ("ACCELERATION", "    rotation {\n      z: 1.0\n      w: 0.0\n    }\n", grav)
    if drag:
        s += mod % ("DRAG", "", drag)
    return s + "}\n"


E.k = 0
P = ((0, 0.01, 0), )
PT = dict(shape="SPHERE", dims=(0.01, 0, 0), spread=0)
W, GOLD, HOT, WARM = (1, 1, 1), (1, 0.82, 0.22), (1, 0.42, 0.08), (1, 0.75, 0.25)
SAND, ICE, BLUE, GREY = (0.95, 0.84, 0.62), (0.75, 0.95, 1.0), (0.35, 0.75, 1.0), (0.80, 0.82, 0.88)
fade = ((0, 0.7), (1, 0))
grow = ((0, 0.5), (1, 1.6))
FX = {
    # one after another
    "boost": [E("flash", 1, 0.16, 0, 2.4, **PT, color=W, color2=BLUE, scale=((0, 0.5), (0.4, 1.2), (1, 0.6)), add=True),
              E("ring", 1, 0.30, 0, 2.6, **PT, color=(0.6, 0.9, 1), scale=((0, 0.3), (1, 1.5)), alpha=((0, 0.9), (1, 0))),
              E("streak", 16, 0.38, 8, 0.85, shape="SPHERE", dims=(0.5, 0, 0), color=W, color2=BLUE, stretch=True, add=True)],
    "tier": [E("ring", 1, 0.26, 0, 1.7, **PT, scale=((0, 0.3), (1, 1.4)), alpha=((0, 1), (1, 0)), add=True), E("star", 7, 0.42, 4.5, 0.40, shape="SPHERE", dims=(0.4, 0, 0), spin=400, grav=5)],
    "land": [E("puff", 14, 0.55, 3.6, 0.85, shape="BOX", dims=(2.2, 0.1, 0.1), color=SAND, alpha=fade, scale=grow, drag=3)],
    "bump": [E("flash", 1, 0.12, 0, 1.5, **PT, color=W, color2=WARM, add=True), E("streak", 14, 0.34, 8, 0.50, shape="SPHERE", dims=(0.3, 0, 0), color=(1, 0.95, 0.6), color2=HOT, grav=12, stretch=True, add=True)],
    "hit": [E("flash", 1, 0.20, 0, 4.0, **PT, color=W, color2=WARM, scale=((0, 0.5), (0.3, 1.2), (1, 0.7))), E("ring", 1, 0.34, 0, 3.6, **PT, color=WARM, scale=((0, 0.2), (1, 1.4)), alpha=((0, 0.9), (1, 0))),
            E("star", 13, 0.85, 7.5, 0.62, shape="SPHERE", dims=(0.5, 0, 0), color=GOLD, color2=(1, 0.6, 0.1), grav=11, spin=500), E("puff", 8, 0.6, 3.0, 1.0, shape="SPHERE", dims=(0.6, 0, 0), color=W, color2=GREY, alpha=fade, scale=grow, drag=3)],
    "coins": [E("dot", 9, 0.85, 7.5, 0.34, dims=(0.8, 0.6, 0), color=GOLD, color2=(1, 0.65, 0.05), grav=14, alpha=((0, 1), (0.8, 1), (1, 0)), scale=((0, 1), (1, 0.8)))],
    "coin": [E("flash", 1, 0.18, 0, 1.2, **PT, color=(1, 1, 0.8), color2=GOLD, add=True), E("star", 6, 0.40, 3.4, 0.24, shape="SPHERE", dims=(0.3, 0, 0), color=(1, 0.95, 0.5), color2=GOLD, spin=300)],
    "box": [E("flash", 1, 0.20, 0, 3.0, **PT, color=W, color2=ICE, add=True), E("ring", 1, 0.32, 0, 3.0, **PT, color=ICE, scale=((0, 0.3), (1, 1.3)), alpha=((0, 0.9), (1, 0)))]
           + [E("bit", 7, 0.75, 6.5, 0.34, shape="SPHERE", dims=(0.5, 0, 0), color=c, grav=11, spin=600, alpha=((0, 1), (0.7, 1), (1, 0))) for c in ((1, 0.35, 0.5), (1, 0.85, 0.25), (0.4, 0.9, 1.0), (0.55, 1, 0.45))],
    "explosion": [E("flash", 1, 0.22, 0, 10, **PT, color=W, color2=WARM, scale=((0, 0.5), (0.3, 1.2), (1, 0.7))), E("soft", 1, 0.40, 0, 13, **PT, color=HOT, add=True, scale=((0, 0.6), (1, 1.1)), alpha=((0, 0.8), (1, 0))),
                  E("puff", 18, 0.65, 8.5, 2.9, shape="SPHERE", dims=(1.4, 0, 0), color=(1, 0.85, 0.35), color2=(0.95, 0.25, 0.05), scale=((0, 0.6), (0.4, 1.2), (1, 0.4)), drag=3, alpha=((0, 1), (0.7, 0.9), (1, 0))),
                  E("puff", 12, 1.15, 5.0, 3.0, shape="SPHERE", dims=(1.6, 0, 0), color=(0.42, 0.38, 0.42), color2=(0.65, 0.62, 0.66), scale=((0, 0.4), (1, 1.5)), drag=2.5, delay=0.10, alpha=((0, 0.75), (1, 0))),
                  E("streak", 22, 0.65, 15, 1.2, shape="SPHERE", dims=(0.8, 0, 0), color=(1, 0.95, 0.6), color2=HOT, grav=14, stretch=True, add=True)],
    "splash": [E("drop", 34, 0.95, 11, 0.62, dims=(2.2, 2.6, 0), color=W, color2=(0.5, 0.9, 1), grav=19, stretch=True, alpha=((0, 1), (0.8, 0.9), (1, 0))),
               E("puff", 12, 0.75, 4.0, 1.7, shape="SPHERE", dims=(1.3, 0, 0), color=W, color2=(0.7, 0.95, 1), scale=grow, alpha=((0, 0.9), (1, 0)), drag=2), E("ring", 1, 0.55, 0, 5.5, **PT, color=W, scale=((0, 0.2), (1, 1.2)), alpha=((0, 0.7), (1, 0)))],
    "pop": [E("ring", 1, 0.24, 0, 4.2, **PT, color=ICE, scale=((0, 0.6), (1, 1.3)), alpha=((0, 1), (1, 0))), E("drop", 20, 0.45, 7.5, 0.34, shape="SPHERE", dims=(1.1, 0, 0), color=W, color2=BLUE, grav=8, stretch=True)],
    "spawn": [E("streak", 22, 0.75, 4.5, 0.9, shape="BOX", dims=(2.0, 0.4, 0), color=(1, 1, 0.8), color2=GOLD, dur=0.35, stretch=True, add=True), E("star", 10, 0.75, 2.5, 0.42, shape="SPHERE", dims=(1.1, 0, 0), color=W, color2=GOLD, spin=300)],
    "trick": [E("ring", 1, 0.34, 0, 3.4, **PT, color=(1, 0.6, 0.95), scale=((0, 0.3), (1, 1.4)), alpha=((0, 0.95), (1, 0)), add=True), E("star", 12, 0.62, 5.0, 0.50, shape="SPHERE", dims=(0.6, 0, 0), color=(1, 0.95, 0.4), color2=(1, 0.4, 0.85), spin=500)],
    "frost": [E("snow", 26, 0.95, 9, 0.70, shape="SPHERE", dims=(0.8, 0, 0), color=W, color2=ICE, spin=300, drag=2), E("puff", 14, 0.8, 7, 2.0, shape="SPHERE", dims=(1, 0, 0), color=W, color2=ICE, scale=grow, alpha=fade, drag=2.5)],
    "zap": [E("bolt", 6, 0.30, 0.5, 1.6, shape="SPHERE", dims=(1.0, 0, 0), color=(1, 1, 0.7), color2=(0.5, 0.85, 1), scale=((0, 1.1), (1, 0.8)), rot360=False), E("flash", 1, 0.20, 0, 4.0, **PT, color=(0.8, 0.95, 1), color2=BLUE, add=True)],
    "confetti": [E("bit", 22, 2.4, 9.5, 0.40, dims=(5, 4, 0), dur=0.35, color=c, grav=6.5, drag=0.7, spin=700, alpha=((0, 1), (0.85, 1), (1, 0)), scale=((0, 1), (1, 0.8))) for c in ((1, 0.35, 0.45), (1, 0.85, 0.2), (0.3, 0.85, 1), (0.5, 1, 0.4), (0.8, 0.45, 1))],
    "sparkle": [E("star", 9, 0.6, 2.2, 0.36, shape="SPHERE", dims=(0.8, 0, 0), color=(1, 1, 0.8), color2=GOLD, spin=300)],
    # as long as it lasts; hang on the kart, x to its left, z forward
    "drift": [E("streak", 46, 0.24, 6.5, 0.62, dims=(0.25, 0.4, 0), loop=True, pos=(s * 0.66, 0.10, -0.95), grav=10, stretch=True, add=True, inherit=0.55) for s in (1, -1)]
             + [E("soft", 26, 0.14, 0.6, 0.95, shape="SPHERE", dims=(0.12, 0, 0), loop=True, pos=(s * 0.66, 0.16, -0.95), add=True, inherit=0.9, alpha=((0, 0.75), (1, 0))) for s in (1, -1)],
    "smoke": [E("puff", 17, 0.50, 1.5, 0.62, shape="SPHERE", dims=(0.2, 0, 0), loop=True, pos=(s * 0.66, 0.15, -0.9), color=W, color2=GREY, scale=((0, 0.5), (1, 1.8)), alpha=((0, 0.5), (1, 0)), inherit=0.25) for s in (1, -1)],
    "dust": [E("puff", 24, 0.55, 2.2, 0.75, dims=(0.3, 0.4, 0), loop=True, pos=(s * 0.66, 0.12, -0.9), scale=((0, 0.5), (1, 1.8)), alpha=((0, 0.75), (1, 0)), inherit=0.25, grav=1.5) for s in (1, -1)]
            + [E("bit", 16, 0.45, 4.8, 0.16, dims=(0.4, 0.5, 0), loop=True, pos=(s * 0.66, 0.12, -0.9), grav=14, spin=400, inherit=0.4) for s in (1, -1)],
    "jet": [E("soft", 40, 0.22, 1.5, 0.80, shape="SPHERE", dims=(0.15, 0, 0), loop=True, pos=(0, 0.52, -1.35), color=(0.7, 0.95, 1), color2=(0.2, 0.45, 1), add=True, inherit=0.55, scale=((0, 1), (1, 0.3)))],
    "stun": [E("star", 9, 0.60, 2.2, 0.42, shape="SPHERE", dims=(0.55, 0, 0), loop=True, pos=(0, 1.65, 0), color=(1, 0.95, 0.4), color2=GOLD, spin=300, inherit=0.9)],
    "magic": [E("star", 26, 0.55, 1.6, 0.44, shape="SPHERE", dims=(1.0, 0, 0), loop=True, pos=(0, 0.8, 0), spin=300, add=True, inherit=0.5), E("soft", 18, 0.40, 0.5, 1.2, shape="SPHERE", dims=(0.9, 0, 0), loop=True, pos=(0, 0.7, 0), add=True, inherit=0.6, alpha=((0, 0.45), (1, 0)))],
    "gloom": [E("bolt", 5, 0.20, 0.3, 0.75, shape="SPHERE", dims=(0.5, 0, 0), loop=True, pos=(0, 1.6, 0), color=(1, 1, 0.6), color2=(0.6, 0.8, 1), rot360=False, inherit=0.9), E("drop", 34, 0.35, 5.5, 0.20, shape="BOX", dims=(1.2, 0.1, 0.6), loop=True, pos=(0, 2.0, 0), rot=(0, 0, 1, 0), color=(0.6, 0.8, 1), stretch=True, inherit=0.9)],
    # the air of the places, hangs before the camera
    "air_snow": [E("dot", 90, 3.2, 2.6, 0.075, shape="BOX", dims=(26, 0.5, 22), loop=True, pos=(0, 8, -12), rot=(0, 0, 1, 0), color=W, alpha=((0, 0), (0.1, 0.9), (0.9, 0.9), (1, 0)), scale=((0, 1), (1, 1)), inherit=0.65)],
    "air_leaf": [E("leaf", 7, 3.4, 1.7, 0.20, shape="BOX", dims=(24, 0.5, 20), loop=True, pos=(0, 7, -13), rot=(0, 0, 1, 0), color=(0.75, 0.95, 0.35), color2=(0.95, 0.8, 0.3), spin=160, scale=((0, 1), (1, 1)), alpha=((0, 0), (0.1, 1), (0.9, 1), (1, 0)), inherit=0.65)],
    "air_autumn": [E("leaf", 13, 3.4, 1.9, 0.22, shape="BOX", dims=(24, 0.5, 20), loop=True, pos=(0, 7, -13), rot=(0, 0, 1, 0), color=(1.0, 0.62, 0.18), color2=(0.92, 0.26, 0.14), spin=170, scale=((0, 1), (1, 1)), alpha=((0, 0), (0.1, 1), (0.9, 1), (1, 0)), inherit=0.6)],
    "air_petal": [E("leaf", 13, 3.6, 1.3, 0.17, shape="BOX", dims=(24, 0.5, 20), loop=True, pos=(0, 7, -13), rot=(0, 0, 1, 0), color=(1.0, 0.72, 0.90), color2=(1.0, 0.95, 0.98), spin=140, scale=((0, 1), (1, 1)), alpha=((0, 0), (0.1, 1), (0.9, 1), (1, 0)), inherit=0.6)],
    "air_sand": [E("dot", 40, 2.6, 1.2, 0.07, shape="BOX", dims=(26, 5, 22), loop=True, pos=(0, 2, -12), color=(1.0, 0.86, 0.56), color2=(1.0, 0.95, 0.75), scale=((0, 1), (1, 1)), alpha=((0, 0), (0.2, 0.8), (0.8, 0.8), (1, 0)), inherit=0.6)],
    "air_wisp": [E("soft", 26, 3.0, 1.0, 0.17, shape="BOX", dims=(24, 1, 20), loop=True, pos=(0, -1.2, -12), color=(0.45, 1.0, 0.45), color2=(0.75, 0.50, 1.0), add=True, scale=((0, 0.5), (0.5, 1), (1, 0.4)), alpha=((0, 0), (0.25, 1), (1, 0)), inherit=0.6)],
    "air_ember": [E("soft", 34, 2.6, 1.9, 0.13, shape="BOX", dims=(24, 0.5, 20), loop=True, pos=(0, -1.5, -12), color=(1, 0.75, 0.25), color2=(1, 0.25, 0.05), add=True, scale=((0, 1), (1, 0.4)), alpha=((0, 0), (0.15, 1), (1, 0)), inherit=0.65)],
    "air_sugar": [E("star", 11, 2.8, 1.0, 0.15, shape="BOX", dims=(24, 6, 20), loop=True, pos=(0, 3, -12), color=(1, 0.8, 0.95), color2=(1, 1, 0.7), spin=120, add=True, scale=((0, 0.2), (0.5, 1), (1, 0.2)), alpha=((0, 0), (0.3, 1), (1, 0)), inherit=0.65)],
}
LOOPS = ("drift", "smoke", "dust", "jet", "stun", "magic", "gloom")
AIR = [n for n in FX if n.startswith("air_")]


def main():
    pictures()
    for name, ems in FX.items():
        open(os.path.join(OUT, name + ".particlefx"), "w", newline="\n").write("".join(ems))
    comp = lambda n: 'components {\n  id: "%s"\n  component: "/art/fx/%s.particlefx"\n}\n' % (n, n)
    open(os.path.join(OUT, "once.go"), "w", newline="\n").write("".join(comp(n) for n in FX if n not in LOOPS and n not in AIR))
    open(os.path.join(OUT, "kart.go"), "w", newline="\n").write("".join(comp(n) for n in LOOPS))
    open(os.path.join(OUT, "air.go"), "w", newline="\n").write("".join(comp(n) for n in AIR))
    os.makedirs(os.path.join(ROOT, "src", "data", "gen"), exist_ok=True)
    ids = {n: [q.split('"')[1] for q in ems] for n, ems in FX.items()}
    open(os.path.join(ROOT, "src", "data", "gen", "fx_emitters.lua"), "w", newline="\n").write(
        "-- created by tools/kart/gen_fx.py: emitters of the effects that take a tint\nreturn {\n" + "".join("%s={%s},\n" % (n, ",".join('"%s"' % i for i in ids[n])) for n in ("tier", "drift", "dust", "magic", "land")) + "}\n")
    print(len(FX), "effects")


main()
