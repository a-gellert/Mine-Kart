"""Moving obstacles of the jungle temple."""
import math

from mathutils import Vector, noise as mnoise

from geo import *  # noqa: F403


def boulder(r=1.7):
    """Carved round stone, the origin is its middle."""
    g = ellipsoid((0, 0, 0), (r, r, r), 22, 15)
    out = []
    for idx, _, k in g.f:
        c = g.fc(idx)
        u = c.normalized()
        q = mnoise.noise(u * 2.3 + Vector((4, 1, 7)))
        col = rgb("b9905a") if q > 0.05 else rgb("a07c4c")
        if q > 0.32:
            col = rgb("6f9a38")
        if abs(u.x) < 0.14 or 0.52 < abs(u.x) < 0.68:
            col = rgb("6a4c30")
        if abs(u.x) > 0.86:
            col = rgb("ffb428") if int((math.atan2(u.y, u.z) / (2 * math.pi) % 1) * 8) % 2 else rgb("7a5834")
        out.append((idx, col, k))
    g.f = out
    g.v = [v * (1 + 0.05 * mnoise.noise(v * 1.7)) for v in g.v]
    return g


MOVERS = {"boulder": boulder}
