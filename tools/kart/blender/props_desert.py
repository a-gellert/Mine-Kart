"""Scenery of the desert of the pharaoh cats. Cubes put by hand (blk.Cells): metres, y = 0 on the ground, the front looks along +Z."""
import math
import random

from mathutils import Vector, noise as mnoise

import props as PR
from blk import Cells, box, join, mix, mul
from geo import *  # noqa: F403

SAND = (rgb("e8b968"), rgb("f6d08a"), rgb("d29c50"))
STONE = (rgb("e0b478"), rgb("eec68c"), rgb("d0a066"), rgb("f6d8a0"))
RED = (rgb("c8623a"), rgb("dc7a48"), rgb("b04f34"), rgb("eb965c"))
GOLD, GOLD_D = rgb("ffc42e"), rgb("d8901c")
BLUE, TURQ, RUBY = rgb("2456c8"), rgb("1fc4b8"), rgb("e8402e")
LINEN, INK = rgb("f8ecd0"), rgb("2a1c30")
GLYPH = (rgb("35f0dc"), rgb("ffc93c"))
FIRE = (rgb("ff7a18"), rgb("ffd84a"), rgb("fff6b8"))


def flame(c, x, y, z, n=1):
    """A fire of cubes that glow."""
    c.box(x - n, x + n, y, y + n, z - n, z + n, FIRE[0], GLOW)
    c.box(x - n + (n > 1), x + n - (n > 1), y + n, y + 2 * n, z - n + (n > 1), z + n - (n > 1), FIRE[1], GLOW)
    c.box(x - 1 if n > 1 else x, x + 1, y + 2 * n, y + 3 * n, z - 1 if n > 1 else z, z + 1, FIRE[2], GLOW)


def brazier(h=2.0):
    c = Cells(0.25)
    H = int(h / 0.25)
    c.box(-3, 3, -2, 1, -3, 3, STONE[2]).box(-1, 1, 1, H - 1, -1, 1, GOLD_D)
    c.box(-3, 3, H - 1, H + 1, -3, 3, GOLD).box(-2, 2, H, H + 1, -2, 2, INK)
    flame(c, 0, H + 1, 0, 2)
    return c.geo()


def cat_sphinx(seed=1):
    """A lying lion with the head of a cat in a striped headcloth, on a pedestal."""
    c = Cells(0.5)
    s = STONE
    c.box(-4, 4, -2, 2, -8, 8, s[2]).box(-4, 4, 2, 3, -8, 8, s[3])
    c.box(-3, 3, 3, 6, -7, 2, s[1]).box(-3, 3, 6, 7, -6, 1, s[1])      # the body
    for x in (-3, 1):
        c.box(x, x + 2, 3, 5, 2, 7, s[1]).box(x, x + 2, 3, 4, 7, 8, s[3])  # paws
        c.box(x - (x < 0), x + 2 + (x > 0), 3, 6, -7, -3, s[0])
    c.box(3, 4, 3, 4, -8, -3, s[0])
    c.box(-3, 3, 6, 12, 0, 4, s[3])                                    # the head
    for y in range(6, 13):                                              # the cloth
        col = BLUE if y % 2 else GOLD
        w = 5 if y < 10 else 4
        c.box(-w, -3, y, y + 1, 0, 3, col).box(3, w, y, y + 1, 0, 3, col).box(-w + 1, w - 1, y, y + 1, -1, 0, col)
    c.box(-4, 4, 12, 13, -1, 4, GOLD)
    for x in (-3, 1):
        c.box(x, x + 2, 13, 14, 0, 2, s[3]).box(x + (x > 0), x + 1 + (x > 0), 14, 15, 0, 2, s[3])
    c.box(-1, 1, 13, 14, 3, 5, RUBY)
    for x in (-2, 1):
        c.box(x, x + 1, 9, 10, 4, 5, TURQ, GLOW)
        c.box(x - (x < 0), x + 1 + (x > 0), 10, 11, 4, 5, INK)
    c.box(-1, 1, 7, 8, 4, 5, rgb("8a4a34"))
    return c.geo()


def obelisk(h=12.0, seed=1):
    c = Cells(0.5)
    H = int(h * 2)
    c.box(-3, 3, -2, 2, -3, 3, STONE[2])
    for y in range(2, H):
        w = 2 if y < H * 0.62 else 1
        c.box(-w, w, y, y + 1, -w, w, STONE[1] if y % 5 else STONE[2])
        if y % 5 in (1, 2, 3) and w == 2 and y < H - 3:
            k = (y * 7 + seed) % 3
            for z, zz in ((w - 1, w), (-w, -w + 1)):
                c.box(-1 + (k == 0), 1 - (k == 2), y, y + 1, z, zz, GLYPH[(y // 5) % 2], GLOW)
    c.box(-1, 1, H, H + 1, -1, 1, GOLD).box(-1, 0, H + 1, H + 2, -1, 0, GOLD)
    return c.geo()


def lotus_column(h=9.0, seed=1, broken=False):
    c = Cells(0.5)
    H = int(h * 2) if not broken else int(h * (0.9 + 0.2 * (seed % 3)))
    c.box(-3, 3, -2, 1, -3, 3, STONE[2])
    cols = (STONE[1], STONE[1], STONE[3], TURQ, STONE[1], RUBY)
    for y in range(1, H):
        col = cols[(y // 2) % 6] if y > 3 else STONE[0]
        c.box(-2, 2, y, y + 1, -1, 1, col).box(-1, 1, y, y + 1, -2, 2, col).box(-2, 2, y, y + 1, -2, 2, mul(col, 0.93) if y % 2 else col)
    if broken:
        c.box(-2, 0, H, H + 1, -2, 1, STONE[1]).box(-2, -1, H + 1, H + 2, -2, 0, STONE[3])
    else:
        for k, w in enumerate((2, 3, 4)):
            c.box(-w, w, H + k, H + k + 1, -w, w, (TURQ, GOLD, TURQ)[k])
        c.box(-3, 3, H + 3, H + 5, -3, 3, STONE[3])
    return c.geo()


def fallen_column(seed=1):
    c = Cells(0.5)
    for k in range(3):
        z = k * 5 - 7
        o = (k * seed) % 2
        c.box(-2 + o, 2 + o, -1, 3, z, z + 4 + (k % 2), STONE[k % 3]).box(-1 + o, 1 + o, 3, 4, z, z + 4, STONE[1])
    return c.geo()


def temple(seed=1):
    """The front of a temple: two rows of columns under a painted beam, a door with light inside, pharaohs at the sides."""
    c = Cells(0.5)
    c.box(-22, 22, -4, 2, -8, 8, STONE[2]).box(-20, 20, 0, 1, 8, 10, STONE[0])
    c.box(-20, 20, 2, 20, -8, -4, STONE[0])
    c.box(-3, 3, 2, 13, -5, -4, None).box(-3, 3, 2, 13, -6, -5, rgb("ffb648"), GLOW).box(-4, 4, 13, 14, -4, -3, GOLD)
    for x in (-18, -11, 8, 15):
        for y in range(2, 18):
            c.box(x, x + 3, y, y + 1, 3, 6, (STONE[1], STONE[1], TURQ, STONE[1], RUBY, STONE[1])[(y // 2) % 6])
        c.box(x - 1, x + 4, 18, 20, 2, 7, GOLD if x in (-11, 8) else TURQ)
    c.box(-21, 21, 20, 24, -8, 7, STONE[1]).box(-22, 22, 24, 26, -9, 8, STONE[3])
    for x in range(-20, 20, 4):
        c.box(x, x + 2, 21, 23, 7, 8, (BLUE, RUBY, TURQ, GOLD)[(x // 4) % 4])
    c.box(-2, 2, 26, 30, 4, 7, GOLD).box(-1, 1, 27, 29, 7, 8, RUBY, GLOW)      # the sun with wings
    for q in (-1, 1):
        for k in range(4):
            a, z = sorted((q * (2 + k * 2), q * (4 + k * 2)))
            c.box(a, z, 28 - k // 2, 30, 5, 7, (TURQ, BLUE)[k % 2])
    return c.geo(low=-9)


def pyramid(hw=36.0, hl=27.0, passage=12.6, ph=10.0, cap=True):
    """A smooth-sided giant of blocks 2 m high; the road goes through along Z. The inside glows with drawings."""
    s = 2.0
    c = Cells(s)
    n, m, p, q = int(hw / s), int(hl / s), int(math.ceil(passage / s)), int(round(ph / s))
    rnd = random.Random(4)
    H = m - 1
    for y in range(-1, H):
        x1, z1 = n - max(y, 0) * (n - 3) // H, m - max(y, 0) * (m - 3) // H
        for x in range(-x1, x1):
            for z in range(-z1, z1):
                if x1 - 2 > x >= -x1 + 2 and z1 - 2 > z >= -z1 + 2 and not (-p - 1 <= x <= p and y <= q):
                    continue  # nobody sees the middle
                if -p <= x < p and y < q:
                    continue
                e = x in (-x1, x1 - 1) or z in (-z1, z1 - 1)
                col = STONE[(x * 3 + z * 5 + y * 7) % 4] if e else mul(STONE[(x + z + y) % 3], 0.92)
                if e and rnd.random() < 0.08:
                    col = SAND[2]
                c.put(x, y, z, col)
    g = c.geo(low=-9)
    if cap:
        t = Cells(s)
        for k in range(3):
            t.box(-3 + k, 3 - k, H + k, H + k + 1, -3 + k, 3 - k, GOLD if k < 2 else rgb("fff0a0"), MATTE if k < 2 else GLOW)
        g = join(g, t.geo(low=-9))
    f = Cells(0.5)
    P, Q, Z = p * 4, q * 4, m * 4
    pic = {  # drawings of light: an eye, a sun, a cat, a scarab
        "eye": ["..#######..", ".#.......#.", "#...###...#", "#..#####..#", "#...###...#", ".#.......#.", "..#######..", "....#..#...", "....#...##."],
        "sun": ["....#....", ".#..#..#.", "..#####..", "..#...#..", "###...###", "..#...#..", "..#####..", ".#..#..#.", "....#...."],
        "cat": [".#...#...", ".##.##...", ".#####...", ".#.#.#...", ".#####...", "..####..#", "..#####.#", ".#######.", ".##.##.#."],
        "bug": ["#..###..#", ".#.###.#.", "..#####..", "###.#.###", "..##.##..", "###.#.###", "..#####..", ".#..#..#.", "#.......#"],
    }
    names = ("eye", "cat", "sun", "bug")
    for side in (-1, 1):
        for k in range(4):
            z0 = -Z + 10 + k * (2 * Z - 20) // 4 + 4
            rows = pic[names[(k + (side > 0) * 2) % 4]]
            col = GLYPH[(k + (side > 0)) % 2]
            for j, row in enumerate(rows):
                for i, ch in enumerate(row):
                    if ch == "#":
                        x = -P if side < 0 else P - 1
                        zz = z0 + (i if side > 0 else len(row) - 1 - i)
                        f.put(x, 4 + (len(rows) - j), zz, col, GLOW)
        a, b = (-P, -P + 1) if side < 0 else (P - 1, P)
        f.box(a, b, 0, 2, -Z, Z, GOLD_D).box(a, b, Q - 2, Q, -Z, Z, BLUE)
    g = join(g, f.geo(low=-9))
    for sz in (-1, 1):     # the frames of the two mouths: a golden cat over the way
        d = Cells(0.5)
        for sx in (-1, 1):
            a, b = sorted((sx * P, sx * (P + 5)))
            for y in range(-2, Q):
                d.box(a, b, y, y + 1, 0, 4, (GOLD, BLUE)[(y // 3) % 2])
        d.box(-P - 7, P + 7, Q, Q + 5, 0, 5, STONE[3]).box(-P - 7, P + 7, Q + 5, Q + 6, 0, 6, GOLD)
        for x in range(-P - 5, P + 5, 5):
            d.box(x, x + 3, Q + 1, Q + 4, 5, 6, (TURQ, RUBY)[(x // 5) % 2])
        y = Q + 6
        d.box(-6, 6, y, y + 9, 0, 5, GOLD).box(-9, -6, y, y + 8, 0, 4, BLUE).box(6, 9, y, y + 8, 0, 4, BLUE)
        d.box(-6, -3, y + 9, y + 12, 1, 4, GOLD).box(3, 6, y + 9, y + 12, 1, 4, GOLD)
        for x in (-4, 2):
            d.box(x, x + 2, y + 4, y + 6, 5, 6, rgb("6bfff0"), GLOW).box(x - 1, x + 3, y + 6, y + 7, 5, 6, INK)
        d.box(-1, 1, y + 2, y + 3, 5, 6, RUBY).box(-3, 3, y + 1, y + 2, 5, 6, INK)
        q_ = d.geo(low=-9).move(0, 0, 0)
        if sz < 0:
            q_ = q_.rot(ry=180)
        g = join(g, q_.move(0, 0, sz * (m * s)))
    return g


def mesa(r=9.0, h=14.0, seed=1):
    """A table of red rock in stripes, wider at the foot."""
    rnd = random.Random(seed)
    c = Cells(1.0)
    n = int(r)
    o = Vector((seed * 3.1, seed * 1.7, 0))
    H = int(h)
    for x in range(-n - 3, n + 3):
        for z in range(-n - 3, n + 3):
            a = math.atan2(x + 0.5, z + 0.5)
            q = math.hypot(x + 0.5, z + 0.5) / (r * (1 + 0.28 * mnoise.noise(Vector((math.sin(a) * 1.5, math.cos(a) * 1.5, 0)) + o)))
            if q > 1.25:
                continue
            hh = H if q < 0.82 else int(H * 0.55) if q < 1.0 else int(H * 0.2) + rnd.randrange(2)
            for y in range(-2, hh):
                top = y == hh - 1
                c.put(x, y, z, RED[3] if top else RED[(y // 2) % 3])
    for p in [p for p in c.c if all((p[0] + a, p[1] + b, p[2] + d) in c.c for a, b, d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)))]:
        c.c[p] = (RED[1], MATTE)
    return c.geo()


def rock_arch(half=12.0, h=11.0, seed=1):
    """A bridge of red rock over the road, the road runs along Z."""
    c = Cells(1.0)
    n = int(half + 1)
    rnd = random.Random(seed)
    for x in range(-n - 7, n + 7):
        for y in range(-2, int(h) + 7):
            q = math.hypot((x + 0.5) / (n + 0.2), max(y, 0) / h)
            top = int(h) + 6 - int((abs(x + 0.5) / (n + 7)) ** 3 * 9)
            if q < 1 or y >= top:
                continue
            d = 3 + (1 if (x * 7 + y * 3) % 5 < 2 else 0) - (1 if y > h + 3 else 0)
            c.box(x, x + 1, y, y + 1, -d, d - (rnd.random() < 0.3), RED[3] if y == top - 1 else RED[(y // 2) % 3])
    return c.geo(low=-9)


def cliff_bank(half=9.0):
    """The wall under the edge of a jump: layers of red rock, looks along +Z."""
    c = Cells(1.0)
    n = int(half + 1)
    for y in range(-16, 0):
        o = 1 if y % 5 < 2 else 0
        c.box(-n - o, n + o, y, y + 1, -2, 0 + (o and y > -12), RED[3] if y == -1 else RED[(y // 2) % 3])
    return c.geo(low=-99)


def tent(c1=RUBY, seed=1):
    c = Cells(0.5)
    for k in range(6):
        w = 6 - k
        c.box(-w, w, k + 2 if k else 0, k + 3, -w, w, c1 if k % 2 else LINEN)
    c.box(-6, 6, 0, 3, -6, 6, c1)
    for x in range(-6, 6, 2):
        for z in ((-6, -5), (5, 6)):
            c.box(x, x + 1, 0, 3, z[0], z[1], LINEN)
    c.box(-2, 2, 0, 4, 5, 6, INK).box(-6, 6, 3, 4, -6, 6, GOLD)
    c.box(-1, 1, 8, 10, -1, 1, GOLD)
    return c.geo()


def camel(seed=1):
    c = Cells(0.25)
    f, d = rgb("d99a52"), rgb("b87838")
    for x in (-3, 1):
        for z in (-6, 4):
            c.box(x, x + 2, 0, 7, z, z + 2, d)
    c.box(-3, 3, 7, 12, -7, 7, f).box(-2, 2, 12, 15, -4, 1, f).box(-1, 1, 15, 16, -3, 0, d)
    c.box(-4, 4, 9, 13, -4, 1, RUBY).box(-4, 4, 9, 10, -4, 1, GOLD)
    c.box(-1, 1, 10, 13, 7, 10, f).box(-1, 1, 12, 19, 9, 11, f).box(-2, 2, 17, 21, 9, 14, f).box(-1, 1, 17, 19, 14, 15, d)
    for x in (-3, 2):
        c.box(x, x + 1, 19, 20, 11, 12, INK)
    c.box(-2, -1, 21, 22, 9, 10, d).box(1, 2, 21, 22, 9, 10, d).box(-1, 1, 6, 11, -8, -7, d)
    return c.geo()


def cactus(h=4.0, seed=1):
    rnd = random.Random(seed)
    c = Cells(0.5)
    H = int(h * 2)
    g1, g2 = rgb("2f9a4a"), rgb("56bf5c")
    for y in range(-1, H):
        c.box(-1, 1, y, y + 1, -1, 1, g1 if y % 2 else g2)
    for sx, y in ((-1, H // 3), (1, H // 2)):
        a, b = sorted((sx, sx * 3))
        c.box(a + (sx < 0) * -0, b, y, y + 1, -1, 0, g1)
        a, b = sorted((sx * 2, sx * 3))
        c.box(a, b, y, y + 3 + rnd.randrange(2), -1, 0, g2)
    c.box(-1, 0, H, H + 1, -1, 0, rgb("ff5aa0"))
    return c.geo()


def jar(seed=1):
    c = Cells(0.25)
    col = (rgb("c8683a"), TURQ, rgb("e8b04a"))[seed % 3]
    c.box(-2, 2, 0, 1, -2, 2, col).box(-3, 3, 1, 4, -3, 3, col).box(-3, 3, 2, 3, -3, 3, LINEN).box(-2, 2, 4, 5, -2, 2, col).box(-1, 1, 5, 6, -1, 1, INK).box(-2, 2, 5, 6, -2, 2, mul(col, 0.8))
    return c.geo()


def sarcophagus(seed=1):
    """A golden cat standing against the wall."""
    c = Cells(0.25)
    for y in range(0, 20):
        w = 4 if y < 3 else 5 if y < 14 else 4
        c.box(-w, w, y, y + 1, -3, 2, (GOLD, BLUE)[(y // 2) % 2] if y < 12 else GOLD)
    c.box(-2, 2, 8, 11, 2, 4, GOLD).box(-3, 3, 13, 18, 2, 4, rgb("ffe08a"))
    c.box(-4, -2, 20, 22, -2, 1, GOLD).box(2, 4, 20, 22, -2, 1, GOLD)
    for x in (-3, 1):
        c.box(x, x + 2, 15, 16, 4, 5, rgb("6bfff0"), GLOW)
    c.box(-1, 1, 14, 15, 4, 5, INK)
    return c.geo()


def big_head():
    """The head of a giant statue, sunk into the sand."""
    c = Cells(1.0)
    s = STONE
    c.box(-6, 6, -4, 10, -5, 5, s[1]).box(-5, 5, 10, 11, -5, 5, s[3])
    for y in range(-4, 11):
        col = BLUE if (y // 2) % 2 else GOLD
        w = 9 if y < 6 else 8 if y < 9 else 7
        c.box(-w, -6, y, y + 1, -5, 3, col).box(6, w, y, y + 1, -5, 3, col)
    c.box(-7, 7, 9, 12, -6, 6, GOLD).box(-1, 1, 11, 15, 5, 7, GOLD).box(-1, 1, 14, 16, 6, 8, RUBY)
    c.box(-6, -3, 12, 15, -2, 2, s[3]).box(3, 6, 12, 15, -2, 2, s[3])
    for x in (-5, 2):
        c.box(x, x + 3, 5, 7, 5, 6, LINEN).box(x + 1, x + 2, 5, 7, 6, 7, rgb("20d8c8"), GLOW).box(x - 1, x + 4, 7, 8, 5, 6, INK)
    c.box(-1, 1, 2, 4, 5, 7, rgb("b86a4a")).box(-3, 3, 0, 1, 5, 6, INK)
    return c.geo()


def rail(L=4.0):
    """A low wall of sandstone with a blue band."""
    n = 2
    g = Geo()
    for i in range(n):
        a, b = -L / 2 + i * L / n, -L / 2 + (i + 1) * L / n
        g += box(-0.4, 0.4, -0.7, 0.7 + 0.12 * (i % 2), a, b, STONE[1 + i % 2], skip="bkf")
        g += box(-0.44, 0.44, 0.35, 0.55, a, b, TURQ if i % 2 else RUBY, skip="bkft")
    g.cubic = True
    return g


def far_pyramid(w=90.0, seed=1):
    s = 6.0
    c = Cells(s)
    n = int(w / s)
    for y in range(-1, n):
        k = n - max(y, 0)
        c.box(-k, k, y, y + 1, -k, k, GOLD if y > n - 3 else mix(STONE[1], rgb("f0b87a"), (y % 3) / 3))
    return c.geo(low=-99)


def dune(w=60.0, h=9.0, seed=1):
    s = 3.0
    c = Cells(s)
    o = Vector((seed * 5.3, 0, seed))
    n = int(w / s)
    for x in range(-n, n):
        for z in range(-n // 2, n // 2):
            q = math.hypot(x / n, z / (n / 2))
            if q < 1:
                e = 0.5 + 0.5 * mnoise.noise(Vector((x * 0.13, z * 0.2, 0)) + o)
                H = max(0, int(round(h * (1 - q * q) * (0.6 + 0.9 * e) / s)))
                for y in range(-1, H):
                    c.put(x, y, z, SAND[1] if y == H - 1 else SAND[0])
    return c.geo(low=-99)
