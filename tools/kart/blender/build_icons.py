"""blender -b --factory-startup --python tools/kart/blender/build_icons.py [-- names] [--sheet=file.png]
Pictures for the interface made from the models of the game -> art/ui/icons/*.png with a transparent background."""
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import *  # noqa: E402,F403
import numpy as np  # noqa: E402
import bpy  # noqa: E402
import build_items as IT  # noqa: E402
import blockkart as BK  # noqa: E402
import drivers as DR  # noqa: E402
import karts as KA  # noqa: E402
import look  # noqa: E402
from blk import Cells  # noqa: E402
from vox import cubes  # noqa: E402

OUT = os.path.join(ROOT, "art", "ui", "icons")
W1 = (1.0, 1.0, 1.0)
P, M, S, G = KA.PAINT, METAL, SKIN, GLOW
R, Y, B, GR, PK, VI, OR = rgb("ff3348"), rgb("ffd22e"), rgb("27a7ff"), rgb("4fd83a"), rgb("ff5fae"), rgb("9a5cff"), rgb("ff8a1f")
INK = rgb("20203a")


def star(r=1.0, inner=0.52, d=0.34, color=Y, code=P, n=5):
    """A fat star with a ridge."""
    g = Geo()
    pts = []
    for i in range(n * 2):
        a = math.pi / 2 + i * math.pi / n
        q = r if i % 2 == 0 else r * inner
        pts.append(V(math.cos(a) * q, math.sin(a) * q, 0))
    for s in (1, -1):
        rings = [[V(p.x, p.y, 0) for p in pts], [V(p.x * 0.90, p.y * 0.90, s * d * 0.62) for p in pts], [V(p.x * 0.35, p.y * 0.35, s * d) for p in pts], [V(p.x * 0.01, p.y * 0.01, s * d * 1.12) for p in pts]]
        g += loft(rings, color, code)
    return g.oriented()


def bottle(c=B):
    g = lathe([(0.0, -0.80), (0.30, -0.80), (0.40, -0.70), (0.40, 0.35), (0.34, 0.55), (0.16, 0.68), (0.13, 0.80)], 24, c, P)
    g += lathe([(0.17, 0.76), (0.20, 0.80), (0.20, 0.92), (0.16, 0.98), (0.0, 0.98)], 18, KA.GOLD, M)
    g += lathe([(0.412, -0.30), (0.418, -0.28), (0.418, 0.08), (0.412, 0.10)], 24, W1, S)
    g += tube([(0, 0.95, 0), (0.0, 1.10, 0), (0.20, 1.14, 0)], 0.055, 8, STEEL if "STEEL" in globals() else KA.STEEL, M)
    return g


def bolt(c=Y, s=1.0, d=0.16):
    p = [(0.12, 0.95), (-0.48, -0.10), (-0.08, -0.10), (-0.22, -0.95), (0.48, 0.22), (0.06, 0.22), (0.34, 0.95)]
    g = loft([[V(x * s, y * s, -d) for x, y in p], [V(x * s, y * s, d) for x, y in p]], c, P, cap0=True, cap1=True)
    return g.oriented()


def nitro():
    return bottle().rot(rz=-24)


def nitro3():
    return bottle(B).rot(rz=26).move(-0.52, -0.05, -0.2) + bottle(PK).rot(rz=-26).move(0.52, -0.05, -0.2) + bottle(OR).move(0, 0.06, 0.35)


def storm():
    return IT.cloud().move(0, 0.30, 0) + bolt(Y, 0.62).move(0.05, -0.62, 0.35)


def flame3():
    g = Geo()
    for (s, c, z) in ((1.0, rgb("ff4a1c"), 0), (0.70, rgb("ff9a1f"), 0.28), (0.40, rgb("ffe65a"), 0.52)):
        rings = []
        for i in range(12):
            t = i / 11
            r = 0.72 * math.sin(math.pi * min(1, 0.16 + t * 0.84)) ** 0.8 * (1 - t * 0.45) + 0.001
            rings.append(ring(0.20 * math.sin(t * 6.0) * t, 0, 0, r, r * 0.55, 16))
            for p in rings[-1]:
                p.y = -0.95 + t * 1.95
        g += loft([[V(p.x * s, (p.y + 0.95) * s - 0.95, p.z * s + z * 0.6) for p in r] for r in rings], c, P, cap0=True, cap1=True)
    return g.oriented()


def spring():
    pts = [(0.46 * math.cos(a), -0.75 + a * 0.055, 0.46 * math.sin(a)) for a in np.linspace(0, 6.5 * math.pi, 70)]
    g = tube(pts, 0.085, 8, KA.STEEL, M)
    g += lathe([(0.0, -0.95), (0.62, -0.95), (0.66, -0.88), (0.62, -0.78), (0.0, -0.78)], 24, GR, P)
    g += lathe([(0.0, 0.36), (0.62, 0.36), (0.68, 0.46), (0.62, 0.58), (0.0, 0.62)], 24, GR, P)
    up = Geo()
    p = [(0, 1.05), (-0.36, 0.72), (-0.14, 0.72), (-0.14, 0.60), (0.14, 0.60), (0.14, 0.72), (0.36, 0.72)]
    up += loft([[V(x, y, -0.12) for x, y in p], [V(x, y, 0.12) for x, y in p]], Y, P, cap0=True, cap1=True)
    return g + up.oriented()


def flake():
    g = Geo()
    c = rgb("c8f4ff")
    for i in range(6):
        a = i * 60
        q = rbox((0, 0.48, 0), (0.15, 0.92, 0.16), 0.05, c, P)
        for y, l in ((0.50, 0.34), (0.74, 0.24)):
            for s in (-1, 1):
                q += rbox((0, l / 2, 0), (0.11, l, 0.13), 0.04, c, P).rot(rz=-s * 55).move(0, y, 0)
        g += q.rot(rz=a)
    g += ellipsoid((0, 0, 0), (0.24, 0.24, 0.16), 14, 9, rgb("6fd8ff"), P)
    return g


def magnet():
    g = Geo()
    a = np.linspace(math.pi, 2 * math.pi, 16)
    pts = [(-0.5, 0.75, 0), (-0.5, 0.4, 0)] + [(0.5 * math.cos(t), 0.5 * math.sin(t) - 0.05, 0) for t in a] + [(0.5, 0.4, 0), (0.5, 0.75, 0)]
    g += tube(pts, 0.23, 12, VI, P, up=(0, 0, 1))
    for s in (-1, 1):
        g += lathe([(0.0, 0), (0.235, 0), (0.235, 0.30), (0.20, 0.34), (0, 0.34)], 14, W1, M).move(s * 0.5, 0.62, 0)
        g += bolt(Y, 0.26, 0.06).rot(rz=s * -14).move(s * 0.5, 1.18, 0)
    return g.move(0, -0.2, 0)


def horns():
    g = ellipsoid((0, -0.35, 0), (0.62, 0.50, 0.46), 20, 12, rgb("c8302c"), P)
    g += ellipsoid((0, -0.58, 0.30), (0.40, 0.27, 0.28), 16, 10, rgb("f2b48c"), S)
    for s in (-1, 1):
        g += tube([(s * 0.45, -0.10, 0), (s * 0.85, 0.08, 0.02), (s * 0.98, 0.45, 0.05), (s * 0.78, 0.86, 0.08)], [0.19, 0.17, 0.12, 0.02], 12, rgb("fff0cf"), P)
        g += ellipsoid((s * 0.14, -0.56, 0.56), (0.07, 0.05, 0.04), 8, 6, INK, S)
        g += ellipsoid((s * 0.24, -0.20, 0.40), (0.12, 0.13, 0.07), 10, 8, W1, S) + ellipsoid((s * 0.22, -0.22, 0.46), (0.06, 0.07, 0.04), 8, 6, INK, S)
        g += rbox((0, 0, 0), (0.30, 0.09, 0.10), 0.03, INK, S).rot(rz=s * -24).move(s * 0.25, -0.03, 0.42)
    g += torus((0, -0.76, 0.46), 0.13, 0.035, 14, 6, KA.GOLD, M).rot(rx=0)
    return g


def emp():
    g = ellipsoid((0, 0, 0), (0.40, 0.40, 0.40), 20, 12, rgb("37e0ff"), P)
    for rx, rz in ((70, 20), (70, -40), (20, 80)):
        g += torus((0, 0, 0), 0.82, 0.055, 30, 6, W1, M).rot(rx=rx, rz=rz)
    for s in (-1, 1):
        g += bolt(Y, 0.44, 0.1).rot(rz=s * 30).move(s * 0.78, 0.55, 0.3)
    return g


def coin():
    """The coin of the game as a solid that can be turned."""
    c = Cells(0.115)
    m = IT.coin_cells()
    c.c = {(x - 4, y - 4, z): v for (x, y, z), v in m.c.items()}
    return c.geo(low=-99)


def coins(n=1):
    g = Geo()
    if n == 1:
        return coin().scale(1.4)
    rnd = np.random.default_rng(3)
    spots = {2: [(0, 0, 0, 5)], 3: [(-0.55, 0, 0, 4), (0.45, 0, 0.1, 6), (0.0, 0, 0.62, 3)], 4: [(-0.75, 0, -0.1, 5), (0.7, 0, -0.1, 6), (0.0, 0, -0.35, 9), (-0.32, 0, 0.55, 4), (0.45, 0, 0.62, 3)]}[n]
    for x, y, z, k in spots:
        for i in range(k):
            g += coin().scale(0.95).rot(rx=90).move(x + rnd.uniform(-0.05, 0.05), -0.7 + i * 0.19, z + rnd.uniform(-0.05, 0.05))
    if n < 4:
        g += coin().scale(0.95).rot(ry=20, rz=12).move(0.7 if n == 2 else 0.95, -0.35, 0.75)
    return g


def gift(c=PK, c2=Y):
    g = rbox((0, -0.22, 0), (1.25, 1.05, 1.25), 0.08, c, P) + rbox((0, 0.40, 0), (1.42, 0.30, 1.42), 0.07, c, P)
    g += rbox((0, -0.20, 0), (0.30, 1.08, 1.29), 0.02, c2, P) + rbox((0, -0.20, 0), (1.29, 1.08, 0.30), 0.02, c2, P)
    g += rbox((0, 0.40, 0), (0.32, 0.33, 1.46), 0.03, c2, P) + rbox((0, 0.40, 0), (1.46, 0.33, 0.32), 0.03, c2, P)
    for s in (-1, 1):
        g += tube([(0, 0.55, 0), (s * 0.30, 0.95, 0), (s * 0.66, 0.92, 0), (s * 0.52, 0.64, 0), (0, 0.57, 0)], [0.07, 0.12, 0.13, 0.12, 0.07], 10, c2, P)
    return g + ellipsoid((0, 0.62, 0.02), (0.15, 0.13, 0.15), 12, 8, c2, P)


def cup(c, gem, top=None):
    """Trophy: bowl, handles, foot, something of its own on top."""
    g = lathe([(0.0, -0.30), (0.12, -0.28), (0.34, -0.10), (0.52, 0.20), (0.58, 0.58), (0.62, 0.64), (0.60, 0.70), (0.52, 0.70), (0.44, 0.30), (0.0, 0.02)], 30, c, P)
    g += lathe([(0.10, -0.26), (0.08, -0.45), (0.12, -0.52), (0.30, -0.60), (0.34, -0.66), (0.0, -0.66)], 24, c, P)
    g += lathe([(0.0, -0.66), (0.44, -0.66), (0.48, -0.72), (0.48, -0.94), (0.44, -0.98), (0.0, -0.98)], 24, INK, P)
    for s in (-1, 1):
        g += tube([(s * 0.54, 0.52, 0), (s * 0.86, 0.56, 0), (s * 0.90, 0.26, 0), (s * 0.66, 0.04, 0), (s * 0.40, 0.0, 0)], [0.05, 0.07, 0.07, 0.06, 0.04], 10, c, P)
    g += star(0.24, 0.5, 0.10, gem, P).move(0, 0.24, 0.52)
    if top:
        g += top
    return g


def trophies():
    gold, steel = rgb("ffc52e"), rgb("cfe0f2")
    coc = IT.coconut().scale(0.52).move(0, 0.92, 0)
    ice = Geo()
    for x, h, z, r in ((0, 1.0, 0, 0.17), (-0.26, 0.66, 0.05, 0.13), (0.26, 0.74, 0.02, 0.14), (0.05, 0.6, 0.24, 0.11)):
        ice += lathe([(r, 0.0), (r * 1.1, h * 0.55), (0.0, h)], 6, rgb("9beeff"), P).rot(rz=-x * 60).move(x, 0.52, z)
    mir = ellipsoid((0, 1.0, 0), (0.36, 0.36, 0.36), 16, 10, rgb("ff8ad8"), P)
    ston = star(0.46, 0.52, 0.18, Y, P).move(0, 1.05, 0)
    crown = lathe([(0.40, 0.62), (0.44, 0.80), (0.40, 0.80), (0.36, 0.64)], 24, gold, M)
    for i in range(6):
        a = i * math.pi / 3
        crown += ellipsoid((0.42 * math.cos(a), 1.04, 0.42 * math.sin(a)), (0.08, 0.08, 0.08), 10, 7, R, P)
        crown += cone((0.42 * math.cos(a), 0.78, 0.42 * math.sin(a)), (0.42 * math.cos(a), 1.02, 0.42 * math.sin(a)), 0.13, 8, gold, M)
    globe = ellipsoid((0, 1.0, 0), (0.42, 0.42, 0.42), 20, 12, rgb("38b0ff"), P)
    for x, y, z, a, b in ((-0.16, 1.14, 0.26, 0.20, 0.17), (0.20, 0.92, 0.28, 0.16, 0.22), (0.10, 1.32, 0.08, 0.20, 0.10), (-0.30, 0.86, 0.12, 0.12, 0.14)):
        globe += ellipsoid((x, y, z), (a, b, 0.16), 12, 8, rgb("5fd84a"), P)
    moon = Geo()
    for i in range(19):
        t = i / 18.0
        a, q = math.radians(-125 + t * 250), 0.05 + 0.13 * math.sin(math.pi * t)
        moon += ellipsoid((-0.44 * math.cos(a) + 0.10, 1.16 + 0.44 * math.sin(a), 0), (q, q, q), 10, 7, rgb("ffe27a"), P)
    return dict(cup_1=lambda: cup(rgb("ffa42e"), GR, coc), cup_2=lambda: cup(rgb("4fb8ff"), W1, ice), cup_3=lambda: cup(rgb("ff7a3c"), Y, globe), cup_4=lambda: cup(rgb("ff5fae"), Y, mir), cup_5=lambda: cup(rgb("9a5cff"), Y, ston),
                cup_6=lambda: cup(rgb("3a4ac8"), rgb("cfe0f2"), moon), cup_7=lambda: cup(gold, R, crown))


def tv():
    g = rbox((0, 0.05, 0), (1.7, 1.2, 0.36), 0.14, rgb("ff4f6d"), P) + rbox((0, 0.05, 0.14), (1.42, 0.92, 0.16), 0.09, rgb("2b2350"), P)
    p = [(-0.20, 0.36), (-0.20, -0.26), (0.36, 0.05)]
    g += loft([[V(x, y, 0.20) for x, y in p], [V(x, y, 0.32) for x, y in p]], W1, P, cap0=True, cap1=True).oriented()
    for s in (-1, 1):
        g += tube([(s * 0.05, 0.62, 0), (s * 0.42, 1.02, 0)], 0.04, 8, KA.STEEL, M) + ellipsoid((s * 0.44, 1.05, 0), (0.09, 0.09, 0.09), 10, 7, Y, P)
        g += rbox((s * 0.5, -0.64, 0), (0.22, 0.2, 0.3), 0.05, rgb("c02848"), P)
    return g


def noads():
    g = tv()
    g += tube([(-0.95, -0.72, 0.5), (0.95, 0.86, 0.5)], 0.12, 10, W1, P) + tube([(-0.95, -0.72, 0.60), (0.95, 0.86, 0.60)], 0.085, 10, rgb("ff2438"), P)
    return g


def boo():
    """The ghost that nobody can touch."""
    c, d, k = (rgb("eef2ff"), P), (rgb("aab8ff"), P), (rgb("2a2550"), S)
    g = Cells(0.12)
    for y in range(0, 14):
        r = 6 if y < 9 else (6, 6, 5, 4, 2)[y - 9]
        for x in range(-r, r):
            for z in range(-4 if y < 11 else -2, 4 if y < 11 else 2):
                g.put(x, y, z, *(c if (x + y) % 7 else d))
    for i, x in enumerate((-6, -3, 0, 3)):
        g.box(x, x + 2, -2 + i % 2, 0, -3, 3, *c)
    for x in (-4, 1):
        g.box(x, x + 3, 6, 10, 3, 5, *k).box(x + 1, x + 2, 8, 9, 4, 6, W1, G)
    g.box(-2, 2, 2, 5, 3, 5, *k).box(-1, 1, 2, 3, 4, 6, rgb("ff6f9a"), S)
    g.box(-9, -6, 4, 7, -1, 2, *c).box(6, 9, 6, 9, -1, 2, *c)
    return g.geo((0, 6 * 0.12, 0), low=-99)


def wrap():
    """A roll of bandage with a loose end."""
    a, b = (rgb("f4e6c4"), P), (rgb("c9ae7c"), P)
    g = Cells(0.12)
    for y in range(-7, 7):
        for x in range(-7, 7):
            q = ((x + .5) ** 2 + (y + .5) ** 2) ** 0.5
            if 2.4 < q < 7.1:
                g.box(x, x + 1, y, y + 1, -4, 4, *(b if int(q * 1.0) % 2 else a))
    g.box(5, 8, -7, 1, -4, 4, *a).box(6, 13, -9, -7, -4, 4, *b).box(11, 14, -7, -5, -4, 4, *a)
    return g.geo(low=-99)


def flock():
    import movers_farm
    m = movers_farm.MOVERS["sheep"]
    return m().rot(ry=-32).move(0, 0, 0) + m().scale(0.8).rot(ry=-32).move(1.5, 0.35, -1.5) + m().scale(0.8).rot(ry=-32).move(-1.7, 0.35, -1.3)


def rainbow():
    g = Cells(0.11)
    cols = [rgb(q) for q in ("ff4a5a", "ff9a2e", "ffe23a", "4ed86a", "3aa8ff", "9a5cff")]
    for y in range(0, 13):
        for x in range(-13, 13):
            q = ((x + .5) ** 2 + (y + .5) ** 2) ** 0.5
            i = int((12.6 - q) / 1.15)
            if 0 <= i < 6 and q < 12.6:
                g.box(x, x + 1, y, y + 1, -2, 2, cols[i], P)
    for s0 in (-12, 5):
        g.box(s0, s0 + 7, -3, 1, -3, 4, W1, P).box(s0 + 1, s0 + 5, 1, 3, -2, 3, W1, P)
    return g.geo((0, 0.5, 0), low=-99) + star(0.55, 0.52, 0.2, Y, P).move(0, 0.15, 0.4)


def items():
    d = dict(nitro=nitro, nitro3=nitro3, storm=storm, sp_fox=flame3, sp_frog=spring, sp_penguin=flake, sp_cat=magnet, sp_bull=horns, sp_robot=emp, sp_ghost=boo, sp_mummy=wrap, sp_sheep=flock, sp_unicorn=rainbow,
             star=star, coin=coins, coins_1=lambda: coins(2), coins_2=lambda: coins(3), coins_3=lambda: coins(4), gift=gift, ad=tv, noads=noads)
    for n in ("slime", "coconut", "crab", "bomb", "rocket", "gull"):
        d[n] = getattr(IT, n)
    d["sp_shark"] = IT.wave
    d["bubble"] = lambda: ellipsoid((0, 0, 0), (0.86, 0.86, 0.86), 28, 18, rgb("7fe0ff"), P) + ellipsoid((-0.32, 0.36, 0.66), (0.20, 0.13, 0.08), 10, 7, W1, S).rot(rz=30, pivot=(-0.32, 0.36, 0.66))
    d.update(trophies())
    return d


FINE = dict(sp_shark=13, bubble=15, sp_fox=16, coins_1=16, coins_2=20, coins_3=22, crab=22, gull=24, rocket=22)
VIEW = dict(rocket=(38, 0.62, 0), gull=(30, 0.8, 0), slime=(20, 0.95, 0), crab=(18, 0.9, 0), coin=(24, 1, 0), star=(12, 1, 0), storm=(14, 0.72, 0), cup_1=(14, 0.95, 0), sp_shark=(28, 0.6, 0))


def bounds(a, m):
    p = a["pos"] @ m[:3, :3].T
    return p.min(0), p.max(0)


def shot(path, w, h, parts, pad=1.08, eye=(0, 3.2, 12), samples=24):
    """parts: [(arrays, material colours or None, matrix)] fitted into the picture."""
    sc = look.scene(w, h, samples, power=3.4)
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    e = np.array(eye, float)
    fwd = -e / np.linalg.norm(e)
    right = np.cross(fwd, (0, 1, 0))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    P2 = []
    for a, mt, m in parts:
        q = a["pos"] @ m[:3, :3].T + m[:3, 3]
        P2.append(np.stack([q @ right, q @ up], 1))
    P2 = np.concatenate(P2)
    lo, hi = P2.min(0), P2.max(0)
    c = (lo + hi) / 2
    size = max((hi[0] - lo[0]) * max(1, 1), (hi[1] - lo[1]) * w / h) * pad
    t = right * c[0] + up * c[1]
    cache = {}
    for i, (a, mt, m) in enumerate(parts):
        key = str(mt)
        if key not in cache:
            cache[key] = look.material(*(mt or (W1, W1)), name=key)
        look.obj("o%d" % i, a, cache[key], m)
    look.camera(sc, tuple(t + e), tuple(t), ortho=size)
    look.render(sc, path)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    want = [a for a in args if not a.startswith("--")]
    os.makedirs(OUT, exist_ok=True)
    made = []

    def go(name):
        ok = not want or any(name.startswith(q) for q in want)
        if ok:
            made.append(os.path.join(OUT, name + ".png"))
        return ok
    for n, fn in items().items():
        if not go("i_" + n):
            continue
        g = fn()
        if isinstance(g, dict):
            a = g
        elif n == "coin" or n in ("sp_ghost", "sp_mummy", "sp_sheep", "sp_unicorn"):  # cubes already
            a = arrays(g, 40)
        else:  # about 18 cubes along the longer side
            q = np.array([tuple(v) for v in g.v])
            a = cubes(g if n == "sp_shark" else g.oriented(), float((q.max(0) - q.min(0)).max()) / FINE.get(n, 18))
        yaw, _, _ = VIEW.get(n, (22, 1, 0))
        shot(os.path.join(OUT, "i_%s.png" % n), 160, 160, [(a, (W1, W1), mat(0, 0, 0, yaw))])
    for n, fn in DR.LIST:
        if go("d_" + n):
            d = fn()
            a = d.pack()
            k = (a["uv"][:, 0] > 0.5) & (a["uv"][:, 0] < 1.5) | (a["uv"][:, 0] > 6.5)  # the head and what is on it
            tri = a["tri"][k[a["tri"]].all(1)]
            used = np.unique(tri)
            re = np.full(len(a["pos"]), -1)
            re[used] = np.arange(len(used))
            b = {q: (v[used] if q != "tri" else re[tri]) for q, v in a.items()}
            shot(os.path.join(OUT, "d_%s.png" % n), 192, 192, [(b, (W1, W1), mat(0, 0, 0, 20))], 1.03, (0, 1.6, 12))
    for n in sorted({q[:-1] for q in BK.db() if q != "#"}):
        if go("k_" + n):
            shot(os.path.join(OUT, "k_%s.png" % n), 288, 208, BK.parts(n, None, mat(0, 0, 0, 38)), 1.03, (0, 4.6, 12))
    for q in args:
        if q.startswith("--sheet=") and made:
            f = q[8:]
            cols = 8
            cmd = ["ffmpeg", "-y", "-loglevel", "error"]
            for p in made:
                cmd += ["-i", p]
            fl = "".join("[%d]scale=200:200:force_original_aspect_ratio=decrease,pad=200:200:-1:-1:color=0x3a6fb0[v%d];" % (i, i) for i in range(len(made)))
            fl += "".join("[v%d]" % i for i in range(len(made))) + "xstack=inputs=%d:layout=%s:fill=0x3a6fb0" % (len(made), "|".join("%d_%d" % (i % cols * 200, i // cols * 200) for i in range(len(made))))
            subprocess.run(cmd + ["-filter_complex", fl, "-frames:v", "1", f], check=True)
    print("%d icons" % len(made))


main()
