"""Colours and helpers shared by the generators of drivers, wheels, items and movers.

Every vertex carries what moves it: uv0 = (part, pivot x), uv1 = (pivot y, pivot z), see art/materials/kart.vp.
Parts: 0 still, 1 head, 2 left arm, 4 springy, 5 tail, 6 right arm. The karts themselves are built by the game: src/view/block_mesh.lua.
"""
import numpy as np
from geo import *  # noqa: F403
import geo as G
INK = rgb("20242f")
STEEL = rgb("d5dbe6")
GOLD = rgb("ffc53a")


def tagged(a, part=0, piv=(0, 0, 0)):
    n = len(a["pos"])
    a["uv"] = np.tile(np.array([part, piv[0]], np.float32), (n, 1))
    a["uv1"] = np.tile(np.array([piv[1], piv[2]], np.float32), (n, 1))
    return a


def join(parts):
    res = {q: np.concatenate([p[q] for p in parts]) for q in ("pos", "nrm", "col", "uv", "uv1")}
    base, tri = 0, []
    for p in parts:
        tri.append(p["tri"] + base)
        base += len(p["pos"])
    res["tri"] = np.concatenate(tri)
    return res


def ao_with(g, bvh, dist, strength, ground=0.0):
    out = []
    for p, n in zip(g.v, vertex_normals(g)):
        q = V(0, 0, 1).rotation_difference(n)
        o = p + n * 0.008
        hit = 0.0
        for d in G._DIRS[::2]:
            w = q @ d
            loc, _, _, dd = bvh.ray_cast(o, w, dist)
            if loc is not None:
                hit += 1.0 - (dd / dist) ** 2 * 0.6
            elif w.y < -0.05 and ground is not None:
                t = (o.y - ground) / -w.y
                if 0 <= t < dist:
                    hit += 1.0 - (t / dist) ** 2 * 0.6
        out.append(1.0 - strength * hit / len(G._DIRS[::2]))
    return out
