"""Moving obstacles of the sweet valley."""
import math

import props_candy as C
from geo import *  # noqa: F403


def jellybear():
    g = C.gummy_bear(rgb("35d84a"), 1, False)
    return g.scale(1.55)


def jellybear2():
    g = C.gummy_bear(rgb("ff2f8a"), 2, True)
    return g.scale(1.55)


def sweetball(r=1.6):
    """A round striped sweet, the origin is its middle."""
    g = ellipsoid((0, 0, 0), (r, r, r), 24, 16)
    out = []
    for idx, _, k in g.f:
        p = g.fc(idx)
        a = math.atan2(p.y, p.z)
        x = p.x / r
        if abs(x) > 0.82:
            col = C.LEMON
        else:
            col = C.HOT if int((a / (2 * math.pi) + x * 0.45) * 10) % 2 else C.WHITE_
        out.append((idx, col, k))
    g.f = out
    return g


MOVERS = {"jellybear": jellybear, "jellybear2": jellybear2, "sweetball": sweetball}
