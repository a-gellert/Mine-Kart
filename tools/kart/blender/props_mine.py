"""Scenery of the crystal mine in the volcano. Also the small helpers of the night tracks: lamps, running light."""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

import props as PR
from tracklib import sm
from geo import *  # noqa: F403

WOOD = (rgb("b8763c"), rgb("eaad66"))
IRON, IRON_D = rgb("7d8aa3"), rgb("47506a")
GOLD = rgb("ffc22e")
VIOLET, CYAN, PINK = rgb("a855ff"), rgb("2ee6ff"), rgb("ff4fc3")
BONE, BONE_D = rgb("f2e3c4"), rgb("b09a78")
AMBER = rgb("ffb13a")


# ------------------------------------------------------------------ helpers of dark places
def lamp(x, y, z, color, power, size=0.4):
    """A point light of the bake only; colour is sRGB, power in watts."""
    L = bpy.data.lights.new("lamp", "POINT")
    L.energy, L.shadow_soft_size = power, size
    L.color = tuple(max(c, 0.0) ** 2.2 for c in color)
    ob = bpy.data.objects.new("lamp", L)
    ob.location = g2b((x, y, z))
    bpy.context.scene.collection.objects.link(ob)


def running(k=0.1, off=0.0):
    """extra= of put: the colour pulses, the phase runs with the height (lava falls, signs)."""
    return lambda v: (-1.0, ((v.y * k + off) % 1.0) * 0.9)


def add_geo(b, g, phase=None, sharp=40, far=False):
    """Geometry that is already in world coordinates; phase: a number 0..1 (pulsing) or fn(v)."""
    extra = None
    if phase is not None:
        fn = phase if callable(phase) else (lambda v, p=phase: p)
        extra = lambda v: (-1.0, (fn(v) % 1.0) * 0.9)
    (b.far if far else b.batch).add(arrays(g, sharp, extra=extra))


def road_strip(b, r, s0, s1, u, w, color, lift=0.05, phase=None, step=1, code=GLOW):
    """A narrow (glowing) strip along the road; u: a number or fn(i). phase: fn(distance)."""
    idx = list(r.span(s0, s1))
    if s1 - s0 >= r.length - 1:
        idx = list(range(r.n)) + [0]
    fu = u if callable(u) else (lambda i: u)
    idx = idx[::step] + ([idx[-1]] if (len(idx) - 1) % step else [])
    g = Geo()
    ph = []
    for k, i in enumerate(idx):
        for side in (-0.5, 0.5):
            q = fu(i) + side * w
            x, z = r.x[i] + r.rx[i] * q, r.z[i] + r.rz[i] * q
            y = float(r.height(np.array([i]), np.array([q]))[0])
            g.v.append(V(x, y + lift, z))
        ph.append(k * step * r.step)
    for k in range(len(idx) - 1):
        if not (r.gap[idx[k]] or r.gap[idx[k + 1]]):
            c = color(k) if callable(color) else color
            g.f.append(((k * 2, k * 2 + 2, k * 2 + 3, k * 2 + 1), c, code))
    if phase is None:
        add_geo(b, g)
    else:
        key = {(round(v.x, 2), round(v.z, 2)): phase(ph[n // 2]) for n, v in enumerate(g.v)}
        add_geo(b, g, lambda v: key.get((round(v.x, 2), round(v.z, 2)), 0.0))


def shade(c, k):
    return tuple(min(1.0, x * k) for x in c)


# ------------------------------------------------------------------ crystals and rocks
def prism(base, axis, h, r, color, seed=0, n=6):
    """One glowing crystal: facets of different brightness, a white tip."""
    a = Vector(axis).normalized()
    ref = V(0, 0, 1) if abs(a.y) > 0.9 else V(0, 1, 0)
    x = (ref - a * ref.dot(a)).normalized()
    y = a.cross(x)
    base = Vector(base)
    g = Geo()
    for k, (t, q) in enumerate(((0.0, 0.75), (0.72, 1.0))):
        for j in range(n):
            an = 2 * math.pi * j / n + seed
            g.v.append(base + a * (h * t) + (x * math.cos(an) + y * math.sin(an)) * r * q)
    g.v.append(base + a * h)
    tones = (1.18, 0.82, 0.55, 0.98, 0.68, 0.9)
    for j in range(n):
        j2 = (j + 1) % n
        c = shade(color, tones[(j + seed) % 6])
        low = shade(c, 0.55)
        g.f.append(((j, j2, n + j2, n + j), [low, low, c, c], GLOW))
        tip = tuple(min(1.0, v * 0.45 + 0.6) for v in c)
        g.f.append(((n + j, n + j2, 2 * n), [c, c, tip], GLOW))
    return g


def cluster(color=VIOLET, seed=1, n=5, h=4.0):
    rnd = random.Random(seed)
    g = prism((0, -0.4, 0), (rnd.uniform(-0.15, 0.15), 1, rnd.uniform(-0.15, 0.15)), h, h * 0.17, color, seed)
    for i in range(n - 1):
        a = i * 2 * math.pi / (n - 1) + rnd.random()
        lean = rnd.uniform(0.35, 0.8)
        hh = h * rnd.uniform(0.35, 0.7)
        g += prism((math.sin(a) * h * 0.14, -0.3, math.cos(a) * h * 0.14), (math.sin(a) * lean, 1, math.cos(a) * lean), hh, hh * 0.18, color, seed + i + 1)
    g += PR.rock(h * 0.24, seed, (rgb("2e2338"), rgb("5a4468")), 0.55, 1) if h > 2.5 else g.__class__()
    return g


def stalagmite(h=5.0, seed=1, c=(rgb("4a3550"), rgb("9a6a78"))):
    rnd = random.Random(seed)
    prof = [(h * 0.24, -0.5), (h * 0.17, h * 0.2), (h * 0.14, h * 0.28), (h * 0.085, h * 0.55), (h * 0.07, h * 0.63), (0.04, h)]
    g = lathe(prof, 7, c[0], phase=rnd.random())
    g = PR.lumpy(g, 0.05, 0.9, seed)
    return PR.grad(g, 0, c[0], h, c[1])


def rockwall(w=14.0, h=12.0, seed=1, c=(rgb("3a2a3e"), rgb("8a5a68"))):
    """A tall jagged rock."""
    rnd = random.Random(seed)
    g = PR.rock(w * 0.42, seed, c, 1.25, 2, 0.4)
    for i in range(3):
        g += PR.rock(w * rnd.uniform(0.18, 0.3), seed * 7 + i, c, 1.7, 1, 0.4).move(rnd.uniform(-0.4, 0.4) * w, rnd.uniform(-0.05, 0.35) * h, rnd.uniform(-0.2, 0.2) * w)
    return PR.grad(g, 0, c[0], h, c[1])


def lava_fall(w=6.0, h=20.0, seed=1):
    """A stream of lava pouring from a notch in a crag, its front is +Z; put it with extra=running()."""
    rnd = random.Random(seed)
    cols = [rgb("ff3c08"), rgb("ff7a10"), rgb("ffb81f"), rgb("ffe760")]
    n, m = 6, 18
    g = Geo()
    for j in range(m + 1):
        t = j / m
        wide = w * 0.5 * (0.62 + 0.55 * (1 - t) ** 2 + 0.16 * math.sin(t * 11 + seed))
        bend = w * 0.14 * math.sin(t * 5.0 + seed * 2)
        for i in range(n + 1):
            q = i / n * 2 - 1
            z = 3.0 * (1 - t) ** 1.7 + 0.9 * (1 - q * q) + 0.2 * math.sin(i * 2.3 + j * 1.3)
            g.v.append(V(bend + q * wide, h * t, z))
    for j in range(m):
        for i in range(n):
            a = j * (n + 1) + i
            edge = abs((i + 0.5) / n * 2 - 1)
            k = 0 if edge > 0.7 else 1 if edge > 0.4 else (3 if (i * 5 + j * 3 + seed) % 7 < 2 else 2)
            g.f.append(((a, a + 1, a + n + 2, a + n + 1), cols[k], GLOW))
    for i in range(7):  # boiling foot
        x = (i / 6 - 0.5) * w * 1.2
        rr = w * rnd.uniform(0.09, 0.17)
        g += ellipsoid((x, 0.2, 3.6 + rnd.uniform(-0.5, 0.9) - abs(x) * 0.2), (rr, rr * 0.8, rr), 8, 5, cols[2 + i % 2], GLOW)
    rk = (rgb("3b2440"), rgb("8a566a"))
    # the crag: a jagged wall behind and two shoulders higher than the lip
    g += PR.grad(PR.rock(w * 0.62, seed + 1, rk, h * 0.98 / (w * 0.62 * 1.4), 2, 0.42).move(0, -1.0, -w * 0.62), 0, rk[0], h, rk[1])
    for x, tall, wide in ((-1, h * 1.12 / (w * 0.44 * 1.4), 0.44), (1, h * 0.84 / (w * 0.5 * 1.4), 0.5)):
        g += PR.grad(PR.rock(w * wide, seed + x + 3, rk, tall, 2, 0.45).move(x * w * 0.66, -1.0, -w * 0.3), 0, rk[0], h, rk[1])
        g += PR.grad(PR.rock(w * 0.36, seed + x + 7, rk, 1.5, 1, 0.45).move(x * w * 0.95, -0.5, -w * 0.1), 0, rk[0], h * 0.6, rk[1])
        g += PR.rock(w * 0.3, seed + x + 5, rk, 1.0, 1, 0.45).move(x * w * 0.8, -0.3, 1.2)
    g += ellipsoid((w * 0.14 * math.sin(5.0 + seed * 2), h, -0.2), (w * 0.34, 0.7, w * 0.3), 10, 6, cols[2], GLOW)
    return g


def smoke(seed=1, w=40.0):
    g = PR.cloud(seed, w, (rgb("4a2a55"), rgb("a05a78")))
    g.f = [(idx, c, GLOW) for idx, c, _ in g.f]
    return g


# ------------------------------------------------------------------ mine things
def beam(a, b, r=0.22, c=WOOD[0]):
    return tube([a, b], r, 5, c, caps=False)


def lantern_post(color=AMBER, h=4.2):
    """The arm points to -X."""
    g = lathe([(0.34, -0.5), (0.28, 0.5), (0.18, 0.7)], 6, IRON_D)
    g += tube([(0, 0, 0), (0, h, 0)], 0.15, 6, WOOD[1])
    g += tube([(0, h - 0.15, 0), (-1.1, h + 0.05, 0)], 0.1, 5, WOOD[0])
    g += tube([(0, h - 1.0, 0), (-0.7, h - 0.1, 0)], 0.07, 4, WOOD[0])
    g += tube([(-1.0, h, 0), (-1.0, h - 0.35, 0)], 0.04, 3, IRON)
    g += lathe([(0.12, h - 1.2), (0.36, h - 1.05), (0.4, h - 0.65), (0.3, h - 0.45)], 8, color, GLOW).move(-1.0)
    g += lathe([(0.42, h - 0.47), (0.08, h - 0.2)], 8, IRON_D, cap0=True).move(-1.0)
    g += lathe([(0.06, h - 1.33), (0.34, h - 1.2)], 8, IRON_D).move(-1.0)
    return g


def fence(L=4.0, knob=AMBER):
    """Barrier of thick beams along Z with a glowing stud on every post."""
    g = rbox((0, 0.42, -L / 2), (0.42, 1.5, 0.42), 0.03, rgb("a05c30"), GLOW)
    g += rbox((0, 0.68, 0), (0.24, 0.34, L), 0.03, rgb("d8894a"), GLOW)
    g += cone((0, 1.16, -L / 2), (0, 1.52, -L / 2), 0.24, 5, knob, GLOW)
    return g


def gem(x, y, z, r, color, seed=0):
    g = prism((x, y - r * 0.4, z), (0.3 * math.sin(seed), 1, 0.3 * math.cos(seed * 2)), r * 2.1, r * 0.75, color, seed, 5)
    return g


def cart(gems=(CYAN, PINK, VIOLET, GOLD), full=True, seed=1, body=rgb("c9542e")):
    """Mine cart, the rails run along Z."""
    rnd = random.Random(seed)
    g = rbox((0, 1.15, 0), (1.75, 1.1, 2.3), 0.12, body, taper=1.28)
    g += rbox((0, 1.72, 0), (2.36, 0.2, 3.08), 0.06, IRON)
    g += rbox((0, 1.05, 0), (2.04, 0.16, 2.72), 0.04, IRON_D)
    g += rbox((0, 0.55, 0), (1.5, 0.22, 2.4), 0.05, IRON_D)
    for x in (-0.85, 0.85):
        for z in (-0.75, 0.75):
            w = lathe([(0.1, -0.14), (0.45, -0.1), (0.45, 0.1), (0.1, 0.14)], 10, IRON, METAL, cap0=True, cap1=True)
            g += w.rot(rz=90).move(x, 0.45, z)
    if full:
        for i in range(9):
            g += gem(rnd.uniform(-0.75, 0.75), rnd.uniform(1.75, 2.05), rnd.uniform(-1.0, 1.0), rnd.uniform(0.28, 0.46), gems[i % len(gems)], i)
    return g


def rails(L=4.0, gauge=1.8):
    """Rails along Z with sleepers, the top at y = 0.16."""
    g = Geo()
    for i in range(int(L / 0.9)):
        g += rbox((0, 0.02, -L / 2 + 0.45 + i * 0.9), (gauge + 0.8, 0.12, 0.34), 0.02, WOOD[0])
    for x in (-gauge / 2, gauge / 2):
        g += rbox((x, 0.12, 0), (0.16, 0.12, L), 0.02, rgb("cfd8ee"))
    return g


def gear(R=6.0, thick=1.4, teeth=12, color=rgb("d9902e"), inner=rgb("8a5a2a")):
    """Cog wheel standing in the XY plane, the middle at the origin."""
    n = teeth * 4
    def ringpts(rad, z, toothed=False):
        out = []
        for i in range(n):
            a = 2 * math.pi * i / n
            q = rad * (1.16 if toothed and i % 4 in (1, 2) else 1.0)
            out.append(V(math.cos(a) * q, math.sin(a) * q, z))
        return out
    g = Geo()
    h = thick / 2
    rings = [ringpts(R * 0.68, -h), ringpts(R * 0.68, h), ringpts(R, h, True), ringpts(R, -h, True), ringpts(R * 0.68, -h)]
    for k in range(4):
        base = len(g.v)
        g.v += [p.copy() for p in rings[k]] + [p.copy() for p in rings[k + 1]]
        col = color if k != 0 else inner
        for i in range(n):
            j = (i + 1) % n
            g.f.append(((base + i, base + n + i, base + n + j, base + j), col, METAL))
    for i in range(6):
        a = i * math.pi / 3
        g += tube([(0, 0, 0), (math.cos(a) * R * 0.7, math.sin(a) * R * 0.7, 0)], R * 0.075, 6, inner)
    hub = lathe([(R * 0.2, -h * 1.3), (R * 0.22, 0), (R * 0.2, h * 1.3)], 12, color, METAL, cap0=True, cap1=True)
    g += hub.rot(rx=90)
    g += ellipsoid((0, 0, h * 1.35), (R * 0.1, R * 0.1, R * 0.1), 8, 6, rgb("ffe07a"), GLOW)
    return g


def drill(s=1.0):
    """Drilling machine on treads, the bit points to +Z."""
    g = Geo()
    for x in (-2.1, 2.1):
        g += rbox((x, 0.8, -0.6), (1.1, 1.5, 6.2), 0.6, rgb("3d4256"))
        for z in (-2.9, -0.7, 1.5):
            g += lathe([(0.55, -0.62), (0.55, 0.62)], 10, IRON, METAL, cap0=True, cap1=True).rot(rz=90).move(x, 0.8, z)
    g += rbox((0, 2.6, -0.9), (3.6, 2.4, 5.0), 0.5, rgb("ffb627"))
    g += rbox((0, 4.4, -1.8), (2.4, 1.6, 2.4), 0.4, rgb("ffb627"))
    g += rbox((0, 4.5, -0.55), (1.9, 0.9, 0.2), 0.06, rgb("9ef0ff"))
    g.f = [(i, c, GLOW if c == rgb("9ef0ff") else k) for i, c, k in g.f]
    for x in (-0.9, 0.9):
        g += tube([(x, 5.2, -2.4), (x, 6.6, -2.6)], 0.28, 8, IRON_D)
        g += ellipsoid((x * 1.6, 3.3, 1.65), (0.35, 0.35, 0.2), 8, 6, rgb("fff2b0"), GLOW)
    bit = lathe([(1.9, 0.0), (1.75, 0.3), (1.55, 1.0), (1.2, 2.0), (0.8, 3.1), (0.42, 4.1), (0.03, 5.0)], 16, rgb("c9d2ea"), METAL, cap0=True)
    bit = PR.stripes(bit, lambda c: c.y * 1.5 + math.atan2(c.x, c.z) / math.pi * 1.0 + 4, [rgb("e4ebff"), rgb("5a6482")])
    g += bit.rot(rx=90).move(0, 2.6, 1.7)
    return g.scale(s)


def skull(half=10.0):
    """Dragon skull over the road (the road runs along Z, the face looks to +Z)."""
    g = Geo()
    c = (BONE_D, BONE)
    head = ellipsoid((0, 12.6, -1.0), (7.4, 4.2, 5.4), 18, 11, BONE)
    g += PR.grad(head, 9.0, c[0], 15.5, c[1])
    snout = loft([ring(0, 0, 0, w, hh, 12) for w, hh in ((4.8, 3.0),)], BONE) if False else Geo()
    secs = [(1.5, 5.2, 2.6, 11.6), (5.0, 3.9, 1.9, 10.6), (8.0, 3.0, 1.45, 10.0), (10.4, 2.0, 0.9, 9.6)]
    rings = []
    for z, rx, ry, y in secs:
        rings.append([V(math.cos(a) * rx, y + math.sin(a) * ry, z) for a in [2 * math.pi * i / 12 for i in range(12)]])
    snout = loft(rings, BONE, cap1=True)
    g += PR.grad(snout.oriented(), 8.0, c[0], 13.0, c[1])
    for x in (-1, 1):
        # eye sockets with fire in them
        g += ellipsoid((x * 3.7, 12.9, 3.55), (2.2, 1.85, 1.1), 10, 7, rgb("2a1430"))
        g += ellipsoid((x * 3.7, 12.8, 4.35), (1.15, 1.05, 0.6), 10, 7, rgb("ff8a1a"), GLOW)
        g += ellipsoid((x * 3.7, 12.8, 4.9), (0.26, 0.85, 0.18), 6, 5, rgb("fff0a0"), GLOW)
        g += tube([(x * 1.4, 14.6, 4.0), (x * 4.2, 15.3, 3.8), (x * 6.6, 14.1, 2.0)], [0.6, 0.8, 0.5], 7, BONE_D)
        g += ellipsoid((x * 1.3, 11.2, 9.9), (0.55, 0.45, 0.6), 8, 5, rgb("2a1430"))  # nostrils
        # horns
        g += tube([(x * 5.0, 15.0, -2.0), (x * 8.6, 18.0, -3.6), (x * 10.2, 21.6, -2.6), (x * 9.4, 24.4, 0.2)], [1.5, 1.15, 0.72, 0.12], 8, rgb("d8c09a"))
        g += tube([(x * 6.8, 12.6, -2.4), (x * 10.6, 13.0, -4.6), (x * 12.6, 14.8, -4.2)], [0.95, 0.6, 0.1], 7, rgb("d8c09a"))
        # jawbones go down to the ground beside the road
        g += tube([(x * 6.0, 11.8, -0.5), (x * (half + 0.4), 9.6, 1.2), (x * (half + 2.0), 5.0, 2.0), (x * (half + 1.6), -2.0, 1.4)], [2.0, 1.6, 1.25, 1.6], 9, BONE)
        for k, (yy, xx) in enumerate(((8.6, half + 0.2), (6.6, half + 0.3), (4.6, half + 0.5))):
            g += cone((x * (xx + 0.8), yy + 0.3, 1.8), (x * (xx - 0.9), yy - 1.3, 2.6), 0.55, 6, rgb("fff6de"), MATTE)
        # teeth of the upper jaw
        for z, rx, ry, y in secs[:3]:
            g += cone((x * rx * 0.86, y - ry * 0.45, z + 0.7), (x * rx * 0.92, y - ry * 0.45 - 2.0, z + 1.0), 0.5, 6, rgb("fff6de"), MATTE)
    for i in range(5):  # crest
        z = 0.5 - i * 1.6
        g += cone((0, 16.2 - i * 0.15, z), (0, 18.6 - i * 0.35, z - 1.2), 0.75, 6, rgb("d8c09a"), MATTE)
    return g


def ribs(half=10.0, h=10.5):
    """An arch of two ribs and a vertebra over the road."""
    g = Geo()
    for x in (-1, 1):
        pts = [(x * math.sin(a) * (half + 1.6) if a > 0.01 else 0.0, math.cos(a) * h - 0.2, 0) for a in [math.pi / 2 * i / 8 for i in range(9)]]
        pts = [(p[0], p[1] + 0.6 * (i == 0), p[2]) for i, p in enumerate(pts)]
        pts.append((x * (half + 1.3), -2.0, 0))
        g += tube(pts, [0.55, 0.6, 0.66, 0.72, 0.78, 0.82, 0.86, 0.9, 0.95, 0.8], 7, BONE)
    g += ellipsoid((0, h + 0.3, 0), (1.2, 0.9, 1.0), 10, 6, BONE_D)
    g += cone((0, h + 0.8, 0), (0, h + 2.6, -0.6), 0.5, 6, BONE, MATTE)
    return g


def pickaxe():
    g = tube([(0, 0, 0), (0.5, 2.4, 0)], 0.11, 6, WOOD[1])
    g += tube([(-0.35, 2.05, 0), (0.2, 2.5, 0), (0.55, 2.5, 0), (1.2, 1.95, 0)], [0.04, 0.17, 0.17, 0.04], 5, IRON, METAL)
    return g


def tnt():
    g = PR.barrel(rgb("e8392f"))
    g += tube([(0, 1.1, 0), (0.12, 1.45, 0), (0.3, 1.55, 0.1)], 0.05, 4, rgb("2b2b33"))
    g += ellipsoid((0.33, 1.6, 0.12), (0.12, 0.12, 0.12), 6, 4, rgb("ffe070"), GLOW)
    return g


def miner(c, seed):
    """Spectator with a helmet lamp."""
    g = PR.fan(c, seed)
    g += ellipsoid((0, 1.17, 0), (0.4, 0.27, 0.38), 10, 5, GOLD, lat0=0.0)
    g += torus((0, 1.19, 0), 0.4, 0.05, 10, 4, GOLD)
    g += ellipsoid((0, 1.3, 0.34), (0.11, 0.11, 0.08), 7, 4, rgb("fff6c0"), GLOW)
    return g


def headframe(h=16.0):
    """The tower of the lift over a shaft, with a wheel on top."""
    g = Geo()
    for x in (-1, 1):
        for z in (-1, 1):
            g += beam((x * 3.6, -3, z * 3.6), (x * 1.6, h, z * 1.6), 0.36)
    for k in range(4):
        y0, y1 = h * k / 4, h * (k + 1) / 4
        w0, w1 = 3.6 - 2.0 * (y0 + 3) / (h + 3), 3.6 - 2.0 * (y1 + 3) / (h + 3)
        for side in (-1, 1):
            g += beam((-w0, y0, side * w0), (w1, y1, side * w1), 0.16, WOOD[1])
            g += beam((side * w1, y1, -w1), (side * w1, y1, w1), 0.2)
            g += beam((-w1, y1, side * w1), (w1, y1, side * w1), 0.2)
    g += rbox((0, h + 0.3, 0), (4.4, 0.6, 4.4), 0.1, WOOD[1])
    g += gear(2.6, 0.5, 14, IRON, IRON_D).move(0, h + 3.2, 0)
    g += beam((-1.4, h, 0), (0, h + 3.2, 0), 0.2, IRON_D)
    g += beam((1.4, h, 0), (0, h + 3.2, 0), 0.2, IRON_D)
    g += ellipsoid((0, h - 0.6, 0), (0.6, 0.6, 0.6), 8, 6, AMBER, GLOW)
    return g


def frame(half, h=9.6):
    """Timber support of a gallery across the road (the road runs along Z)."""
    g = Geo()
    for x in (-1, 1):
        g += rbox((x * half, h / 2 - 0.5, 0), (0.8, h + 1.0, 0.8), 0.03, rgb("b8763c"))
        g += tube([(x * half, h - 2.4, 0), (x * (half - 2.4), h - 0.1, 0)], 0.3, 5, rgb("9a5c2c"))
        g += ellipsoid((x * (half - 0.55), 3.6, 0), (0.3, 0.42, 0.3), 7, 5, AMBER, GLOW)
    g += rbox((0, h + 0.3, 0), (half * 2 + 1.8, 0.8, 0.9), 0.03, rgb("d0925a"))
    for x in (-half * 0.45, half * 0.45):
        g += tube([(x, h, 0), (x, h - 0.5, 0)], 0.06, 3, IRON_D)
        g += ellipsoid((x, h - 0.85, 0), (0.4, 0.5, 0.4), 8, 6, AMBER, GLOW)
    return g


def cave_shell(b, r, s0, s1, clear=2.0, h=13.5, step=3.2, seed=5):
    """A tunnel of rock along the road, both sides of the shell, with a ragged mouth at both ends."""
    rnd = random.Random(seed)
    n = max(4, int(round((s1 - s0) / step)))
    m = 16
    inner, outer = [], []
    for k in range(n + 1):
        s = s0 + (s1 - s0) * k / n
        i = r.i(s)
        ex = max(r.wl[i] + r.sl[i], r.wr[i] + r.sr[i]) + clear
        end = k in (0, n)
        a_in, a_out = [], []
        for j in range(m + 1):
            a = math.pi * j / m
            c, sn = math.cos(a), math.sin(a)
            lump = b.nz(np.array([s * 1.0]), np.array([j * 7.0]), 6.0, 2)[0]
            q = 1.0 + 0.13 * lump
            qo = 1.42 + 0.16 * b.nz(np.array([s + 90.0]), np.array([j * 5.0]), 5.0, 2)[0] + (rnd.uniform(-0.05, 0.14) if end else 0)
            for lst, kx, ky in ((a_in, q, q), (a_out, qo, qo * 1.08)):
                u = -c * ex * kx
                yy = (max(sn, 0.0) ** 0.62) * h * ky - (2.5 if j in (0, m) else 0.0)
                x, y, z, _ = r.point(s % r.length, 0)
                lst.append(V(x + r.rx[i] * u, y + yy, z + r.rz[i] * u))
        inner.append(a_in)
        outer.append(a_out)
    dark, lit, top = rgb("684064"), rgb("8a5a6c"), rgb("6a4660")
    for rows, flip, cols in ((inner, True, (dark, lit)), (outer, False, (rgb("3a2840"), top))):
        g = Geo()
        for row in rows:
            g.v += [p.copy() for p in row]
        for k in range(n):
            for j in range(m):
                a = k * (m + 1) + j
                q = (a, a + 1, a + m + 2, a + m + 1)
                t = sm(2.0, 14.0, j if j < m / 2 else m - j) * 0.4 + 0.3 + 0.35 * float(b.nz(np.array([k * 3.0]), np.array([j * 3.0]), 9.0)[0]) + (0.25 if (j + 1) % 5 == 0 else 0)
                col = tuple(lerp(x, y, t) for x, y in zip(*cols))
                g.f.append((tuple(reversed(q)) if flip else q, col, MATTE))
        # the inner faces must look at the road
        idx = g.f[m // 2][0]
        nrm = (g.v[idx[1]] - g.v[idx[0]]).cross(g.v[idx[2]] - g.v[idx[0]])
        cen = sum((g.v[i] for i in idx), Vector()) / 4
        x, y, z, _ = r.point((s0 + 1.0) % r.length, 0)
        inward = (V(x, y + h * 0.4, z) - cen).dot(nrm) > 0
        if inward != (rows is inner):
            g.f = [(tuple(reversed(i)), c, k) for i, c, k in g.f]
        add_geo(b, g, sharp=110)
    for k, sgn in ((0, -1), (n, 1)):
        g = Geo()
        g.v = [p.copy() for p in inner[k]] + [p.copy() for p in outer[k]]
        for j in range(m):
            q = (j, j + 1, m + 1 + j + 1, m + 1 + j)
            g.f.append((q, rgb("a06a70") if j % 2 else rgb("8a5868"), MATTE))
        idx = g.f[m // 2][0]
        nrm = (g.v[idx[1]] - g.v[idx[0]]).cross(g.v[idx[2]] - g.v[idx[0]])
        i = r.i(s0 if k == 0 else s1)
        if (V(r.fx[i], 0, r.fz[i]) * sgn).dot(nrm) < 0:
            g.f = [(tuple(reversed(i)), c, q) for i, c, q in g.f]
        add_geo(b, g, sharp=20)
    return inner


def trestle(b, r, s0, s1, floor=-3.0, step=7.0, broken=None):
    """Wooden legs with braces under a bridge of the road r."""
    n = max(1, int((s1 - s0) / step))
    prev = None
    for k in range(n + 1):
        s = s0 + (s1 - s0) * k / n
        i = r.i(s)
        g = Geo()
        ends = []
        for side in (-1, 1):
            u = (r.wr[i] + r.sr[i] - 0.4) if side > 0 else -(r.wl[i] + r.sl[i] - 0.4)
            x, y, z, _ = r.point(s % r.length, u)
            bx, bz = x + r.rx[i] * side * 1.2, z + r.rz[i] * side * 1.2
            g += beam((x, y - 0.5, z), (bx, floor, bz), 0.36, WOOD[0])
            ends.append((V(x, y - 0.8, z), V(bx, floor + 1.0, bz)))
        g += beam(tuple(ends[0][0]), tuple(ends[1][0]), 0.3, WOOD[1])
        g += beam(tuple(ends[0][0]), tuple(ends[1][1]), 0.16, WOOD[0])
        g += beam(tuple(ends[1][0]), tuple(ends[0][1]), 0.16, WOOD[0])
        if prev:
            for q in (0, 1):
                g += beam(tuple(prev[q][0]), tuple(ends[q][1].lerp(ends[q][0], 0.45)), 0.14, WOOD[0])
                g += beam(tuple(prev[q][1].lerp(prev[q][0], 0.45)), tuple(ends[q][1].lerp(ends[q][0], 0.45)), 0.18, WOOD[1])
        prev = ends
        add_geo(b, g)
