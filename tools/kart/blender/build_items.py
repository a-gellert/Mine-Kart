"""blender -b --factory-startup --python tools/kart/blender/build_items.py [-- --preview=file]
Items on the road, effects shapes, the shadow square -> art/models/items/*.glb + .model"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import *  # noqa: E402,F403
import numpy as np  # noqa: E402
from karts import GOLD, INK, STEEL, ao_with, tagged, join  # noqa: E402
from vox import Grid, cubes  # noqa: E402

OUT = os.path.join(ROOT, "art", "models", "items")
W1 = (1.0, 1.0, 1.0)
AO = 0.30  # shade in the corners between cubes
WIDE = 6.5  # half of the road, metres
CUBE = dict(ball=0.08, coconut=0.115, crab=0.09, slime=0.10, bomb=0.10, rocket=0.13, cloud=0.15)


def ball(c, r, color, code=SKIN, n=14, m=9, **k):
    return ellipsoid(c, r if isinstance(r, tuple) else (r, r, r), n, m, color, code, **k)


def box():
    """Cube of coloured glass with pixel edges, the question mark inside turns with it."""
    k = Grid(0.10)
    k.box(-5, 4, -5, 4, -5, 4, rgb("bfe8ff"))
    a = k.mesh(span=5)
    # every corner has its own colour: seen from afar the row of boxes is a rainbow
    hue = np.arctan2(a["pos"][:, 0], a["pos"][:, 2]) / (2 * math.pi) + a["pos"][:, 1] * 0.28
    for q in range(3):
        a["col"][:, q] = np.clip(0.56 + 0.62 * np.cos(2 * math.pi * (hue - q / 3)), 0.02, 1)
    a["col"][:, 3] = 0.52
    e = Grid(0.11)  # bright edges
    for s1 in (-5, 4):
        for s2 in (-5, 4):
            e.box(-5, 4, s1, s1, s2, s2, W1).box(s1, s1, -5, 4, s2, s2, W1).box(s1, s1, s2, s2, -5, 4, W1)
    b = e.mesh()
    b["col"][:, 3] = 0.80
    return joinp([a, b])


def joinp(parts):
    res = {q: np.concatenate([p[q] for p in parts]) for q in ("pos", "nrm", "col", "uv")}
    base, tri = 0, []
    for p in parts:
        tri.append(p["tri"] + base)
        base += len(p["pos"])
    res["tri"] = np.concatenate(tri)
    return res


def pixels3(rows, s, pal, deep=2, y0=None):
    """A picture of cells, the upper row first, looks along +Z and -Z."""
    k, n, w = Grid(s), len(rows), len(rows[0])
    for r, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != ".":
                color, code, d = pal[c]
                k.box(i, i, n - 1 - r, n - 1 - r, -d, d - 1, color, code)
    return k, (-w * s / 2, -n * s / 2, 0)


def question():
    k, off = pixels3([".xxx.", "xx.xx", "...xx", "..xx.", "..x..", ".....", "..x.."], 0.095, dict(x=(rgb("fff3b0"), GLOW, 1)))
    return k.mesh(off=off)


def coin_cells():
    g, d, l = (rgb("ffc21f"), METAL, 1), (rgb("ff9a10"), METAL, 1), (rgb("ffe98a"), METAL, 1)
    k, _ = pixels3(["..llll..", ".lggggd.", "lgddddgd", "lggddggd", "lggddggd", "lgddddgd", ".dggggd.", "..dddd.."], 0.115, dict(g=g, d=d, l=l))
    return k


def coin():
    return coin_cells().mesh(off=(-0.46, -0.46, 0))


def coconut():
    br, dk, lt = rgb("8a5732"), rgb("5d3820"), rgb("b98550")
    g = ball((0, 0, 0), 0.50, br, SKIN, 18, 11)
    g.paint(dk, SKIN, lambda c: math.sin(math.atan2(c.x, c.z) * 9 + c.y * 5) > 0.45)
    for a in (0, 120, 240):
        r = math.radians(a)
        g += ball((math.sin(r) * 0.17, 0.12 + math.cos(r) * 0.15, 0.455), (0.075, 0.075, 0.04), rgb("2b190e"), SKIN, 10, 6)
    for i in range(9):
        a = i * 2.4
        g += tube([(math.sin(a) * 0.12, 0.47, math.cos(a) * 0.12), (math.sin(a) * 0.22, 0.60 + 0.03 * (i % 3), math.cos(a) * 0.22)], [0.03, 0.005], 5, lt, SKIN)
    return g


def crab():
    rd, dk, lt = rgb("ff4a32"), rgb("c92a1c"), rgb("ffb08a")
    g = ball((0, 0.34, 0), (0.50, 0.28, 0.38), rd, SKIN, 18, 11, power=2.3)
    g += ball((0, 0.25, 0.03), (0.44, 0.17, 0.36), lt, SKIN, 16, 8)
    for s in (-1, 1):
        g += tube([(s * 0.16, 0.50, 0.24), (s * 0.18, 0.74, 0.30)], 0.045, 7, rd, SKIN)
        g += ball((s * 0.18, 0.80, 0.31), (0.115, 0.125, 0.105), W1, SKIN, 12, 8)
        g += ball((s * 0.17, 0.80, 0.375), (0.065, 0.08, 0.055), INK, SKIN, 10, 6)
        g += ball((s * 0.19, 0.84, 0.42), (0.022, 0.025, 0.015), W1, GLOW, 6, 4)
        g += tube([(s * 0.10, 0.93, 0.33), (s * 0.27, 0.98 - 0.0, 0.33)], 0.022, 5, dk, SKIN)
        g += tube([(s * 0.40, 0.38, 0.22), (s * 0.66, 0.46, 0.38), (s * 0.60, 0.52, 0.60)], [0.075, 0.07, 0.06], 8, rd, SKIN)
        g += ball((s * 0.60, 0.55, 0.72), (0.17, 0.13, 0.19), rd, SKIN, 14, 9)
        for q in (-1, 1):
            g += tube([(s * 0.60 + q * 0.09, 0.56, 0.80), (s * 0.60 + q * 0.13, 0.57, 0.95), (s * 0.60 + q * 0.02, 0.57, 1.06)], [0.085, 0.07, 0.010], 8, rd if q * s > 0 else dk, SKIN)
        for k in range(3):
            z = 0.12 - k * 0.18
            g += tube([(s * 0.40, 0.30, z), (s * 0.66, 0.40, z * 1.2), (s * 0.80, 0.02, z * 1.35)], [0.05, 0.048, 0.015], 7, dk, SKIN)
    g += tube([(-0.12, 0.33, 0.37), (0, 0.29, 0.40), (0.12, 0.33, 0.37)], 0.018, 5, rgb("6b120c"), SKIN)
    return g


def slime():
    c, d = rgb("7be82c"), rgb("4fc31a")
    n = 26
    rn = random.Random(4)
    rs = [1.0 + 0.20 * math.sin(3 * a) + 0.12 * math.sin(5 * a + 1) for a in [2 * math.pi * i / n for i in range(n)]]
    rings = []
    for k, y in ((1.12, 0.012), (1.06, 0.055), (0.92, 0.095), (0.6, 0.115), (0.0, 0.120)):
        rings.append([V(math.sin(2 * math.pi * i / n) * k * rs[i], y, math.cos(2 * math.pi * i / n) * k * rs[i]) for i in range(n)])
    g = loft(rings, c, PAINT)
    for i in range(7):
        a, q = i * 0.9, 0.25 + 0.55 * rn.random()
        r = 0.10 + 0.12 * rn.random()
        g += ball((math.sin(a) * q, 0.10, math.cos(a) * q), (r, r * 0.62, r), c, PAINT, 12, 6, lat0=0)
    for s in (-1, 1):
        g += ball((s * 0.22, 0.26, 0.26), (0.13, 0.15, 0.11), W1, SKIN, 12, 7)
        g += ball((s * 0.21, 0.27, 0.34), (0.07, 0.085, 0.05), INK, SKIN, 10, 6)
    return g


def bomb():
    g = ball((0, 0, 0), 0.48, rgb("2b3046"), PAINT, 18, 12)
    g += lathe([(0.17, 0.40), (0.17, 0.54), (0.12, 0.56), (0.0, 0.56)], 12, STEEL, METAL)
    g += tube([(0, 0.54, 0), (0.05, 0.68, 0.0), (0.16, 0.76, 0)], 0.035, 7, rgb("e8c89a"), SKIN)
    g += ball((0.19, 0.78, 0), 0.085, rgb("ffb52a"), GLOW, 9, 6) + ball((0.19, 0.78, 0), 0.05, rgb("fff6cf"), GLOW, 7, 5)
    for s in (-1, 1):
        g += ball((s * 0.16, 0.08, 0.40), (0.11, 0.14, 0.09), W1, SKIN, 12, 8)
        g += ball((s * 0.15, 0.06, 0.475), (0.055, 0.075, 0.035), INK, SKIN, 9, 6)
        g += tube([(s * 0.05, 0.20, 0.47), (s * 0.27, 0.27, 0.40)], 0.026, 5, INK, SKIN)
    return g


def gull():
    w, gr, org = rgb("ffffff"), rgb("9fb2c8"), rgb("ffa01f")
    g = ball((0, 0, 0), (0.36, 0.32, 0.55), w, SKIN, 16, 10)
    g += ball((0, 0.26, 0.42), (0.25, 0.25, 0.25), w, SKIN, 14, 10)
    g += tube([(0, 0.24, 0.62), (0, 0.22, 0.88), (0, 0.14, 0.95)], [0.085, 0.055, 0.012], 8, org, SKIN)
    for s in (-1, 1):
        g += ball((s * 0.12, 0.33, 0.60), (0.075, 0.09, 0.055), w, SKIN, 10, 7) + ball((s * 0.118, 0.335, 0.645), (0.04, 0.055, 0.03), INK, SKIN, 8, 5)
        g += tube([(s * 0.04, 0.44, 0.63), (s * 0.20, 0.41, 0.60)], 0.026, 5, INK, SKIN)
        g += tube([(s * 0.12, -0.28, -0.05), (s * 0.12, -0.42, -0.25)], 0.03, 5, org, SKIN)
    g += loft([ring(0, 0, 0, 0.10, 0.05, 8), ring(0, 0.40, 0, 0.24, 0.03, 8)], w, SKIN, cap1=True).rot(rx=-78).move(0, 0.05, -0.40)
    parts = [tagged(cubes(g, 0.10, ao=AO))]
    for s in (-1, 1):  # wings flap as springy parts
        q = []
        for i in range(7):
            t = i / 6
            c = 0.30 * (1 - t * 0.75)
            q.append([V(s * (0.25 + t * 1.15), 0.12 + 0.05 * math.cos(a) * (1 - t), -0.05 - t * 0.25 + c * math.sin(a)) for a in [2 * math.pi * j / 8 for j in range(8)]])
        wg = loft(q, w, SKIN, cap1=True).oriented()
        wg.paint(gr, SKIN, lambda c: abs(c.x) > 1.0)
        parts.append(tagged(cubes(wg, 0.10, 0.5, ao=AO), 2 if s > 0 else 6, (s * 0.25, 0.12, 0)))
    return join(parts)


def rocket():
    """The kart of the player sits on it."""
    g = lathe([(0.0, 1.75), (0.16, 1.62), (0.36, 1.25), (0.46, 0.75), (0.48, 0.1), (0.46, -0.7), (0.36, -1.15), (0.30, -1.20)][::-1], 20, rgb("ff3d4d"), PAINT).rot(rx=90)
    g.paint(W1, SKIN, lambda c: 0.55 < c.z < 0.85 or -0.55 < c.z < -0.25)
    g += lathe([(0.30, -1.10), (0.38, -1.42), (0.33, -1.42), (0.22, -1.15)], 16, STEEL, METAL).rot(rx=90)
    for a in (45, 135, 225, 315):
        f = loft([[V(-0.04, 0.40, -0.45), V(0.04, 0.40, -0.45), V(0.04, 0.35, -1.12), V(-0.04, 0.35, -1.12)], [V(-0.02, 0.85, -1.05), V(0.02, 0.85, -1.05), V(0.02, 0.80, -1.40), V(-0.02, 0.80, -1.40)]], rgb("ffd22e"), PAINT, cap1=True).oriented()
        g += f.rot(rz=a)
    for s in (-1, 1):
        g += ball((s * 0.24, 0.24, 1.18), (0.12, 0.15, 0.09), W1, SKIN, 12, 8)
        g += ball((s * 0.26, 0.26, 1.26), (0.06, 0.08, 0.05), INK, SKIN, 9, 6)
    return g


def cloud():
    g = Geo()
    for x, y, z, r in ((0, 0, 0, 0.55), (0.5, -0.06, 0.05, 0.40), (-0.5, -0.05, 0.0, 0.42), (0.22, 0.24, -0.06, 0.40), (-0.24, 0.22, 0.05, 0.36), (0.82, -0.14, 0, 0.26), (-0.84, -0.14, 0, 0.27)):
        g += ball((x, y, z), (r, r * 0.82, r * 0.9), rgb("6d6f96"), SKIN, 14, 9)
    for s in (-1, 1):
        g += ball((s * 0.19, 0.04, 0.50), (0.09, 0.11, 0.06), W1, SKIN, 10, 7) + ball((s * 0.18, 0.02, 0.55), (0.05, 0.06, 0.04), INK, SKIN, 8, 5)
        g += tube([(s * 0.06, 0.13, 0.55), (s * 0.30, 0.20, 0.50)], 0.028, 5, rgb("3b3c5c"), SKIN)
    g += tube([(-0.10, -0.16, 0.50), (0, -0.12, 0.53), (0.10, -0.16, 0.50)], 0.024, 5, rgb("3b3c5c"), SKIN)
    return g


def ball_():
    """Out of the cannon block."""
    g = lathe([(0.0, -0.30), (0.17, -0.26), (0.28, -0.12), (0.30, 0.0), (0.28, 0.12), (0.17, 0.26), (0.0, 0.30)], 14, rgb("3a4058"), PAINT)
    g.paint(rgb("ffb02e"), METAL, lambda c: abs(c.y) < 0.07)
    return g


def bandage():
    """One metre of it along +Z, from the origin: a twisted ribbon of cubes, stretched by the game."""
    k = Grid(0.05)
    a, b = (rgb("f0dfb8"), SKIN), (rgb("cdb383"), SKIN)
    for z in range(20):
        t = z // 2 % 4
        c = (a if z // 2 % 2 else b)
        w, h = ((1, 0), (1, 0), (0, 1), (0, 1))[t]
        k.box(-w, w - (0 if w else 0), -h, h, z, z, *c)
    return k.mesh()


def bubble():
    a = arrays(ball((0, 0, 0), 1.0, rgb("9fe8ff"), MATTE, 26, 16), 180)
    a["col"][:, 3] = 0.0
    return a


def ice():
    """A pile of ice blocks around the kart."""
    k = Grid(0.31)
    for x0, x1, h, z0, z1 in ((-3, 2, 4, -3, 2), (-2, 1, 6, -2, 1), (1, 3, 3, 0, 2), (-4, -2, 3, -1, 1), (0, 2, 2, -4, -3), (-3, -1, 2, 2, 3)):
        k.box(x0, x1, 0, h - 1, z0, z1, rgb("a8ecff"))
    a = k.mesh(span=2)
    a["col"][:, 3] = 0.24
    return a


def jet():
    """Flame out of a pipe: from the origin along -Z, 1 long, radius 0.5 at the widest."""
    n, m = 14, 9
    pos, uv, col, tri = [], [], [], []
    for i in range(m + 1):
        t = i / m
        r = 0.5 * (0.42 + 0.58 * math.sin(math.pi * min(1, 0.22 + t * 0.9)) ** 0.8) * (1 - t ** 3 * 0.9)
        for j in range(n + 1):
            a = 2 * math.pi * j / n
            pos.append((math.sin(a) * r, math.cos(a) * r, -t))
            uv.append((j / n, t))
            col.append((1, 1, 1, 1.0))
    for i in range(m):
        for j in range(n):
            a = i * (n + 1) + j
            tri += [(a, a + 1, a + n + 2), (a, a + n + 2, a + n + 1)]
    return raw(pos, uv, col, tri)


def raw(pos, uv, col, tri):
    p = np.array(pos, np.float32)
    return dict(pos=p, nrm=np.tile(np.array([0, 1, 0], np.float32), (len(p), 1)), uv=np.array(uv, np.float32), col=np.array(col, np.float32), tri=np.array(tri, np.int32))


def ringfx():
    """Flat ring that opens on the ground, radius 1; the inner edge is the tip of the flame."""
    n = 40
    pos, uv, col, tri = [], [], [], []
    for k, (r, y, t, a) in enumerate(((1.0, 0.02, 0.05, 0.0), (0.94, 0.10, 0.0, 1.0), (0.70, 0.04, 0.55, 1.0), (0.45, 0.02, 1.0, 1.0))):
        for j in range(n + 1):
            q = 2 * math.pi * j / n
            pos.append((math.sin(q) * r, y, math.cos(q) * r))
            uv.append((j / n * 3, t))
            col.append((1, 1, 1, a))
    for k in range(3):
        for j in range(n):
            a = k * (n + 1) + j
            tri += [(a, a + 1, a + n + 2), (a, a + n + 2, a + n + 1)]
    return raw(pos, uv, col, tri)


def wave():
    """A roller across the road, 1 wide on each side, along +Z; stretched by the game."""
    prof = [(-1.6, 0.0), (-1.1, 0.35), (-0.6, 0.95), (-0.15, 1.5), (0.30, 1.75), (0.70, 1.66), (0.92, 1.35), (0.80, 1.12), (0.62, 1.22), (0.40, 1.02), (0.32, 0.5), (0.42, 0.0)]
    n = 15
    rings = []
    for z, y in prof:
        rings.append([V((j / n * 2 - 1), y * (0.82 + 0.18 * math.cos((j / n * 2 - 1) * 2.4)) * (1 - 0.75 * abs(j / n * 2 - 1) ** 5), z + 0.12 * math.sin(j * 1.7)) for j in range(n + 1)])
    g = loft(rings, rgb("35c4f0"), PAINT, closed=False)
    g.paint(rgb("f4fdff"), SKIN, lambda c: c.z > 0.42 and c.y > 1.0)
    g.paint(rgb("8fe6ff"), PAINT, lambda c: c.z < 0.30 and 1.25 < c.y)
    return g


def fire():
    """Flame on the road: three crossed tongues for the flame material."""
    pos, uv, col, tri = [], [], [], []
    for a0 in (0, 60, 120):
        c, s = math.cos(math.radians(a0)), math.sin(math.radians(a0))
        b = len(pos)
        for i in range(5):
            t = i / 4
            w = 0.62 * (1 - t ** 2 * 0.65)
            for q in (-1, -0.5, 0, 0.5, 1):
                pos.append((c * q * w, t * 1.45, s * q * w))
                uv.append((q * 0.25 + a0 / 180, 0.12 + t * 0.88))
                col.append((1, 1, 1, 1 - abs(q) ** 2 * 0.95))
        for i in range(4):
            for j in range(4):
                k = b + i * 5 + j
                tri += [(k, k + 1, k + 6), (k, k + 6, k + 5)]
    return raw(pos, uv, col, tri)


def shadow():
    return raw([(-0.5, 0, -0.5), (0.5, 0, -0.5), (0.5, 0, 0.5), (-0.5, 0, 0.5)], [(0, 0), (1, 0), (1, 1), (0, 1)], [(1, 1, 1, 1)] * 4, [(0, 2, 1), (0, 3, 2)])


SOLID = dict(ball=ball_, bandage=bandage, question=question, coin=coin, coconut=coconut, crab=crab, slime=slime, bomb=bomb, gull=gull, rocket=rocket, cloud=cloud, wave=wave)
GLASSY = dict(box=box, bubble=bubble, ice=ice)
FLAMES = dict(jet=jet, ring=ringfx, fire=fire)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    os.makedirs(OUT, exist_ok=True)
    shown = {}
    for mat_, lst in (("kart", SOLID), ("glass", GLASSY), ("flame", FLAMES), ("shadow", dict(shadow=shadow))):
        for name, fn in lst.items():
            g = fn()
            if isinstance(g, Geo):
                if name == "wave":  # the game stretches it over the road: cubes come out square on the screen
                    a = tagged(cubes(g.scale(WIDE, 1, 1), 0.25, ao=0.2))
                    a["pos"] = a["pos"] / np.array((WIDE, 1, 1), np.float32)
                else:
                    a = tagged(cubes(g.oriented(), CUBE[name], ao=AO))
            elif mat_ == "kart" and "uv1" not in g:
                a = tagged(g)
            else:
                a = g
            m = dict(pos=a["pos"], tri=a["tri"], col=a["col"])
            if mat_ in ("kart", "glass"):
                m["nrm"] = a["nrm"]
            if mat_ != "glass":
                m["uv"] = a["uv"]
            if mat_ == "kart":
                m["uv1"] = a["uv1"]
            write_glb(os.path.join(OUT, name + ".glb"), [(name, m)], step=1 / 1024)
            open(os.path.join(OUT, name + ".model"), "w", newline="\n").write(
                'mesh: "/art/models/items/%s.glb"\nname: "{{NAME}}"\nmaterials {\n  name: "default"\n  material: "/art/materials/%s.material"\n}\n' % (name, mat_))
            print("ITEM %s: %d verts" % (name, len(a["pos"])))
            shown[name] = a
    for q in args:
        if q.startswith("--preview="):
            import look
            sc = look.scene(1500, 520, 24, transparent=False)
            mt = look.material(W1, W1)
            names = list(SOLID) + ["box", "ice"]
            for i, n in enumerate(names):
                a = dict(shown[n])
                a["col"] = a["col"].copy()
                if n in GLASSY:
                    a["col"][:, 3] = 1.0
                look.obj(n, a, mt, mat((i % 6 - 2.5) * 2.3, 0.6 - (i // 6) * 2.6, 0, 30, 0.55 if n == "rocket" else 0.8))
            look.camera(sc, (0, 1.2, 12), (0, -0.4, 0), ortho=14)
            look.render(sc, q.split("=", 1)[1])


if __name__ == "__main__":
    main()
