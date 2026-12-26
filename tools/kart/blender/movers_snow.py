"""Moving obstacles of the snowy mountain."""
import math

from mathutils import Vector, noise as mnoise

from geo import *  # noqa: F403


def snowball(r=1.7):
    """The origin is its middle."""
    g = ellipsoid((0, 0, 0), (r, r, r), 20, 14)
    g.v = [v * (1 + 0.07 * mnoise.noise(v * 1.5)) for v in g.v]
    g.f = [(idx, rgb("f2f6ff"), k) for idx, _, k in g.f]
    # packed lumps show that it rolls
    for i in range(11):
        y = 1 - 2 * (i + 0.5) / 11
        a, q = i * 2.4, (1 - y * y) ** 0.5
        p = (math.sin(a) * q * r * 0.93, y * r * 0.93, math.cos(a) * q * r * 0.93)
        k = 0.22 + 0.12 * (i % 3) / 2
        g += ellipsoid(p, (r * k,) * 3, 8, 6, rgb("c9d8ff") if i % 3 == 0 else rgb("ffffff"))
    return g


def pengsled():
    """A penguin on a red sledge, looks along +Z."""
    red, gold, black = rgb("e8364a"), rgb("ffc928"), rgb("23284a")
    g = Geo()
    for x in (-0.65, 0.65):
        g += tube([(x, 0.08, -1.2), (x, 0.08, 0.9), (x, 0.28, 1.3), (x, 0.55, 1.28)], 0.08, 6, gold)
        for z in (-0.7, 0.5):
            g += tube([(x, 0.08, z), (x, 0.42, z)], 0.06, 5, gold)
    g += rbox((0, 0.48, -0.1), (1.55, 0.16, 2.0), 0.06, red)
    g += ellipsoid((0, 1.25, -0.2), (0.62, 0.78, 0.55), 12, 9, black)
    g += ellipsoid((0, 1.15, 0.14), (0.45, 0.6, 0.3), 10, 8, rgb("f6f8ff"))
    g += ellipsoid((0, 2.14, -0.1), (0.48, 0.45, 0.46), 12, 9, black)
    g += cone((0, 2.08, 0.28), (0, 2.02, 0.72), 0.16, 6, rgb("ff8a1f"), MATTE)
    for x in (-1, 1):
        g += ellipsoid((x * 0.18, 2.25, 0.3), (0.12, 0.14, 0.08), 8, 6, rgb("ffffff"))
        g += ellipsoid((x * 0.18, 2.24, 0.38), (0.055, 0.07, 0.04), 6, 4, black)
        g += tube([(x * 0.56, 1.5, -0.15), (x * 0.98, 1.9, 0.0)], [0.16, 0.09], 6, black)
        g += ellipsoid((x * 0.3, 0.62, 0.4), (0.22, 0.1, 0.32), 8, 5, rgb("ff8a1f"))
    g += torus((0, 1.82, -0.15), 0.4, 0.13, 12, 5, rgb("35d0a0"))
    g += tube([(0.2, 1.82, -0.5), (0.45, 1.75, -1.15)], 0.11, 5, rgb("35d0a0"))
    return g


MOVERS = {"snowball": snowball, "pengsled": pengsled}
