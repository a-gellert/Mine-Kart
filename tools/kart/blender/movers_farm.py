"""Moving obstacles of the farm: a round bale (rolls, the axis is X, the origin is the middle), a tractor and a sheep."""
from blk import Cells
from geo import *  # noqa: F403


def haybale():
    c = Cells(0.25)
    a, b, d = rgb("f2c648"), rgb("d9a430"), rgb("ffd968")
    for y in range(-7, 7):
        for z in range(-7, 7):
            q = ((y + .5) ** 2 + (z + .5) ** 2) ** 0.5
            if q < 7.1:
                ring = int(q) % 2
                c.box(-6, 6, y, y + 1, z, z + 1, a if (y + z) % 3 else d)
                c.box(-6, -5, y, y + 1, z, z + 1, b if ring else d).box(5, 6, y, y + 1, z, z + 1, b if ring else d)
                if q > 6:
                    for x in (-4, 3):
                        c.box(x, x + 1, y, y + 1, z, z + 1, rgb("e8462e"))
    return c.geo(low=-99)


def tractor():
    c = Cells(0.25)
    r, g, k, y = rgb("35a84a"), rgb("2a8a3c"), rgb("2c2a36"), rgb("ffd23a")
    for s in (-1, 1):
        x0, x1 = sorted((s * 4, s * 7))
        c.box(x0, x1, 0, 7, -7, -1, k).box(x0, x1, 1, 6, -8, 0, k).box(s * 6 if s > 0 else -7, 7 if s > 0 else -6, 2, 5, -6, -2, y)
        x0, x1 = sorted((s * 3, s * 5))
        c.box(x0, x1, 0, 4, 4, 8, k).box(4 if s > 0 else -5, 5 if s > 0 else -4, 1, 3, 5, 7, y)
    c.box(-3, 3, 3, 8, -1, 9, r).box(-3, 3, 7, 8, -1, 9, g).box(-2, 2, 4, 7, 9, 10, k)
    c.box(-4, 4, 3, 7, -8, -1, g).box(-3, 3, 7, 13, -7, -1, rgb("bfe8ff")).box(-4, 4, 13, 14, -8, 0, r)
    for x in (-4, 3):
        for z in (-8, -1):
            c.box(x, x + 1, 7, 13, z, z + 1, r)
    for x in (-3, 2):
        c.box(x, x + 1, 6, 7, 9, 10, rgb("fff2a8"), GLOW)
    c.box(1, 2, 8, 12, 5, 6, k).box(1, 2, 12, 13, 5, 6, rgb("c8c8d0"))
    return c.geo(low=-99)


def sheep():
    c = Cells(0.2)
    w, d, k = rgb("fffaf0"), rgb("e8e0d4"), rgb("3a3244")
    for x in (-3, 2):
        for z in (-4, 2):
            c.box(x, x + 1, 0, 3, z, z + 1, k)
    c.box(-4, 4, 3, 9, -5, 4, w).box(-3, 3, 9, 10, -4, 3, w).box(-4, 4, 3, 4, -5, 4, d).box(-3, 3, 4, 8, -6, -5, w)
    c.box(-2, 2, 6, 10, 4, 7, k).box(-2, 2, 9, 11, 3, 6, w).box(-4, -2, 8, 9, 5, 6, k).box(2, 4, 8, 9, 5, 6, k)
    for x in (-2, 1):
        c.box(x, x + 1, 8, 9, 7, 8, rgb("ffffff"), GLOW)
    return c.geo(low=-99)


MOVERS = dict(haybale=haybale, tractor=tractor, sheep=sheep)
