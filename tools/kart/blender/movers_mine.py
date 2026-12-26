"""Moving obstacles of the crystal mine."""
import math

import props_mine as M
import props as PR
from geo import *  # noqa: F403


def gemcart():
    # the rails lie across the road: the cart is long along X ("slide" keeps the direction of the road)
    return M.cart().rot(ry=90).scale(0.95)


def fireball():
    """A ball of rock with glowing cracks, the origin in the middle."""
    g = ellipsoid((0, 0, 0), (1.2, 1.2, 1.2), 14, 10, rgb("3a2430"))
    g = PR.lumpy(g, 0.14, 1.7, 3)
    cols = (rgb("ff6a10"), rgb("ffb321"), rgb("ffe35a"))
    out = []
    for n, (idx, c, k) in enumerate(g.f):
        p = g.fc(idx)
        v = math.sin(p.x * 4.1 + 1) * math.sin(p.y * 3.7) + math.sin(p.z * 4.3 + 2) * math.sin(p.x * 2.9)
        out.append((idx, cols[n % 3], GLOW) if abs(v) < 0.38 else (idx, c, k))
    g.f = out
    return g


MOVERS = dict(gemcart=gemcart, fireball=fireball)
