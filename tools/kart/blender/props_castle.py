"""Scenery of the haunted castle. Cubes put by hand (blk.Cells): metres, y = 0 on the ground, the front looks along +Z."""
import math
import random

from blk import Cells, mix, mul
from geo import *  # noqa: F403
from props_farm import pumpkin  # noqa: F401  (the face glows)

STONE = (rgb("7d7aa2"), rgb("6d6a92"), rgb("8e8bb4"), rgb("5e5b82"))
ROOF = (rgb("5a3a8c"), rgb("6c48a4"), rgb("482e74"))
WOOD = (rgb("5c4350"), rgb("6e5260"), rgb("463240"))
AMBER, GREEN, PINK, CYAN = rgb("ffb63c"), rgb("7dff6a"), rgb("ff6ad0"), rgb("6ae8ff")
RED, GOLD, INK = rgb("c8324e"), rgb("ffc84a"), rgb("241e36")
GHOST, GHOST_D = rgb("eef4ff"), rgb("c4d2f4")
DEAD = (rgb("4c3c50"), rgb("5c4a5e"))


def roof(c, x0, x1, y, z0, z1, h, step=1):
    """A pointed roof on a square tower."""
    for k in range(h):
        d = k * max(x1 - x0, 1) // (2 * h)
        c.box(x0 + d - 1 * (k == 0), x1 - d + 1 * (k == 0), y + k, y + k + 1, z0 + d - 1 * (k == 0), z1 - d + 1 * (k == 0), ROOF[(k // step) % 2])
    m, n = (x0 + x1) // 2, (z0 + z1) // 2
    c.box(m, m + 1, y + h, y + h + 2, n, n + 1, GOLD)


def crenels(c, x0, x1, y, z0, z1, col):
    for x in range(x0, x1):
        if (x - x0) % 3 < 2:
            c.put(x, y, z0, col).put(x, y, z1 - 1, col)
    for z in range(z0, z1):
        if (z - z0) % 3 < 2:
            c.put(x0, y, z, col).put(x1 - 1, y, z, col)


def tower(h=20.0, w=4, seed=1, light=AMBER, flag=True):
    s = 1.0
    c = Cells(s)
    H = int(h)
    rnd = random.Random(seed)
    for y in range(-3, H):
        c.box(-w, w, y, y + 1, -w, w, STONE[1] if y % 4 == 0 else STONE[0])
    for _ in range(int(h * 1.6)):
        y, a, q = rnd.randrange(0, H), rnd.randrange(-w, w), rnd.randrange(4)
        c.put(*((a, y, w - 1) if q == 0 else (a, y, -w) if q == 1 else (w - 1, y, a) if q == 2 else (-w, y, a)), STONE[2] if rnd.random() < 0.6 else STONE[3])
    for y in range(4, H - 2, 6):
        for a, b, d in ((-1, w - 1, 0), (-1, -w, 0), (w - 1, -1, 1), (-w, -1, 1)):
            for q in (0, 1):
                for v in (0, 1, 2):
                    p = (a + q, y + v, b) if d == 0 else (a, y + v, b + q)
                    if (y // 6 + d) % 2 == 0 or rnd.random() < 0.5:
                        c.put(*p, light, GLOW)
    c.box(-w - 1, w + 1, H, H + 2, -w - 1, w + 1, STONE[2])
    crenels(c, -w - 1, w + 1, H + 2, -w - 1, w + 1, STONE[2])
    roof(c, -w, w, H + 2, -w, w, int(w * 2.6), 2)
    return c.geo(low=99)


def keep():
    """The castle itself: stands in the middle and is seen from everywhere."""
    c = Cells(1.5)
    def block(x0, x1, y1, z0, z1, seed):
        rnd = random.Random(seed)
        for y in range(-3, y1):
            c.box(x0, x1, y, y + 1, z0, z1, STONE[1] if y % 4 == 0 else STONE[0])
        for _ in range((x1 - x0) * y1 // 6):
            c.put(rnd.randrange(x0, x1), rnd.randrange(0, y1), rnd.choice((z0, z1 - 1)), STONE[rnd.choice((2, 3))])
        for y in range(4, y1 - 2, 5):
            for x in range(x0 + 1, x1 - 1, 3):
                if rnd.random() < 0.55:
                    col = AMBER if rnd.random() < 0.8 else GREEN
                    for z in (z0, z1 - 1):
                        c.box(x, x + 1, y, y + 2, z, z + 1, col, GLOW)
            for z in range(z0 + 1, z1 - 1, 3):
                if rnd.random() < 0.55:
                    for x in (x0, x1 - 1):
                        c.box(x, x + 1, y, y + 2, z, z + 1, AMBER, GLOW)
        c.box(x0 - 1, x1 + 1, y1, y1 + 1, z0 - 1, z1 + 1, STONE[2])
        crenels(c, x0 - 1, x1 + 1, y1 + 1, z0 - 1, z1 + 1, STONE[2])
    block(-11, 11, 13, -8, 8, 1)
    block(-6, 6, 22, -6, 5, 2)
    for x0, z0, h, w, q in ((-14, -10, 19, 6, 3), (8, -10, 23, 6, 4), (-14, 5, 16, 6, 5), (8, 5, 18, 6, 6), (-3, -3, 31, 6, 7)):
        block(x0, x0 + w, h, z0, z0 + w, q)
        roof(c, x0 - 1, x0 + w + 1, h + 1, z0 - 1, z0 + w + 1, 9)
    c.box(-3, 3, 0, 7, 8, 9, STONE[2]).box(-2, 2, 0, 6, 8, 9, AMBER, GLOW)
    return c.geo(low=99)


def great_hall(length=64.0, half=11.0, ph=11.0):
    """The road goes through along Z: columns, stained glass, banners, a ceiling of beams."""
    c = Cells(1.0)
    p, D, Q = int(math.ceil(half)), int(length / 2), int(ph)
    W = p + 2
    glass = (PINK, CYAN, AMBER, GREEN)
    for z in range(-D, D):
        q = (z + D) % 8
        for sx in (-1, 1):
            a, b = sorted((sx * p, sx * W))
            c.box(a, b, -3, Q + 1, z, z + 1, STONE[1] if q in (0, 7) else STONE[0])
            i = p if sx > 0 else -p - 1
            o = W - 1 if sx > 0 else -W
            if 2 <= q <= 5 and D - 3 > z > -D + 3:
                top = Q - 1 if q in (3, 4) else Q - 2
                col = glass[((z + D) // 8 + (sx > 0)) % 4]
                for y in range(3, top):
                    cc = col if (y + q) % 3 else mix(col, rgb("ffffff"), 0.45)
                    c.put(i, y, z, cc, GLOW).put(o, y, z, cc, GLOW)
            if q in (0, 7):
                k = p - 1 if sx > 0 else -p
                c.box(k, k + 1, 0, Q, z, z + 1, STONE[2])
            c.put(i, 0, z, STONE[3]).put(i, Q, z, STONE[2])
        c.box(-W, W, Q + 1, Q + 2, z, z + 1, WOOD[0] if q not in (0, 7) else WOOD[2])
        if q == 0:
            c.box(-p, p, Q, Q + 1, z, z + 2, WOOD[1])
        if q == 4:
            c.box(-1, 1, Q - 1, Q + 1, z, z + 1, INK).box(-4, 4, Q - 2, Q - 1, z, z + 1, GOLD)
            for x in (-4, -2, 1, 3):
                c.put(x, Q - 1, z, AMBER, GLOW)
    H = p + 1
    for k in range(H):
        w = W + 1 - k
        y = Q + 2 + k
        for sx in (-1, 1):
            a, b = sorted((sx * max(w - 2, 0), sx * w))
            c.box(a, b, y, y + 1, -D - 1, D + 1, ROOF[(k // 2) % 2])
        if w > 2:
            for z in (-D, D - 1):
                c.box(-w + 2, w - 2, y, y + 1, z, z + 1, STONE[k % 2])
    for z in (-D - 1, D):                    # the two fronts
        for x in range(-p - 4, p + 4):
            for y in range(-3, Q + 5):
                if abs(x + 0.5) < p and y < Q - max(0, abs(x + 0.5) - p * 0.55) * 0.55:
                    continue
                c.put(x, y, z, STONE[2] if (abs(x + 0.5) < p + 1 and y < Q + 1) else STONE[(x // 2 + y) % 2])
        crenels(c, -p - 4, p + 4, Q + 5, z, z + 1, STONE[2])
        for dx in (-1, 0):
            for dy in range(-2, 2):
                c.put(dx, Q + 7 + dy, z, PINK, GLOW)
        for x in (-6, 5):
            c.box(x, x + 1, Q + 2, Q + 4, z, z + 1, AMBER, GLOW)
    return c.geo(low=-9)


def gate_house(half=11.0):
    """Two towers and an arch with a raised grating over the road."""
    c = Cells(1.0)
    p, Q = int(math.ceil(half)), 9
    for sx in (-1, 1):
        a, b = sorted((sx * p, sx * (p + 6)))
        for y in range(-3, 18):
            c.box(a, b, y, y + 1, -3, 3, STONE[1] if y % 4 == 0 else STONE[0])
        c.box(a - 1, b + 1, 18, 20, -4, 4, STONE[2])
        crenels(c, a - 1, b + 1, 20, -4, 4, STONE[2])
        roof(c, a, b, 20, -3, 3, 9, 2)
        for y in (5, 12):
            for z in (-3, 2):
                c.box((a + b) // 2 - 1, (a + b) // 2 + 1, y, y + 3, z, z + 1, AMBER, GLOW)
    c.box(-p, p, Q + 1, Q + 6, -2, 2, STONE[0]).box(-p, p, Q + 1, Q + 2, -2, 2, STONE[2])
    crenels(c, -p, p, Q + 6, -2, 2, STONE[2])
    for x in range(-p + 1, p, 2):
        c.box(x, x + 1, Q - 1 - (x // 2) % 2, Q + 1, 0, 1, INK)
    for x in (-3, 2):
        c.put(x, Q + 3, 1, GREEN, GLOW).put(x, Q + 3, -2, GREEN, GLOW)
    c.box(-1, 1, Q + 2, Q + 5, 1, 3, STONE[2]).box(-1, 1, Q + 2, Q + 5, -3, -1, STONE[2])
    return c.geo(low=-9)


def wall(L=12.0, h=8.0, seed=1):
    c = Cells(1.0)
    n = int(L / 2)
    for y in range(-4, int(h)):
        for z in range(-n, n):
            c.box(-1, 1, y, y + 1, z, z + 1, STONE[(z // 2 + y + seed) % 2] if (z * 5 + y * 3 + seed) % 11 else STONE[2])
    for z in range(-n, n):
        if z % 3 < 2:
            c.box(-1, 1, int(h), int(h) + 1, z, z + 1, STONE[2])
    c.box(-1, 1, 3, 5, -1, 1, AMBER, GLOW)
    return c.geo(low=99)


def house(seed=1):
    """A crooked house: the upper floor hangs over, the roof leans."""
    c = Cells(0.5)
    lean = 1 if seed % 2 else -1
    wall_c = (rgb("6a5a80"), rgb("5a6a86"), rgb("7a5a74"))[seed % 3]
    c.box(-6, 6, -2, 8, -5, 5, wall_c).box(-6, 6, 7, 8, -5, 5, WOOD[2])
    c.box(-7 + lean, 7 + lean, 8, 17, -6, 6, mul(wall_c, 1.1)).box(-7 + lean, 7 + lean, 12, 13, -6, 6, WOOD[2])
    for x in (-7, 0, 6):
        c.box(x + lean, x + lean + 1, 8, 17, 5, 6, WOOD[2])
    for k in range(12):
        w = 8 - k * 8 // 12
        o = lean * (1 + k // 3)
        c.box(-w + o, w + o, 17 + k, 18 + k, -7 + k // 3, 7 - k // 3, ROOF[(k // 2) % 2])
    c.box(4 + lean, 6 + lean, 18, 27, -3, -1, STONE[1])
    c.box(-1, 2, 0, 5, 5, 6, WOOD[0]).box(-5, -3, 2, 5, 5, 6, AMBER, GLOW).box(3, 5, 2, 5, 5, 6, AMBER, GLOW)
    for x in (-5, 3):
        c.box(x + lean, x + lean + 3, 9, 12, 6, 7, AMBER if (x > 0) == (seed % 2 > 0) else GREEN, GLOW)
    c.box(lean - 1, lean + 1, 19, 21, 6, 7, AMBER, GLOW)
    return c.geo(low=99)


def dead_tree(seed=1, h=8.0):
    """Bare, with branches like hands."""
    rnd = random.Random(seed)
    c = Cells(0.4)
    H = int(h / 0.4)

    def limb(x, y, z, dx, dz, n, w, up):
        for k in range(n):
            q = max(1, w - k * w // n)
            c.box(int(round(x)), int(round(x)) + q, int(round(y)), int(round(y)) + max(1, q), int(round(z)), int(round(z)) + q, DEAD[(k // 3) % 2])
            x, y, z = x + dx, y + up, z + dz
            if k == n * 2 // 3 and n > 6:
                limb(x, y, z, dz * 0.8 + 0.2, -dx * 0.8, n // 2, max(1, q - 1), up * 1.3)
            if rnd.random() < 0.3:
                dx, dz = dx + rnd.uniform(-0.3, 0.3), dz + rnd.uniform(-0.3, 0.3)
    limb(-1, -2, -1, 0.10 * rnd.choice((-1, 1)), 0.06, H * 2 // 3, 3, 1)
    for k in range(5):
        a = k * 1.26 + rnd.random()
        limb(0, H * (0.32 + 0.07 * k), 0, math.cos(a) * 0.9, math.sin(a) * 0.9, 9 - k // 2, 2, 0.75)
    c.box(-3, 3, -2, 0, -1, 1, DEAD[0]).box(-1, 1, -2, 0, -3, 3, DEAD[0])
    if seed % 2:
        for x in (-1, 1):
            c.box(x, x + 1, H // 4, H // 4 + 1, 2, 3, AMBER, GLOW)
    return c.geo()


def grave(seed=1):
    c = Cells(0.25)
    q = STONE[seed % 3]
    c.box(-3, 3, -1, 1, -2, 2, STONE[3])
    if seed % 3 == 0:
        c.box(-1, 1, 1, 9, 0, 1, q).box(-3, 3, 5, 7, 0, 1, q)
    elif seed % 3 == 1:
        c.box(-3, 3, 1, 6, 0, 1, q).box(-2, 2, 6, 7, 0, 1, q).box(-1, 1, 3, 5, 1, 2, STONE[3])
    else:
        c.box(-2, 2, 1, 7, 0, 1, q).box(-1, 1, 7, 8, 0, 1, q).box(-1, 1, 4, 5, 1, 2, GREEN, GLOW)
    return c.geo()


def crypt():
    c = Cells(0.5)
    c.box(-6, 6, -2, 1, -6, 6, STONE[3]).box(-5, 5, 1, 9, -5, 4, STONE[0])
    for x in (-5, -2, 1, 4):
        c.box(x, x + 1, 1, 9, 4, 5, STONE[2])
    for k in range(5):
        c.box(-6 + k, 6 - k, 9 + k, 10 + k, -6, 6, STONE[1 + k % 2])
    c.box(-1, 1, 1, 7, 3, 4, GREEN, GLOW).box(-1, 1, 14, 17, 0, 1, GOLD).box(-2, 2, 15, 16, 0, 1, GOLD)
    return c.geo()


def ghost(seed=1):
    """A small ghost that watches the race."""
    c = Cells(0.2)
    col = (GHOST, rgb("d8c8ff"), rgb("c8ffe0"))[seed % 3]
    c.box(-3, 3, 2, 8, -2, 2, col).box(-2, 2, 8, 9, -2, 2, col).box(-2, 2, 2, 8, -3, 3, col)
    for x in (-3, 0, 2):
        c.box(x, x + 1, 0, 2, -2, 2, col)
    c.box(-2, -1, 5, 7, 3, 4, INK).box(1, 2, 5, 7, 3, 4, INK).box(0, 1, 4, 5, 3, 4, RED)
    y = 6 + seed % 2 * 2
    c.box(-5, -3, y - 2, y, 0, 1, col).box(3, 5, y - 2, y, 0, 1, col)
    return c.geo()


def crowd(k):
    return ghost(k) if k % 3 else pumpkin(0.6, True).scale(1.0)


def lamp_post(col=AMBER):
    c = Cells(0.25)
    c.box(-1, 1, -2, 13, -1, 1, INK).box(-2, 2, -2, 1, -2, 2, STONE[3]).box(-2, 2, 13, 14, -2, 2, INK).box(-2, 2, 14, 17, -2, 2, col, GLOW).box(-2, 2, 17, 18, -2, 2, INK).box(-1, 1, 18, 19, -1, 1, INK)
    return c.geo()


def torch_wall():
    c = Cells(0.25)
    c.box(-1, 1, 0, 6, 0, 1, INK).box(-2, 2, 6, 7, -1, 2, INK).box(-1, 1, 7, 9, 0, 1, AMBER, GLOW).box(-1, 0, 9, 11, 0, 1, rgb("fff0a0"), GLOW)
    return c.geo()


def armour():
    c = Cells(0.25)
    m, d = rgb("a8b4d0"), rgb("7c88a8")
    c.box(-4, 4, -2, 1, -3, 3, STONE[3]).box(-3, -1, 1, 6, -1, 1, d).box(1, 3, 1, 6, -1, 1, d).box(-3, 3, 6, 12, -2, 2, m).box(-5, -3, 7, 12, -1, 1, d).box(3, 5, 7, 12, -1, 1, d)
    c.box(-2, 2, 12, 16, -2, 2, m).box(-1, 1, 16, 19, -1, 0, RED).box(-2, -1, 13, 14, 2, 3, GREEN, GLOW).box(1, 2, 13, 14, 2, 3, GREEN, GLOW).box(5, 6, 0, 18, 0, 1, WOOD[1]).box(5, 6, 18, 21, 0, 1, m)
    return c.geo()


def banner():
    c = Cells((0.5, 0.5, 0.25))
    c.box(-2, 2, 0, 8, 0, 1, rgb("7a2ea8")).box(-2, -1, -1, 0, 0, 1, rgb("7a2ea8")).box(1, 2, -1, 0, 0, 1, rgb("7a2ea8")).box(-3, 3, 8, 9, 0, 1, GOLD).box(-1, 1, 3, 6, 1, 2, GOLD)
    return c.geo()


def cauldron():
    c = Cells(0.25)
    c.box(-3, 3, 1, 6, -3, 3, INK).box(-4, 4, 2, 5, -3, 3, INK).box(-3, 3, 2, 5, -4, 4, INK).box(-4, 4, 6, 7, -4, 4, rgb("40385c")).box(-3, 3, 6, 8, -3, 3, GREEN, GLOW).put(-2, 8, 1, GREEN, GLOW).put(1, 9, -1, GREEN, GLOW)
    for x, z in ((-3, -3), (2, -3), (-3, 2), (2, 2)):
        c.put(x, 0, z, INK)
    c.box(-4, 4, 0, 1, -1, 1, AMBER, GLOW)
    return c.geo()


def shroom(seed=1):
    c = Cells(0.25)
    col = (CYAN, PINK, GREEN)[seed % 3]
    h = 4 + seed % 3 * 2
    c.box(-1, 1, -1, h, -1, 1, GHOST_D).box(-3, 3, h, h + 2, -3, 3, col, GLOW).box(-2, 2, h + 2, h + 3, -2, 2, mix(col, GHOST, 0.4), GLOW)
    return c.geo()


def fence(L=4.0):
    """Iron bars on a stone foot."""
    c = Cells((0.2, 0.25, 0.25))
    n = int(L * 2)
    c.box(-1, 1, -3, 1, -n, n, STONE[1]).box(-1, 1, 1, 6, -n, -n + 2, STONE[0]).box(-1, 1, 6, 7, -n, -n + 2, STONE[2])
    c.box(-1, 0, 4, 5, -n + 2, n, INK)
    for z in range(-n + 4, n, 4):
        c.box(-1, 0, 1, 6, z, z + 1, INK)
    return c.geo(low=99)


def bridge_bank(half=9.0):
    """A wall under a broken bridge, looks along +Z."""
    c = Cells(1.0)
    n = int(half + 1)
    for y in range(-20, 0):
        o = 0 if y < -2 else 1
        for x in range(-n - o, n + o):
            c.box(x, x + 1, y, y + 1, -2, o, STONE[(x // 2 + y) % 2] if (x * 7 + y * 3) % 13 else STONE[3])
    for x in (-6, 3):
        c.box(x, x + 3, -10, -4, -1, 0, GREEN, GLOW)
    return c.geo(low=-99)


def far_spire(h=70.0, seed=1):
    """A black rock with a small castle on it, far away."""
    s = 5.0
    c = Cells(s)
    n = int(h / s)
    dk = (rgb("3a3562"), rgb("453f72"))
    for y in range(-1, n):
        w = max(1, int((n - y) * 0.46) + (y * 7 + seed) % 2)
        c.box(-w, w, y, y + 1, -w + 1, w - 1, dk[y % 2]).box(-w + 1, w - 1, y, y + 1, -w, w, dk[y % 2])
    if seed % 2:
        c.box(-2, 2, n, n + 3, -2, 2, dk[1]).box(-1, 1, n + 3, n + 6, -1, 1, dk[0]).box(-1, 0, n + 1, n + 2, 1, 2, AMBER, GLOW).box(0, 1, n + 1, n + 2, -2, -1, AMBER, GLOW).box(-1, 0, n + 4, n + 5, 0, 1, AMBER, GLOW)
    return c.geo(low=-99)


def bat():
    c = Cells(0.4)
    k = rgb("2c2448")
    c.box(-1, 1, 0, 2, -1, 1, k)
    for s in (-1, 1):
        for x, y in ((1, 1), (2, 2), (3, 2), (4, 1), (2, 1), (3, 1)):
            c.put(x if s > 0 else -x - 1, y, 0, k)
    c.put(-1, 1, 1, RED, GLOW).put(0, 1, 1, RED, GLOW)
    return c.geo(low=-99)
