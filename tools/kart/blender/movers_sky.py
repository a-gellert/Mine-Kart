"""Moving obstacles of the sky: an angry little storm cloud and a striped ball (the origin is its middle)."""
import math

from blk import Cells
from geo import *  # noqa: F403


def thundy():
    c = Cells(0.2)
    a, b, ink, bolt = rgb("8c86c8"), rgb("a8a4e0"), rgb("26224a"), rgb("ffe23a")
    c.box(-6, 6, 4, 9, -3, 4, a).box(-5, 5, 3, 11, -4, 4, a).box(-3, 4, 11, 13, -3, 3, b).box(-7, -6, 5, 8, -2, 3, b).box(6, 7, 5, 8, -2, 3, b).box(-5, 5, 9, 11, -4, 4, b)
    for x in (-4, 2):
        c.box(x, x + 2, 5, 8, 4, 5, rgb("ffffff")).box(x + (x < 0), x + 1 + (x < 0), 5, 7, 5, 6, ink)
        c.box(x, x + 2, 8, 9, 4, 5, ink)
    c.box(-1, 1, 4, 5, 4, 5, ink)
    for x in (-3, 2):
        c.box(x, x + 1, 1, 3, 0, 1, bolt, GLOW).box(x + 1, x + 2, 0, 2, 0, 1, bolt, GLOW)
    return c.geo(low=-99)


def skyball():
    c = Cells(0.28)
    cols = [rgb(q) for q in ("ff5a6a", "ffffff", "ffd83c", "ffffff", "3fb8ff", "ffffff")]
    for x in range(-6, 6):
        for y in range(-6, 6):
            for z in range(-6, 6):
                if (x + .5) ** 2 + (y + .5) ** 2 + (z + .5) ** 2 < 36:
                    a = math.atan2(y + .5, z + .5) + math.pi
                    c.put(x, y, z, rgb("ff8ac8") if abs(x + .5) > 5 else cols[int(a / math.pi * 3) % 6])
    return c.geo(low=-99)


MOVERS = dict(thundy=thundy, skyball=skyball)
