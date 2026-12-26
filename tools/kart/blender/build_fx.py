"""Helper meshes: sky dome, water grid. blender -b --factory-startup --python tools/kart/blender/build_fx.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import *  # noqa: E402,F403

FX = os.path.join(ROOT, "art", "models", "fx")


def grid(rings, n=40):
    """Disc with rings that get wider: fine near the camera."""
    pos, tri = [(0, 0, 0)], []
    for r in rings:
        pos += [(math.sin(2 * math.pi * i / n) * r, 0, math.cos(2 * math.pi * i / n) * r) for i in range(n)]
    for i in range(n):
        tri.append((0, 1 + i, 1 + (i + 1) % n))
    for k in range(len(rings) - 1):
        for i in range(n):
            a, b = 1 + k * n + i, 1 + k * n + (i + 1) % n
            tri += [(a, a + n, b + n), (a, b + n, b)]
    return np.array(pos, np.float32), np.array(tri, np.int32)


p, t = grid([30, 80, 160, 300, 520, 850], 32)
write_glb(os.path.join(FX, "water.glb"), [("water", dict(pos=p, tri=t))])
sky = arrays(ellipsoid((0, 0, 0), (50, 50, 50), 24, 12), 180)
write_glb(os.path.join(FX, "sky.glb"), [("sky", dict(pos=sky["pos"], tri=sky["tri"][:, ::-1]))])
print("fx ok")
