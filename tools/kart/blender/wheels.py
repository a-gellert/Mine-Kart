"""Wheels of blocks for the three stages of the tires, and the discs of the hovering frame. The outer face looks to +X, radius 0.40, width 0.38."""
from blk import Cells
from geo import *  # noqa: F403
from karts import ao_with, tagged

R, W = 0.40, 0.38
RIMS = [  # rim, hub, code of the hub
    (rgb("c3cad8"), rgb("7d8699"), MATTE), (rgb("ffc83a"), rgb("ff7a2a"), MATTE), (rgb("3fd8e8"), rgb("ff5ad0"), GLOW),
]
ROUND = ["..xxxx..", ".xxxxxx.", "xxxxxxxx", "xxxxxxxx", "xxxxxxxx", "xxxxxxxx", ".xxxxxx.", "..xxxx.."]


def wheel(stage=0):
    s = R / 4
    c = Cells((W / 4, s, s))
    rim, hub, code = RIMS[stage]
    t0, t1 = rgb("2b2e3a"), rgb("3d4150")
    for i, row in enumerate(ROUND):
        for k, q in enumerate(row):
            if q == ".":
                continue
            y, z = 3 - i, k - 4
            edge = not (0 < i < 7 and 0 < k < 7) or (i in (1, 6) and k in (1, 6))
            for x in range(-2, 2):
                c.put(x, y, z, (t1 if (i + k) % 2 else t0) if edge else t0)
            if 1 < i < 6 and 1 < k < 6:  # the rim with four spokes
                spoke = i in (3, 4) or k in (3, 4)
                c.put(1, y, z, rim if spoke else rgb("1d1f29"))
    for y in (-1, 0):
        for z in (-1, 0):
            c.put(1, y, z, hub, code)
    return c


def disc(stage=0):
    s = R / 4
    c = Cells((s, 0.07, s))
    glow = (rgb("5fe8ff"), rgb("ffd84a"), rgb("ff6ae0"))[stage]
    for i, row in enumerate(ROUND):
        for k, q in enumerate(row):
            if q == ".":
                continue
            edge = i in (0, 7) or k in (0, 7) or (i in (1, 6) and k in (1, 6))
            c.put(i - 4, 0, k - 4, rgb("8d95a8") if edge else rgb("5d6476"))
            if not edge:
                c.put(i - 4, -1, k - 4, glow, GLOW)
            if i in (3, 4) or k in (3, 4):
                c.put(i - 4, 0, k - 4, rgb("aab2c4"))
    return c


def kits():
    out = {}
    for st in range(3):
        for name, c in (("wheel", wheel(st)), ("disc", disc(st))):
            g = c.geo(low=-99)
            out["%s%d" % (name, st)] = tagged(arrays(g, 40, ao_with(g, bvh_of([g]), 0.12, 0.35, None)))
    return out
