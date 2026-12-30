"""Moving obstacles of the castle: a ghost and a pumpkin that rolls (the origin is its middle)."""
from blk import Cells
from geo import *  # noqa: F403


def spook():
    c = Cells(0.2)
    w, d, ink = rgb("f2f6ff"), rgb("c8d4f8"), rgb("241e36")
    c.box(-5, 5, 4, 13, -3, 3, w).box(-4, 4, 4, 13, -4, 4, w).box(-4, 4, 13, 15, -3, 3, w).box(-2, 2, 15, 16, -2, 2, w)
    for x in (-5, -2, 1, 4):
        c.box(x, x + 1 + (x < 4), 2, 4, -3, 3, d)
    for s in (-1, 1):
        a, b = sorted((s * 5, s * 8))
        c.box(a, b, 9, 11, 0, 3, w)
        a, b = sorted((s * 7, s * 8))
        c.box(a, b, 11, 13, 1, 3, w)
    for x in (-3, 1):
        c.box(x, x + 2, 9, 12, 4, 5, ink).put(x, 11, 5, rgb("7dff6a"), GLOW)
    c.box(-2, 2, 5, 8, 4, 5, ink).box(-1, 1, 5, 6, 4, 5, rgb("ff5a7a"))
    return c.geo(low=-99)


def jack():
    c = Cells(0.25)
    a, b, g = rgb("ff8a1e"), rgb("e86a14"), rgb("ffe25a")
    for x in range(-7, 7):
        for y in range(-6, 6):
            for z in range(-7, 7):
                if ((x + .5) / 7) ** 2 + ((y + .5) / 6.2) ** 2 + ((z + .5) / 7) ** 2 < 1:
                    c.put(x, y, z, b if x % 4 == 0 else a)
    c.box(-1, 1, 6, 8, -1, 1, rgb("4f9a34"))
    for s in (-1, 1):
        for x, y in [(-4, 1), (-3, 1), (-3, 2), (2, 1), (3, 1), (2, 2)] + [(q, -2) for q in range(-4, 4)] + [(-4, -1), (-2, -3), (1, -3), (3, -1)]:
            zs = [z for z in range(-7, 7) if (x, y, z) in c.c]
            if zs:
                z = max(zs) if s > 0 else min(zs)
                c.put(x, y, z + s, g, GLOW)
    for p in [p for p in c.c if all((p[0] + i, p[1] + j, p[2] + k) in c.c for i, j, k in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))]:
        c.c[p] = (a, MATTE)
    return c.geo(low=-99)


MOVERS = dict(spook=spook, jack=jack)
