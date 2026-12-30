"""Moving obstacles of the desert: a scarab as big as a kart and a mummy."""
from blk import Cells
from geo import *  # noqa: F403


def scarab():
    c = Cells(0.2)
    b, l, gold, ink = rgb("1c7fc0"), rgb("38c4d8"), rgb("ffc42e"), rgb("1e1c3a")
    for x in (-5, 4):
        for z in (-4, -1, 2):
            c.box(x, x + 1, 0, 3, z, z + 1, ink)
    c.box(-4, 4, 2, 4, -5, 5, ink).box(-4, 4, 4, 7, -5, 2, b).box(-3, 3, 7, 8, -4, 1, l).box(0, 1, 4, 8, -5, 2, gold)
    c.box(-4, 4, 4, 6, 2, 3, gold).box(-3, 3, 3, 7, 3, 6, b).box(-3, 3, 3, 4, 6, 7, gold)
    for x in (-3, 2):
        c.box(x, x + 1, 5, 6, 6, 7, rgb("fff27a"), GLOW)
    c.box(-3, -2, 7, 9, 5, 6, gold).box(2, 3, 7, 9, 5, 6, gold).box(-1, 1, 7, 9, 4, 6, gold)
    return c.geo(low=-99)


def mummy():
    c = Cells(0.2)
    w, d, ink = rgb("f4e8cc"), rgb("cdbb92"), rgb("1e1c3a")
    c.box(-3, -1, 0, 4, -1, 1, w).box(1, 3, 0, 4, -1, 1, w)
    for y in range(4, 10):
        c.box(-3, 3, y, y + 1, -2, 2, d if y % 3 == 0 else w)
    c.box(-5, -3, 7, 9, -1, 6, w).box(3, 5, 7, 9, -1, 6, w).box(-5, -3, 7, 9, 3, 4, d).box(3, 5, 7, 9, 2, 3, d)
    for y in range(10, 16):
        c.box(-4, 4, y, y + 1, -3, 3, d if y % 3 == 1 else w)
    c.box(-4, -2, 16, 18, -1, 1, w).box(2, 4, 16, 18, -1, 1, w).box(-3, 3, 12, 14, 3, 4, ink)
    c.box(-2, -1, 12, 14, 3, 4, rgb("7dff5a"), GLOW).box(1, 2, 12, 14, 3, 4, rgb("7dff5a"), GLOW)
    c.box(3, 4, 4, 8, -3, -2, w).box(4, 5, 3, 5, -3, -2, d)
    return c.geo(low=-99)


MOVERS = dict(scarab=scarab, mummy=mummy)
