"""Scenery of the autumn farm. Cubes put by hand (blk.Cells): metres, y = 0 on the ground, the front looks along +Z."""
import math
import random

from mathutils import Vector, noise as mnoise

from blk import Cells, join, mix, mul
from geo import *  # noqa: F403

RED = (rgb("d8382c"), rgb("c42e26"), rgb("e64a38"))
CREAM = rgb("fff2d8")
WOOD = (rgb("9a6234"), rgb("ad7240"), rgb("835028"))
ROOF = (rgb("5a4a5e"), rgb("695870"))
STRAW = (rgb("f2c648"), rgb("e4b438"), rgb("ffd968"))
PUMP = (rgb("ff8a1e"), rgb("f0761a"), rgb("ffa23a"))
GREEN = (rgb("4f9a34"), rgb("62b042"), rgb("3f822c"))
LAMP = rgb("ffd27a")
INK = rgb("2c2230")
LEAVES = ((rgb("ff9a2e"), rgb("ffb84a"), rgb("e87a22")), (rgb("e8462e"), rgb("f8643c"), rgb("c43428")), (rgb("ffd03c"), rgb("ffe066"), rgb("eab22c")), (rgb("7fb83c"), rgb("9acb4c"), rgb("68a032")))


def tree(kind=0, h=7.0, seed=1):
    """A maple: a trunk and a crown of a few soft lumps."""
    rnd = random.Random(seed)
    c = Cells(0.65)
    H = int(h / 0.65)
    t = H // 2 - 1
    c.box(-1, 1, -2, t + 2, -1, 1, WOOD[2]).box(-2, 2, -2, 0, -1, 1, WOOD[0]).box(-1, 1, -2, 0, -2, 2, WOOD[0])
    L = LEAVES[kind % 4]
    balls = [(0, t + H * 0.24, 0, H * 0.26)] + [(math.cos(a) * H * 0.15, t + H * (0.10 + 0.08 * (k % 2)), math.sin(a) * H * 0.15, H * 0.17) for k, a in enumerate((0.4, 2.0, 3.5, 5.0))]
    o = Vector((seed * 3.3, 0, 0))
    R = int(H * 0.42) + 1
    for x in range(-R, R):
        for z in range(-R, R):
            for y in range(t - 2, H + 2):
                d = min(math.sqrt((x + .5 - bx) ** 2 + ((y + .5 - by) * 1.15) ** 2 + (z + .5 - bz) ** 2) / br for bx, by, bz, br in balls)
                if d + 0.16 * mnoise.noise(Vector((x, y, z)) * 0.35 + o) < 0.94:
                    top = (y - t) / (H - t)
                    c.put(x, y, z, L[1] if top > 0.62 and (x // 2 + z // 2) % 3 else L[2] if top < 0.25 else L[0])
    for p in [p for p in c.c if all((p[0] + a, p[1] + b, p[2] + d) in c.c for a, b, d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))]:
        c.c[p] = (L[0], MATTE)
    for _ in range(7):
        x, z = rnd.randrange(-R, R), rnd.randrange(-R, R)
        c.put(x, 0, z, L[rnd.randrange(3)])
    return c.geo(low=-99)


def pumpkin(r=0.6, face=False):
    s = r / 3
    c = Cells(s)
    c.box(-2, 2, 0, 5, -3, 3, PUMP[0]).box(-3, 3, 0, 5, -2, 2, PUMP[0]).box(-3, -1, 1, 4, -3, 3, PUMP[1]).box(1, 3, 1, 4, -3, 3, PUMP[1]).box(-1, 1, 5, 6, -2, 2, PUMP[2]).box(-2, 2, 5, 6, -1, 1, PUMP[2])
    c.box(0, 1, 5, 7, 0, 1, GREEN[2]).box(1, 2, 6, 7, 0, 1, GREEN[1])
    if face:
        g = rgb("ffe25a")
        for x in (-2, 1):
            c.put(x, 3, 2, g, GLOW)
        c.box(-2, 2, 1, 2, 2, 3, g, GLOW)
    return c.geo()


def big_pumpkin():
    """As big as a shed, with a face that glows."""
    c = Cells(0.5)
    n = 9
    for x in range(-n, n):
        for y in range(0, 14):
            for z in range(-n, n):
                a = math.atan2(z + 0.5, x + 0.5)
                rr = n * (0.90 + 0.09 * abs(math.cos(a * 4)))
                q = math.hypot((x + 0.5), (z + 0.5)) / rr
                if q * q + ((y - 6.5) / 7.4) ** 2 < 1:
                    c.put(x, y, z, PUMP[1] if abs(math.cos(a * 4)) < 0.35 else PUMP[0] if y < 11 else PUMP[2])
    c.box(-1, 1, 13, 17, -1, 1, GREEN[2]).box(1, 3, 15, 17, -1, 1, GREEN[1]).box(-5, -1, 14, 15, 0, 3, GREEN[1])
    f = rgb("ffe25a")
    for x, y in [(-5, 8), (-4, 8), (-3, 8), (-4, 9), (2, 8), (3, 8), (4, 8), (3, 9)] + [(x, 4) for x in range(-5, 5)] + [(x, 5) for x in (-6, -5, -3, -1, 1, 3, 4, 5)] + [(x, 3) for x in (-3, -2, 1, 2)]:
        z = max((k for k in range(-n, n) if (x, y, k) in c.c), default=None)
        if z is not None:
            c.put(x, y, z, f, GLOW)
            c.put(x, y, z + 1, f, GLOW)
    for p in [p for p in c.c if c.c[p][1] != GLOW and all((p[0] + a, p[1] + b, p[2] + d) in c.c for a, b, d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)))]:
        c.c[p] = (PUMP[0], MATTE)
    return c.geo()


def hay_bale():
    c = Cells(0.25)
    for z in range(-3, 3):
        for y in range(0, 5):
            c.box(-5, 5, y, y + 1, z, z + 1, STRAW[(y * 2 + z) % 3])
    for x in (-3, 2):
        c.box(x, x + 1, 0, 5, -3, 3, RED[0])
    return c.geo()


def hay_stack():
    c = Cells(0.5)
    for y, n in enumerate((3, 3, 2, 2, 1)):
        for x in range(-n * 2, n * 2):
            c.box(x, x + 1, y, y + 1, -n - 1, n + 1, STRAW[(x // 2 + y) % 3])
    return c.geo()


def corn(seed=1):
    """A block of corn 6 x 6 m: rows with a path between them, tassels on top."""
    rnd = random.Random(seed)
    c = Cells((0.75, 0.6, 0.75))
    for k, x in enumerate((-4, -2, 0, 2)):
        for z in range(-4, 4, 2):
            h = 4 + (rnd.random() < 0.5)
            c.box(x, x + 1 + (k + z // 2 + seed) % 2, 0, h, z, z + 2, GREEN[(k + z // 2) % 2])
            if (k + z // 2) % 2:
                c.put(x, 2, z, STRAW[2])
            c.put(x, h, z + rnd.randrange(2), STRAW[1])
    return c.geo(low=99)


def wheat(seed=1):
    """6 x 6 m of wheat: swaths of different height."""
    rnd = random.Random(seed)
    c = Cells((1.0, 0.35, 1.0))
    for x in range(-3, 3):
        for z in range(-3, 3, 2):
            c.box(x, x + 1, 0, 3 + (rnd.random() < 0.5), z, z + 2, STRAW[(x + z // 2 + seed) % 3])
    return c.geo(low=99)


def sunflowers(seed=1):
    rnd = random.Random(seed)
    c = Cells(0.35)
    for k in range(3):
        x, z, h = -6 + k * 5 + rnd.randrange(2), rnd.randrange(-3, 3), 5 + rnd.randrange(3)
        c.box(x, x + 1, 0, h - 1, z, z + 1, GREEN[k % 2])
        c.box(x - 1, x + 2, h - 1, h + 2, z, z + 1, STRAW[2 - k % 2]).put(x, h, z + 1, WOOD[2])
    return c.geo(low=99)


def fence(L=4.0):
    c = Cells((0.2, 0.2, 0.5))
    n = int(L)
    c.box(-1, 1, -3, 6, -n, -n + 1, CREAM)
    for y in (1, 4):
        c.box(-1, 0, y, y + 1, -n + 1, n, CREAM)
    return c.geo(low=99)


def lantern():
    c = Cells(0.25)
    c.box(-1, 0, -2, 14, -1, 0, WOOD[2]).box(-1, 0, 12, 13, -1, 4, WOOD[2]).box(-1, 0, 11, 12, 0, 1, WOOD[2])
    c.box(-2, 1, 8, 11, 2, 5, LAMP, GLOW).box(-2, 1, 11, 12, 2, 5, INK).box(-2, 1, 7, 8, 2, 5, INK)
    return c.geo()


def _gable(c, W, D, y0, H, wall, roof, trim=CREAM, over=1):
    """Two walls with a roof of steps on them; the ridge runs along Z."""
    for y in range(y0, y0 + H):
        k = (y - y0) / float(H)
        w = int(round(W * (1 - k * 0.45))) if k < 0.5 else int(round(W * (0.775 - (k - 0.5) * 1.5)))
        w = max(1, w)
        c.box(-w, w, y, y + 1, -D, D, wall)
        c.box(-w - 1, -w + 1, y, y + 1, -D - over, D + over, roof[y % 2]).box(w - 1, w + 1, y, y + 1, -D - over, D + over, roof[y % 2])
        for z in (-D - over - 1, D + over):
            c.box(-w - 1, -w + 1, y, y + 1, z, z + 1, trim).box(w - 1, w + 1, y, y + 1, z, z + 1, trim)
    c.box(-2, 2, y0 + H, y0 + H + 1, -D - over - 1, D + over + 1, trim)


def barn(seed=1):
    c = Cells(0.5)
    W, D = 11, 13
    for y in range(-2, 13):
        for x in range(-W, W):
            c.box(x, x + 1, y, y + 1, -D, D, RED[(x // 2) % 2])
    _gable(c, W, D, 13, 12, RED[0], ROOF)
    for a, b in ((-W, -W + 1), (W - 1, W)):
        c.box(a, b, -2, 13, D, D + 1, CREAM)
    c.box(-W, W, 12, 13, D, D + 1, CREAM).box(-5, 5, 0, 10, D, D + 1, CREAM).box(-4, 4, 0, 9, D, D + 1, RED[2])
    for i in range(9):
        x = -4 + int(i * 8 / 9)
        c.box(x, x + 1, i, i + 1, D + 1, D + 2, CREAM).box(-x - 1, -x, i, i + 1, D + 1, D + 2, CREAM)
    c.box(-3, 3, 15, 20, D, D + 1, CREAM).box(-2, 2, 16, 19, D + 1, D + 2, LAMP, GLOW)
    for x in (-9, 7):
        c.box(x, x + 2, 5, 8, D, D + 1, LAMP, GLOW)
    for z in range(-10, 10, 6):
        c.box(-W - 1, -W, 5, 8, z, z + 3, LAMP, GLOW).box(W, W + 1, 5, 8, z, z + 3, LAMP, GLOW)
    return c.geo(low=99)


def silo(h=13.0):
    c = Cells(0.5)
    H = int(h * 2)
    for y in range(-2, H):
        col = rgb("c8d2de") if y % 4 else rgb("98a6b8")
        c.box(-3, 3, y, y + 1, -4, 4, col).box(-4, 4, y, y + 1, -3, 3, col)
    for k, w in enumerate((4, 4, 3, 2)):
        c.box(-w, w, H + k, H + k + 1, -w + (w == 4), w - (w == 4), RED[k % 2])
    c.box(-1, 1, 0, H, 4, 5, WOOD[2])
    return c.geo(low=99)


def house(col=rgb("ffe7b0"), seed=1):
    c = Cells(0.5)
    W, D = 8, 7
    c.box(-W, W, -2, 1, -D, D, rgb("a89a90"))
    for y in range(1, 11):
        c.box(-W, W, y, y + 1, -D, D, col if y % 3 else mul(col, 0.92))
    for k in range(9):
        w = W + 1 - k
        c.box(-w, w, 11 + k, 12 + k, -D - 1, D + 1, RED[k % 2]).box(-w + 1, w - 1, 11 + k, 12 + k, D, D + 1, col).box(-w + 1, w - 1, 11 + k, 12 + k, -D - 1, -D, col)
    c.box(4, 7, 14, 22, -3, 0, rgb("b06a52")).box(4, 7, 21, 22, -3, 0, CREAM)
    c.box(-2, 2, 1, 7, D, D + 1, WOOD[1]).box(1, 2, 4, 5, D + 1, D + 2, STRAW[2])
    for x in (-7, 4):
        c.box(x, x + 3, 4, 8, D, D + 1, LAMP, GLOW).box(x, x + 3, 3, 4, D, D + 2, CREAM).box(x - 1, x, 4, 8, D, D + 1, GREEN[2]).box(x + 3, x + 4, 4, 8, D, D + 1, GREEN[2])
    c.box(-1, 1, 14, 17, D + 1, D + 2, LAMP, GLOW)
    c.box(-W, W, 0, 1, D, D + 4, WOOD[1]).box(-W, W, 9, 10, D, D + 5, RED[1])
    for x in (-W, W - 1):
        c.box(x, x + 1, 1, 9, D + 3, D + 4, CREAM)
    return c.geo(low=99)


def windmill():
    c = Cells(0.5)
    for y in range(-2, 26):
        w = 7 - y // 7
        col = CREAM if y % 6 else mul(CREAM, 0.9)
        c.box(-w, w, y, y + 1, -w + 1, w - 1, col).box(-w + 1, w - 1, y, y + 1, -w, w, col)
    for k, w in enumerate((5, 5, 4, 3, 2)):
        c.box(-w, w, 26 + k, 27 + k, -w, w, RED[k % 2])
    c.box(-2, 2, 0, 6, 6, 8, WOOD[1]).box(-1, 1, 13, 16, 5, 6, LAMP, GLOW)
    c.box(-1, 1, 23, 25, 4, 8, WOOD[2])
    for k in range(3, 19):       # four sails
        a = k
        for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            x, y = sx * a * 7 // 10, 24 + sy * a * 7 // 10
            c.box(x - 1, x + 1, y - 1, y + 1, 8, 9, WOOD[1])
            if k > 5:
                for t in range(1, 5):
                    px, py = x + (t if sx * sy > 0 else -t) * 7 // 10, y - t * 7 // 10
                    c.put(px, py, 8, CREAM if (k + t) % 4 else RED[2])
    return c.geo(low=99)


def cow(seed=1):
    c = Cells(0.25)
    w, k = CREAM, rgb("3a2e38") if seed % 2 else rgb("a8623a")
    for x in (-3, 2):
        for z in (-6, 4):
            c.box(x, x + 1, 0, 4, z, z + 2, w)
    c.box(-3, 3, 4, 9, -7, 6, w).box(-3, 0, 6, 9, -5, 0, k).box(1, 3, 5, 8, -2, 3, k).box(-3, -2, 4, 6, 2, 5, k).box(-1, 1, 3, 4, -5, -2, rgb("ff9ab0"))
    c.box(-2, 2, 7, 11, 6, 9, k).box(-2, 2, 7, 9, 9, 10, rgb("ffb0c0")).box(-1, 1, 9, 11, 9, 10, w)
    c.box(-3, -2, 11, 12, 7, 8, rgb("e8dcc0")).box(2, 3, 11, 12, 7, 8, rgb("e8dcc0")).box(-4, -2, 9, 10, 7, 8, k).box(2, 4, 9, 10, 7, 8, k)
    c.box(0, 1, 5, 9, -8, -7, k)
    for x in (-3, 2):
        c.box(x, x + 1, 9, 10, 8, 9, INK)
    return c.geo()


def scarecrow(seed=1):
    c = Cells(0.25)
    sh = (rgb("3f7ad8"), rgb("d8443a"))[seed % 2]
    c.box(0, 1, 0, 8, 0, 1, WOOD[2]).box(-7, 8, 9, 11, 0, 1, sh).box(-2, 3, 6, 11, -1, 2, sh).box(-9, -7, 9, 11, 0, 1, STRAW[2]).box(8, 10, 9, 11, 0, 1, STRAW[2]).box(-2, 3, 4, 6, -1, 2, rgb("5a6ab0"))
    c.box(-1, 2, 11, 15, -1, 2, STRAW[1]).box(-3, 4, 15, 16, -3, 4, WOOD[0]).box(-1, 2, 16, 18, -1, 2, WOOD[0]).box(-1, 2, 16, 17, -1, 2, RED[0])
    for x in (-1, 1):
        c.put(x, 13, 1, INK)
    c.put(0, 12, 2, PUMP[0])
    return c.geo()


def apples():
    c = Cells(0.2)
    c.box(-4, 4, 0, 4, -3, 3, WOOD[1]).box(-3, 3, 3, 4, -2, 2, WOOD[2])
    for x in range(-3, 3):
        for z in range(-2, 2):
            c.put(x, 4 - (x + z) % 2, z, (RED[2], RED[0], rgb("9ad83c"))[(x * 2 + z) % 3])
    return c.geo()


def crow():
    c = Cells(0.15)
    k = rgb("33304a")
    c.box(-1, 1, 1, 4, -3, 2, k).box(-1, 1, 3, 6, 1, 3, k).box(0, 1, 4, 5, 3, 5, PUMP[0]).box(-1, 1, 3, 4, -5, -3, k)
    return c.geo()


def big_barn(length=46.0, half=11.4, ph=9.5):
    """The road goes through along Z: stalls with lamps and hay at the sides, a loft above."""
    s = 1.0
    c = Cells(s)
    p, D = int(math.ceil(half)), int(length / 2)
    W = p + 4
    Q = int(ph)
    for z in range(-D, D):
        rib = z % 6 == 0
        for sx in (-1, 1):
            a, b = sorted((sx * W, sx * (W - 1)))
            c.box(a, b, -3, Q + 2, z, z + 1, RED[(z // 2) % 2] if not rib else CREAM)
            if z % 6 in (2, 3, 4) and -D + 2 < z < D - 3:
                c.box(a, b, 4, 7, z, z + 1, LAMP, GLOW)
            a, b = sorted((sx * p, sx * (p + 1)))
            if rib:
                c.box(a, b, 0, Q, z, z + 1, WOOD[0])
            c.box(a, b, 0, 2, z, z + 1, WOOD[(z // 2) % 3])
            a, b = sorted((sx * (p + 1), sx * (W - 1)))
            c.box(a, b, 0, 1 + (z % 6 in (1, 2)) * 2, z, z + 1, STRAW[z % 3])
        c.box(-W, W, Q, Q + 1, z, z + 1, WOOD[(z // 2) % 3] if not rib else WOOD[2])
        if rib:
            c.box(-p, p, Q - 1, Q, z, z + 1, WOOD[2])
            for x in (-6, 5):
                c.box(x, x + 1, Q - 2, Q - 1, z, z + 1, LAMP, GLOW)
    H = 12
    for y in range(Q + 1, Q + 1 + H):
        k = (y - Q - 1) / float(H)
        w = int(round((W + 1) * (1 - k * 0.42))) if k < 0.5 else int(round((W + 1) * (0.79 - (k - 0.5) * 1.5)))
        for z in (-D, D - 1):
            for x in range(-w, w):
                c.put(x, y, z, RED[(x // 2) % 2])
        c.box(-w - 1, -w + 2, y, y + 1, -D - 1, D + 1, ROOF[y % 2]).box(w - 2, w + 1, y, y + 1, -D - 1, D + 1, ROOF[y % 2])
        for z in (-D - 2, D + 1):
            c.box(-w - 1, -w + 1, y, y + 1, z, z + 1, CREAM).box(w - 1, w + 1, y, y + 1, z, z + 1, CREAM)
    c.box(-2, 2, Q + 1 + H, Q + 2 + H, -D - 2, D + 2, CREAM)
    for z, zz in ((-D - 1, -D), (D, D + 1)):
        c.box(-W, W, Q, Q + 1, z, zz, CREAM)
        for sx in (-1, 1):
            a, b = sorted((sx * p, sx * (p + 1)))
            c.box(a, b, -2, Q, z, zz, CREAM)
            a, b = sorted((sx * (p + 1), sx * W))
            c.box(a, b, -2, Q, z, zz, RED[1])
        c.box(-3, 3, Q + 4, Q + 9, z, zz, CREAM).box(-2, 2, Q + 5, Q + 8, z, zz, LAMP, GLOW)
    return c.geo(low=-9)


def covered_bridge(length=26.0, half=11.0, h=7.5):
    """A roof over the road: posts, a lattice, red shingles."""
    c = Cells(1.0)
    p, D = int(math.ceil(half)), int(length / 2)
    H = int(h)
    for sx in (-1, 1):
        a, b = sorted((sx * p, sx * (p + 1)))
        for z in range(-D, D):
            c.box(a, b, -2, 1, z, z + 1, RED[(z // 2) % 2]).box(a, b, H - 1, H, z, z + 1, CREAM)
            if z % 5 == (-D) % 5 or z == D - 1:
                c.box(a, b, 0, H, z, z + 1, CREAM)
            else:
                c.put(a, 1 + (z + D) % 5 % (H - 2), z, WOOD[1])
    for k in range(6):
        w = p + 2 - k * 2 - (k > 3)
        for sx in (-1, 1):
            a, b = sorted((sx * max(w - 3, 0), sx * w))
            c.box(a, b, H + k, H + k + 1, -D - 1, D + 1, ROOF[k % 2])
        if w > 3:
            for z in (-D, D - 1):
                c.box(-w + 2, w - 2, H + k, H + k + 1, z, z + 1, RED[k % 2])
    c.box(-1, 1, H + 6, H + 7, -D - 1, D + 1, CREAM)
    for z in range(-D + 3, D, 6):
        c.box(-1, 1, H - 1, H, z, z + 1, LAMP, GLOW)
    return c.geo(low=-9)


def wall_bank(half=9.0):
    """The stone wall under the edge of a jump, looks along +Z."""
    c = Cells(1.0)
    n = int(half + 1)
    st = (rgb("a89a90"), rgb("978a82"), rgb("b8aaa0"))
    for y in range(-12, 0):
        for x in range(-n, n):
            c.box(x, x + 1, y, y + 1, -2, 0, WOOD[1] if y == -1 else st[(x // 2 + y) % 3])
    return c.geo(low=-99)


def far_hill(w=80.0, h=22.0, seed=1):
    s = 4.0
    c = Cells(s)
    o = Vector((seed * 5.3, 0, seed))
    n = int(w / s)
    pal = (rgb("d8b848"), rgb("a8b848"), rgb("e08a3a"), rgb("8aa840"))
    for x in range(-n, n):
        for z in range(-n // 2, n // 2):
            q = math.hypot(x / n, z / (n / 2))
            if q < 1:
                H = max(1, int(round(h * (1 - q * q) * (0.7 + 0.6 * mnoise.noise(Vector((x * 0.16, z * 0.2, 0)) + o)) / s)))
                col = pal[(x // 4 + z // 4 * 2 + seed) % 4]
                for y in range(-1, H):
                    c.put(x, y, z, col)
                if (x * 7 + z * 13 + seed) % 11 == 0:
                    c.box(x, x + 1, H, H + 2, z, z + 1, LEAVES[(x + z) % 3][0])
    return c.geo(low=-99)
