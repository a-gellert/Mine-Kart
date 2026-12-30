"""Scenery of the islands in the clouds. Cubes put by hand (blk.Cells): metres, y = 0 on the ground, the front looks along +Z."""
import math
import random

from mathutils import Vector, noise as mnoise

from blk import Cells, mix, mul
from geo import *  # noqa: F403

WHITE = (rgb("f4f6ff"), rgb("e4e8fa"), rgb("ffffff"), rgb("d2d8f2"))
GOLD, GOLD_D = rgb("ffcf4a"), rgb("e8a02e")
CLOUD = (rgb("ffffff"), rgb("f6f0ff"), rgb("e6dcf8"))
ROCK = (rgb("b9a5d8"), rgb("a58fc8"), rgb("cbb9e6"), rgb("8f7ab4"))
GRASS = (rgb("62c46a"), rgb("7ad87c"), rgb("4aa858"))
PINK, MINT, LILAC, SKY, CORAL = rgb("ff9ad0"), rgb("8af0c8"), rgb("b48aff"), rgb("6ac4ff"), rgb("ff7a6a")
WATER = (rgb("7fdcff"), rgb("b8f0ff"))
INK = rgb("3a3462")
WOOD = rgb("a8765a")
BOW = [rgb(q) for q in ("ff5a6a", "ff9a3c", "ffd83c", "5fdc6a", "3fb8ff", "6a7cff", "c06aff")]
BLOOM = ((rgb("ff9ad0"), rgb("ffb8e0"), rgb("f07ab8")), (rgb("c4a0ff"), rgb("dcc4ff"), rgb("a47cf0")), (rgb("ffe27a"), rgb("fff0a8"), rgb("f0c04a")), (rgb("7ae0a8"), rgb("a0f0c4"), rgb("56c48a")))


def hollow(c, keep=None):
    """Nobody sees the middle: one colour there, so the faces are not made anyway, but the search is faster."""
    return c


def blossom(kind=0, h=6.0, seed=1):
    c = Cells(0.6)
    H = int(h / 0.6)
    t = H // 2 - 1
    c.box(-1, 1, -2, t + 1, -1, 0, WOOD).box(-1, 0, -2, t + 1, -1, 1, WOOD)
    L = BLOOM[kind % 4]
    o = Vector((seed * 3.3, 0, 0))
    balls = [(0, t + H * 0.26, 0, H * 0.30), (H * 0.2, t + H * 0.12, 0.5, H * 0.20), (-H * 0.17, t + H * 0.16, -H * 0.12, H * 0.20), (0, t + H * 0.12, H * 0.2, H * 0.17)]
    R = H // 2 + 1
    for x in range(-R, R):
        for z in range(-R, R):
            for y in range(t - 2, H + 3):
                d = min(math.sqrt((x + .5 - bx) ** 2 + ((y + .5 - by) * 1.1) ** 2 + (z + .5 - bz) ** 2) / br for bx, by, bz, br in balls)
                if d + 0.14 * mnoise.noise(Vector((x, y, z)) * 0.35 + o) < 0.95:
                    q = (y - t) / float(H - t)
                    c.put(x, y, z, L[1] if q > 0.62 else L[2] if q < 0.22 else L[0])
    return c.geo(low=-99)


def cloud(w=8.0, seed=1):
    """A lump of cloud, flat below."""
    s = 1.0
    c = Cells(s)
    rnd = random.Random(seed)
    balls = [(rnd.uniform(-w * 0.5, w * 0.5), rnd.uniform(-w * 0.2, w * 0.2), w * rnd.uniform(0.18, 0.34)) for _ in range(6)] + [(0, 0, w * 0.38)]
    n = int(w)
    for x in range(-n, n):
        for z in range(-n, n):
            top = max((br * br - (x + .5 - bx) ** 2 - ((z + .5 - bz) * 1.2) ** 2 for bx, bz, br in balls), default=0)
            if top > 0:
                H = max(1, int(round(math.sqrt(top) * 0.85)))
                c.box(x, x + 1, 0, H, z, z + 1, CLOUD[0]).put(x, 0, z, CLOUD[1 + (H > 1)])
    return c.geo(low=-99)


def island(r=10.0, depth=12.0, seed=1, fall=True, top="tree"):
    """A rock that hangs in the air: grass above, a cone of stone below, a stream that falls down."""
    s = 1.0
    c = Cells(s)
    o = Vector((seed * 2.7, seed * 1.3, 0))
    n = int(r) + 2
    for x in range(-n, n):
        for z in range(-n, n):
            a = math.atan2(x + .5, z + .5)
            q = math.hypot(x + .5, z + .5) / (r * (1 + 0.22 * mnoise.noise(Vector((math.sin(a) * 1.6, math.cos(a) * 1.6, 0)) + o)))
            if q < 1:
                D = int(depth * (1 - q ** 1.5) * (0.8 + 0.35 * mnoise.noise(Vector((x * 0.3, z * 0.3, 5)) + o))) + 2
                c.box(x, x + 1, -D, -1, z, z + 1, ROCK[0])
                for y in range(-D, -1):
                    c.put(x, y, z, ROCK[(y // 2 + (x + z) // 4) % 3])
                c.put(x, -1, z, GRASS[0]).put(x, 0, z, GRASS[1] if (x + z * 2) % 7 else BLOOM[(x + z) % 3][0])
    if fall:
        k = max(z for x, y, z in c.c if y == 0 and x == 0)
        c.box(-2, 1, 0, 1, -int(r * 0.4), k + 1, WATER[0], GLOW).box(-2, 1, -int(depth * 1.5), 1, k + 1, k + 2, WATER[0], GLOW).box(-1, 0, -int(depth * 1.5), 1, k + 1, k + 2, WATER[1], GLOW)
    return c.geo(low=-99)


def crystal(seed=1, h=4.0):
    rnd = random.Random(seed)
    c = Cells(0.5)
    col = (SKY, PINK, MINT)[seed % 3]
    H = int(h * 2)
    c.box(-1, 1, -1, H, -1, 1, col, GLOW).put(-1, H, -1, mix(col, WHITE[2], 0.6), GLOW).box(-1, 0, H - 3, H, 0, 1, mix(col, WHITE[2], 0.4), GLOW)
    for _ in range(3):
        x, z = rnd.choice((-3, 2)), rnd.randrange(-2, 2)
        c.box(x, x + 1, -1, rnd.randrange(3, max(4, H - 2)), z, z + 1, col, GLOW)
    return c.geo()


def column(h=7.0):
    c = Cells(0.5)
    H = int(h * 2)
    c.box(-2, 2, -2, 1, -2, 2, WHITE[1]).box(-1, 1, 1, H, -1, 1, WHITE[0]).box(-2, 2, H, H + 1, -2, 2, GOLD).box(-2, 2, H + 1, H + 2, -2, 2, WHITE[2])
    return c.geo()


def gazebo():
    c = Cells(0.5)
    c.box(-7, 7, -4, 1, -7, 7, WHITE[1]).box(-6, 6, 1, 2, -6, 6, WHITE[2])
    for x in (-6, 4):
        for z in (-6, 4):
            c.box(x, x + 2, 2, 12, z, z + 2, WHITE[0]).box(x, x + 2, 3, 4, z, z + 2, GOLD)
    c.box(-7, 7, 12, 14, -7, 7, WHITE[2]).box(-7, 7, 13, 14, -7, 7, GOLD)
    for k in range(6):
        c.box(-6 + k, 6 - k, 14 + k, 15 + k, -6 + k, 6 - k, (SKY, PINK)[k % 2])
    c.box(-1, 1, 20, 22, -1, 1, GOLD).box(-1, 1, 3, 6, -1, 1, SKY, GLOW)
    return c.geo(low=99)


def sky_castle():
    """The castle in the clouds: white towers, roofs like sweets, a big star."""
    c = Cells(1.5)
    roofs = (PINK, SKY, LILAC, MINT)

    def tower(x0, z0, w, h, k):
        for y in range(-3, h):
            c.box(x0, x0 + w, y, y + 1, z0, z0 + w, WHITE[0] if y % 4 else WHITE[3])
        for y in range(3, h - 1, 4):
            m = x0 + w // 2
            c.box(m, m + 1, y, y + 2, z0 - 0, z0 + 1, GOLD, GLOW).box(m, m + 1, y, y + 2, z0 + w - 1, z0 + w, GOLD, GLOW)
            c.box(x0, x0 + 1, y, y + 2, z0 + w // 2, z0 + w // 2 + 1, GOLD, GLOW).box(x0 + w - 1, x0 + w, y, y + 2, z0 + w // 2, z0 + w // 2 + 1, GOLD, GLOW)
        c.box(x0 - 1, x0 + w + 1, h, h + 1, z0 - 1, z0 + w + 1, GOLD)
        for q in range(w + 3):
            d = q * w // (2 * (w + 3))
            c.box(x0 + d, x0 + w - d, h + 1 + q, h + 2 + q, z0 + d, z0 + w - d, roofs[k % 4] if q % 3 else mul(roofs[k % 4], 0.86))
        c.box(x0 + w // 2, x0 + w // 2 + 1, h + w + 4, h + w + 6, z0 + w // 2, z0 + w // 2 + 1, GOLD)
    c.box(-9, 9, -3, 9, -6, 6, WHITE[0]).box(-10, 10, 9, 10, -7, 7, WHITE[2])
    for x in range(-10, 10, 2):
        c.box(x, x + 1, 10, 11, -7, 7, WHITE[2])
    tower(-11, -8, 5, 15, 0)
    tower(6, -8, 5, 18, 1)
    tower(-11, 3, 5, 12, 2)
    tower(6, 3, 5, 13, 3)
    tower(-4, -4, 7, 23, 0)
    c.box(-2, 2, 0, 6, 6, 7, GOLD).box(-1, 1, 0, 5, 6, 8, rgb("fff2b0"), GLOW)
    for x in (-6, -5, 4, 5):
        c.box(x, x + 1, 3, 6, 5, 6, SKY, GLOW)
    return c.geo(low=99)


def rainbow(R=40.0, w=1.2, s=2.0):
    """An arch of seven colours, stands across Z."""
    c = Cells((s, s, s * 1.5))
    n = int(R / s)
    for x in range(-n, n):
        for y in range(0, n):
            d = math.hypot(x + 0.5, y + 0.5)
            k = int((n - d) / w)
            if 0 <= n - d and k < 7:
                c.put(x, y, 0, BOW[k], GLOW)
    return c.geo(low=-99)


def airship(seed=1):
    c = Cells(1.0)
    a, b = ((CORAL, WHITE[2]), (SKY, GOLD), (LILAC, WHITE[2]))[seed % 3]
    for z in range(-11, 11):
        R = 5.2 * math.sqrt(max(0.0, 1 - ((z + .5) / 11.2) ** 2))
        for x in range(-6, 6):
            for y in range(-6, 6):
                if math.hypot(x + .5, y + .5) < R:
                    c.put(x, y + 9, z, a if int((math.atan2(y + .5, x + .5) + math.pi) / math.pi * 5) % 2 else b)
    c.box(-1, 1, 9, 15, -12, -8, GOLD_D).box(-5, 5, 8, 10, -12, -8, GOLD_D)
    c.box(-2, 2, 0, 3, -4, 5, WOOD).box(-2, 2, 2, 3, -4, 5, GOLD).box(-1, 1, 1, 2, 5, 6, rgb("fff2b0"), GLOW)
    for z in (-3, 3):
        c.box(-2, -1, 3, 5, z, z + 1, INK).box(1, 2, 3, 5, z, z + 1, INK)
    for p in [p for p in c.c if all((p[0] + i, p[1] + j, p[2] + k) in c.c for i, j, k in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))]:
        c.c[p] = (a, MATTE)
    return c.geo(low=-99)


def star_post(col=GOLD):
    c = Cells(0.25)
    c.box(-1, 1, -2, 12, -1, 1, WHITE[1]).box(-2, 2, -2, 1, -2, 2, WHITE[3])
    c.box(-1, 1, 12, 19, 0, 1, col, GLOW).box(-4, 4, 14, 17, 0, 1, col, GLOW).box(-2, 2, 13, 18, 0, 1, col, GLOW).box(-1, 1, 15, 16, 1, 2, WHITE[2], GLOW)
    return c.geo()


def puff(k=1):
    """A spectator: a little cloud with a face."""
    c = Cells(0.2)
    col = (CLOUD[0], rgb("ffe0f0"), rgb("d8ecff"), rgb("fff4c8"))[k % 4]
    c.box(-4, 4, 1, 6, -2, 3, col).box(-3, 3, 0, 8, -2, 2, col).box(-2, 3, 8, 9, -1, 2, col).box(-5, -4, 2, 5, -1, 2, col).box(4, 5, 2, 4, -1, 2, col)
    c.box(-2, -1, 3, 5, 3, 4, INK).box(1, 2, 3, 5, 3, 4, INK).put(-3, 2, 3, PINK).put(2, 2, 3, PINK)
    if k % 5 == 0:
        c.box(-1, 1, 9, 10, 0, 1, GOLD).put(-2, 10, 0, GOLD).put(1, 10, 0, GOLD)
    return c.geo()


def rail(L=4.0):
    """A white balustrade with gold on top."""
    c = Cells((0.2, 0.25, 0.25))
    n = int(L * 2)
    c.box(-1, 1, -3, 1, -n, n, WHITE[1]).box(-1, 1, 3, 4, -n, n, GOLD)
    for z in range(-n, n, 4):
        c.box(-1, 1, 1, 3, z, z + 1, WHITE[0])
    return c.geo(low=99)


def bow_rail(L=4.0):
    """Edge of the rainbow road: a low bar of light."""
    c = Cells((0.2, 0.2, 0.5))
    n = int(L)
    for k in range(-n, n, 2):
        c.box(-1, 1, 0, 2, k, k + 2, BOW[(k // 2) % 7], GLOW)
    return c.geo(low=-99)


def cliff(half=10.0):
    """The rock under the edge of a jump, looks along +Z."""
    c = Cells(1.0)
    n = int(half + 1)
    for y in range(-26, 0):
        o = -1 if y < -14 else 0
        for x in range(-n, n):
            c.box(x, x + 1, y, y + 1, -2, 1 + o, GRASS[1] if y == -1 else ROCK[(x // 3 + y // 2) % 3])
    c.box(-4, 4, -26, -1, 1, 2, WATER[0], GLOW).box(-2, 1, -26, -1, 1, 2, WATER[1], GLOW)
    return c.geo(low=-99)


def waterfall(h=22.0, w=4.0):
    """Water over an edge: +Z is outside, the top is at y = 0."""
    c = Cells(0.5)
    n = int(w)
    for y in range(-int(h * 2), 1):
        for x in range(-n, n):
            if (x * 5 + y // 3) % 7 < 6 or y > -4:
                c.put(x, y, 0 if y < 0 else -1, WATER[(x + y // 5) % 3 == 0], GLOW)
    c.box(-n, n, 0, 1, -8, 0, WATER[0], GLOW)
    return c.geo(low=-99)


def flowers(seed=1):
    rnd = random.Random(seed)
    c = Cells(0.2)
    for _ in range(6):
        x, z, h = rnd.randrange(-5, 5), rnd.randrange(-5, 5), rnd.randrange(2, 4)
        col = BLOOM[rnd.randrange(3)][0]
        c.box(x, x + 1, 0, h, z, z + 1, GRASS[2]).box(x - 1, x + 2, h, h + 1, z, z + 1, col).box(x, x + 1, h, h + 1, z - 1, z + 2, col).put(x, h + 1, z, GOLD)
    return c.geo()


def mill():
    c = Cells(0.5)
    for y in range(-2, 20):
        w = 5 - y // 9
        c.box(-w, w, y, y + 1, -w, w, WHITE[0] if y % 5 else SKY)
    for k in range(6):
        c.box(-5 + k, 5 - k, 20 + k, 21 + k, -5 + k, 5 - k, CORAL if k % 2 else PINK)
    c.box(-1, 1, 17, 19, 3, 7, GOLD).box(-1, 1, 0, 5, 4, 6, GOLD_D).box(-1, 1, 9, 12, 4, 5, rgb("fff2b0"), GLOW)
    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for k in range(1, 12):
            x, y = sx * k, 18 + sy * k
            c.put(x - (sx < 0), y - (sy < 0), 7, GOLD_D)
            if k > 2:
                for t in (1, 2):
                    c.put(x - (sx < 0) + sy * t, y - (sy < 0) + sx * t, 7, BOW[(k + t) % 7])
    return c.geo(low=99)


def far_island(w=60.0, seed=1):
    """A country in the sky, far away: a green top, a cone below, sometimes a tower."""
    s = 5.0
    c = Cells(s)
    n = int(w / s)
    o = Vector((seed * 3.1, seed, 0))
    for x in range(-n, n):
        for z in range(-n, n):
            q = math.hypot(x + .5, z + .5) / n
            e = 0.25 * mnoise.noise(Vector((x * 0.3, z * 0.3, 0)) + o)
            if q + e < 1:
                D = int(n * 0.9 * (1 - (q + e)) ** 0.8) + 1
                for y in range(-D, 0):
                    c.put(x, y, z, ROCK[(y + x // 2) % 3])
                H = int(3 * (1 - q) * (1 + e * 3))
                c.box(x, x + 1, 0, H + 1, z, z + 1, GRASS[(x + z) % 2])
    if seed % 2:
        c.box(-1, 1, 2, 9, -1, 1, WHITE[0]).box(-2, 2, 9, 10, -2, 2, PINK).box(-1, 1, 10, 12, -1, 1, PINK)
    return c.geo(low=-99)
