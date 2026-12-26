"""Scenery of the lost temple in the jungle. Same rules as props.py: metres, y = 0 on the ground, sRGB colours."""
import math
import random

from mathutils import Vector, noise as mnoise

import props as PR
from geo import *  # noqa: F403

STONE = (rgb("a39a7c"), rgb("bcb08a"), rgb("8a8268"), rgb("cfc29a"))
MOSS = (rgb("4f8a3c"), rgb("74a840"), rgb("356d3a"))
BARK = (rgb("5a3a24"), rgb("a0754a"))
LEAF = (rgb("0f5a33"), rgb("2f9a3a"), rgb("8ccf3c"))
FLAME, FLAME2, EYE = rgb("ff7a18"), rgb("ffe35a"), rgb("ffe04a")


def mul(c, k):
    return tuple(clamp(x * k) for x in c)


def block(c, size, color, bottom=False):
    """A plain box; its underside is never seen (except for ceilings), so it is left out."""
    g = rbox(c, size, 0.0, color)
    if not bottom:
        del g.f[0]
    return g


def stone_color(rnd, moss=0.12):
    if rnd.random() < moss:
        return mul(MOSS[rnd.randrange(3)], rnd.uniform(0.95, 1.15))
    return mul(STONE[rnd.randrange(4)], rnd.uniform(0.92, 1.06))


# ------------------------------------------------------------------ plants
def leaf(g, base, yaw, L, w, up, col, m=5, ragged=0.0, rnd=None):
    """One big leaf that rises and hangs over: a strip with a fold along the middle."""
    dx, dz = math.sin(yaw), math.cos(yaw)
    side = V(dz, 0, -dx)
    s = len(g.v)
    for i in range(m + 1):
        t = i / m
        c = base + V(dx * L * t * 0.95, up * L * (t - 0.75 * t * t) * 1.1, dz * L * t * 0.95)
        ww = w * math.sin(math.pi * min(1, t * 0.84 + 0.12)) ** 0.7
        if ragged and i % 2 == 0:
            ww *= 1 - ragged
        g.v += [c - side * ww + V(0, -0.22 * ww, 0), c + V(0, 0.05, 0), c + side * ww + V(0, -0.22 * ww, 0)]
    for i in range(m):
        b = s + i * 3
        a0 = [mul(tuple(lerp(x, y, q) for x, y in zip(col[0], col[1])), 1.0) for q in (i / m, (i + 1) / m)]
        d = [mul(c, 0.78) for c in a0]
        g.f.append(((b, b + 1, b + 4, b + 3), [d[0], a0[0], a0[1], d[1]], MATTE))
        g.f.append(((b + 1, b + 2, b + 5, b + 4), [a0[0], d[0], d[1], a0[1]], MATTE))
    return g


def bigleaf(seed=1, size=2.6, n=6):
    """A plant of huge leaves near the ground."""
    rnd = random.Random(seed)
    g = Geo()
    cols = [(LEAF[0], LEAF[1]), (rgb("14663a"), rgb("5cc23e")), (LEAF[1], LEAF[2])]
    for j in range(n):
        a = 2 * math.pi * j / n + rnd.uniform(-0.3, 0.3)
        L = size * rnd.uniform(0.7, 1.15)
        leaf(g, V(0, 0.2, 0), a, L, size * 0.24 * rnd.uniform(0.8, 1.2), rnd.uniform(0.7, 1.5), cols[rnd.randrange(3)], 4, 0.22 if seed % 2 else 0.0)
    return g


def flower(seed=1, c=rgb("ff4a6e")):
    """A giant tropical flower on a tuft."""
    rnd = random.Random(seed)
    g = bigleaf(seed + 3, 1.3, 5)
    for i in range(6):
        a = i * math.pi / 3
        leaf(g, V(0, 1.0, 0), a, 1.15, 0.42, 0.7, (mul(c, 0.8), mul(c, 1.2)), 3)
    g += ellipsoid((0, 1.3, 0), (0.28, 0.22, 0.28), 8, 5, FLAME2, GLOW)
    return g


def jtree(h=16.0, seed=1):
    """Huge rain forest tree: buttress roots, a crooked trunk, a flat wide crown, vines."""
    rnd = random.Random(seed)
    g = Geo()
    k = 6
    lean = rnd.uniform(-1.6, 1.6)
    pts = [V(lean * (i / k) ** 2 + 0.3 * math.sin(i * 1.9 + seed), h * i / k, 0.3 * math.cos(i * 1.3 + seed)) for i in range(k + 1)]
    rad = [1.25 - 0.75 * (i / k) + (0.6 if i == 0 else 0) for i in range(k + 1)]
    t = loft([ring(p.x, p.y - (0.6 if i == 0 else 0), p.z, r, r, 6) for i, (p, r) in enumerate(zip(pts, rad))], BARK[0])
    g += PR.grad(t, 0, BARK[0], h, BARK[1])
    for i in range(5):
        a = i * 1.256 + rnd.random()
        dx, dz = math.sin(a), math.cos(a)
        g += tube([(dx * 0.7, 2.6, dz * 0.7), (dx * 1.8, 0.8, dz * 1.8), (dx * 3.3, -0.3, dz * 3.3)], [0.45, 0.34, 0.12], 5, mul(BARK[0], 1.15), caps=False)
    top = pts[-1]
    crowns = [(top.x, top.y + 0.6, top.z, 5.6)]
    for i in range(4):
        a = i * 1.57 + rnd.random()
        r = rnd.uniform(3.0, 4.0)
        c = (top.x + math.sin(a) * 4.8, top.y - rnd.uniform(0.3, 2.2), top.z + math.cos(a) * 4.8, r)
        crowns.append(c)
        g += tube([tuple(pts[-2]), (c[0], c[1] - r * 0.3, c[2])], [0.42, 0.18], 5, BARK[0], caps=False)
    for q, (x, y, z, r) in enumerate(crowns):
        e = ellipsoid((x, y, z), (r, r * 0.48, r), 8, 5)
        o = Vector((seed * 2.1, q * 3.7, 0))
        e.v = [v + (v - V(x, y, z)) * (0.5 * mnoise.noise(v * 0.55 + o)) for v in e.v]
        g += PR.grad(e, y - r * 0.5, LEAF[0], y + r * 0.55, LEAF[2] if q % 2 == 0 else LEAF[1])
        for j in range(1 if q else 2):  # vines that hang from the crown
            a = rnd.random() * 6.28
            vx, vz = x + math.sin(a) * r * 0.75, z + math.cos(a) * r * 0.75
            L = rnd.uniform(3.0, min(7.0, y - 5.0 if y > 8 else 3.0))
            g += tube([(vx, y - 1.0, vz), (vx + 0.25, y - 1.0 - L * 0.5, vz), (vx, y - 1.0 - L, vz + 0.2)], 0.07, 3, MOSS[2], caps=False)
            for i in range(2):
                p = V(vx + 0.1, y - 1.6 - L * i / 3.2, vz)
                leaf(g, p, a + i * 2.1, 0.8, 0.28, 0.2, (LEAF[1], LEAF[2]), 1)
    return g


def canopy(seed=1, h=10.0):
    """Cheap tree for the thick forest behind."""
    rnd = random.Random(seed)
    g = tube([(0, -0.5, 0), (0, h * 0.6, 0)], [0.55, 0.3], 5, BARK[0], caps=False)
    for i in range(4):
        x, z = (0, 0) if i == 0 else (math.sin(i * 2.1) * 2.6, math.cos(i * 2.1) * 2.6)
        y = h * (0.85 if i == 0 else 0.66) + rnd.uniform(-0.6, 0.6)
        r = 3.6 if i == 0 else 2.8
        e = ellipsoid((x, y, z), (r, r * 0.8, r), 7, 4)
        o = Vector((seed * 4.1, i * 1.3, 0))
        e.v = [v + (v - V(x, y, z)) * (0.45 * mnoise.noise(v * 0.7 + o)) for v in e.v]
        g += PR.grad(e, y - r * 0.7, rgb("0b4a34"), y + r * 0.8, LEAF[1] if seed % 2 else rgb("6fae3a"))
    return g


def vine_clump(seed=1):
    rnd = random.Random(seed)
    g = Geo()
    for i in range(10):
        a = rnd.random() * 6.28
        r = rnd.uniform(0.2, 1.4)
        leaf(g, V(math.sin(a) * r, 0.1, math.cos(a) * r), a, rnd.uniform(0.7, 1.4), 0.3, rnd.uniform(0.8, 1.6), (LEAF[1], LEAF[2]), 3)
    return g


def fernpalm(h=7.0, seed=1):
    """Tree fern: a thin trunk and a fan of long ragged fronds."""
    rnd = random.Random(seed)
    g = Geo()
    lean = rnd.uniform(-1.2, 1.2)
    pts = [V(lean * (i / 5) ** 2, h * i / 5, 0) for i in range(6)]
    g += PR.grad(loft([ring(p.x, p.y - (0.5 if i == 0 else 0), p.z, 0.34 - 0.03 * i, 0.34 - 0.03 * i, 6) for i, p in enumerate(pts)], BARK[0]), 0, BARK[0], h, BARK[1])
    for j in range(9):
        a = j * 0.698 + rnd.uniform(-0.2, 0.2)
        leaf(g, pts[-1], a, rnd.uniform(3.2, 4.4), 0.85, rnd.uniform(0.45, 0.95), (LEAF[1], rgb("b4e044")), 7, 0.4)
    g += ellipsoid((pts[-1].x, h + 0.2, 0), (0.55, 0.45, 0.55), 7, 4, rgb("c9822e"))
    return g


# ------------------------------------------------------------------ ruins
def column(h=8.0, seed=1, broken=False):
    rnd = random.Random(seed)
    g = block((0, 0.1, 0), (2.6, 1.2, 2.6), STONE[2])
    n = 10
    rings = []
    k = max(3, int(h / 2.2))
    for i in range(k + 1):
        y = 0.7 + (h - 0.7) * i / k
        pts = ring(0, y, 0, 0.95 - 0.12 * i / k, 0.95 - 0.12 * i / k, n)
        pts = [p * 1 for p in pts]
        for j in range(0, n, 2):
            pts[j] = V(pts[j].x * 0.86, pts[j].y, pts[j].z * 0.86)
        if broken and i == k:
            pts = [p + V(0, rnd.uniform(-1.4, 0.3), 0) for p in pts]
        rings.append(pts)
    g += PR.grad(loft(rings, STONE[0], cap1=True), 0.5, STONE[2], h, STONE[3])
    if not broken:
        g += block((0, h + 0.3, 0), (2.2, 0.6, 2.2), STONE[3])
        g += block((0, h + 0.85, 0), (2.7, 0.55, 2.7), STONE[0])
    g += torus((0, h * 0.62, 0), 0.92, 0.2, 10, 4, MOSS[1])
    for i in range(3):
        a = rnd.random() * 6.28
        g += tube([(math.sin(a) * 0.9, h * 0.62, math.cos(a) * 0.9), (math.sin(a) * 1.05, h * 0.35, math.cos(a) * 1.05)], 0.06, 3, MOSS[2], caps=False)
    return g


def fallen(seed=1):
    g = lathe([(0.9, -2.2), (0.95, -0.7), (0.9, 0.8), (0.82, 2.2)], 10, STONE[0], cap0=True, cap1=True).rot(rx=90).move(0, 0.75, 0)
    g += block((0.3, 0.3, 3.4), (1.9, 1.1, 1.6), STONE[2]).rot(ry=24, pivot=(0, 0, 3.4))
    return g


def wall_piece(seed=1, L=3.0, h=0.9, moss=0.25):
    """Barrier of old blocks along Z."""
    rnd = random.Random(seed)
    g = Geo()
    z = -L / 2
    for i in range(2):
        d = L / 2
        hh = h * rnd.uniform(0.8, 1.3)
        g += block((rnd.uniform(-0.05, 0.05), hh / 2 - 0.2, z + d / 2), (0.75, hh + 0.2, d - 0.16), stone_color(rnd, moss))
        z += d
    if seed % 2:
        g += ellipsoid((0, h * 1.05, rnd.uniform(-0.8, 0.8)), (0.5, 0.2, 0.8), 6, 3, MOSS[1])
    return g


def ruin_wall(seed=1, L=4.0, h=3.6):
    rnd = random.Random(seed)
    g = Geo()
    rows = 3
    for j in range(rows):
        n = 2
        hh = h / rows
        for i in range(n):
            if j == rows - 1 and rnd.random() < 0.45:
                continue
            g += block((0, hh * (j + 0.5) - 0.1, -L / 2 + L * (i + 0.5) / n + (0.3 if j % 2 else -0.3)), (1.1 - j * 0.08, hh - 0.08, L / n - 0.1), stone_color(rnd, 0.18))
    for i in range(3):
        z = rnd.uniform(-L / 2, L / 2)
        g += tube([(-0.62, h * rnd.uniform(0.7, 1.0), z), (-0.66, h * 0.3, z + 0.3)], 0.07, 3, MOSS[2], caps=False)
        leaf(g, V(-0.6, h * rnd.uniform(0.3, 0.7), z), -math.pi / 2, 0.9, 0.35, 0.3, (LEAF[1], LEAF[2]), 3)
    return g


def arch(half=7.0, h=7.6, seed=1):
    """Broken stone arch over a road that runs along Z."""
    rnd = random.Random(seed)
    g = Geo()
    for x in (-1, 1):
        for j in range(5):
            g += block((x * (half + 1.0), h / 5 * (j + 0.5), 0), (1.9 - (j % 2) * 0.2, h / 5 - 0.06, 1.9), stone_color(rnd, 0.15))
    n = int(half * 2 / 2.2) + 2
    for i in range(n):
        x = -half - 1.6 + (i + 0.5) * (half * 2 + 3.2) / n
        g += block((x, h + 0.75, 0), ((half * 2 + 3.2) / n - 0.08, 1.4, 2.2), stone_color(rnd, 0.1))
        if i % 2:
            g += block((x, h + 1.75, 0), (1.3, 0.6, 1.8), stone_color(rnd, 0.3))
        if i % 3 == 0:
            L = rnd.uniform(0.6, 1.4)
            g += tube([(x, h + 0.2, 0.8), (x + 0.2, h - L, 0.9)], 0.06, 3, MOSS[2], caps=False)
            leaf(g, V(x + 0.2, h - L, 0.9), rnd.random() * 6, 0.6, 0.24, 0.1, (LEAF[1], LEAF[2]), 2)
    g += block((0, h + 0.75, 1.15), (1.5, 1.0, 0.25), rgb("3fe0c0"))
    g.f[-6:] = [(i, c, GLOW) for i, c, _ in g.f[-6:]]
    return g


def torch(h=2.4):
    g = lathe([(0.34, -0.3), (0.26, 0.2), (0.2, h - 0.3), (0.45, h), (0.5, h + 0.18)], 8, STONE[2], cap1=True)
    g += lathe([(0.3, h + 0.15), (0.46, h + 0.5), (0.3, h + 0.95), (0.1, h + 1.3), (0.0, h + 1.55)], 7, FLAME, GLOW)
    for i in range(2):
        a = i * 3.1
        g += cone((math.sin(a) * 0.3, h + 0.3, math.cos(a) * 0.3), (math.sin(a) * 0.42, h + 1.0, math.cos(a) * 0.42), 0.14, 5, FLAME2, GLOW)
    return g


def flame_sway(h):
    return lambda v: (clamp((v.y - h - 0.2) / 1.4) * 0.45, (v.x + v.z) * 0.3 % 0.8)


def pyramid(hw=38.0, hl=26.0, passage=13.0, ph=10.5, layers=6, lh=4.6, seed=3):
    """Stepped pyramid that the road goes through; the passage runs along Z."""
    rnd = random.Random(seed)
    g = Geo()
    step_x, step_z = 4.6, 3.4

    def run(a, b, fixed, depth, y, h, axis, sgn):
        n = max(1, int(round((b - a) / 7.2)))
        for i in range(n):
            u = a + (b - a) * (i + 0.5) / n
            L = (b - a) / n - 0.1
            c = stone_color(rnd, 0.09)
            trim = i % 2 == 0
            Lc = 2 * (b - a) / n - 0.1
            uc = u + (L / 2 if i + 1 < n else 0)
            off = fixed - sgn * depth / 2 + rnd.uniform(-0.12, 0.12)
            if axis == "x":
                g.add(block((u, y + h / 2, off), (L, h - 0.1, depth), c))
                if trim:
                    g.add(block((uc, y + h - 0.35, fixed + sgn * 0.18), (Lc if i + 1 < n else L, 0.5, 0.5), STONE[3]))
            else:
                g.add(block((off, y + h / 2, u), (depth, h - 0.1, L), c))
                if trim:
                    g.add(block((fixed + sgn * 0.18, y + h - 0.35, uc), (0.5, 0.5, Lc if i + 1 < n else L), STONE[3]))
    for k in range(layers):
        y = k * lh - (1.0 if k == 0 else 0)
        h = lh + (1.0 if k == 0 else 0)
        x, z = hw - k * step_x, hl - k * step_z
        for sgn in (-1, 1):
            run(-z, z, sgn * x, 6.0, y, h, "z", sgn)
            if y + h < ph + 0.5:
                run(-x, -passage, sgn * z, 6.0, y, h, "x", sgn)
                run(passage, x, sgn * z, 6.0, y, h, "x", sgn)
            else:
                run(-x, x, sgn * z, 6.0, y, h, "x", sgn)
    # passage: walls, ceiling beams, glowing carvings
    for sgn in (-1, 1):
        for j in range(3):
            n = 11
            for i in range(n):
                z = -hl + (i + 0.5) * 2 * hl / n
                g += block((sgn * (passage + 0.8), (j + 0.5) * ph / 3, z), (1.6, ph / 3 - 0.08, 2 * hl / n - 0.1), mul(stone_color(rnd, 0.05), 1.0))
        for i in range(5):
            z = -hl + 6 + i * (2 * hl - 12) / 4
            col = rgb("39e6c4") if i % 2 else rgb("ffb020")
            # a stepped pyramid under a sun, or a diamond of stones: pictures, not letters
            marks = ((2.8, 0.0, 0.45, 2.8), (3.45, 0.0, 0.45, 2.0), (4.1, 0.0, 0.45, 1.2), (5.3, 0.0, 0.9, 0.9)) if i % 2 else (
                (5.7, 0.0, 0.5, 0.5), (5.0, -0.7, 0.5, 0.5), (5.0, 0.7, 0.5, 0.5), (4.3, -1.4, 0.5, 0.5), (4.3, 0.0, 0.7, 0.7), (4.3, 1.4, 0.5, 0.5), (3.6, -0.7, 0.5, 0.5), (3.6, 0.7, 0.5, 0.5), (2.9, 0.0, 0.5, 0.5))
            for y_, dz, hh, ww in marks:
                q = block((sgn * (passage - 0.05), y_, z + dz), (0.16, hh, ww), col, True)
                q.f = [(a, c, GLOW) for a, c, _ in q.f]
                g += q
            g += torch(2.6).scale(0.9).move(sgn * (passage - 0.9), 0, z + 4.6)
    for i in range(9):
        z = -hl + 3.0 + i * (2 * hl - 6.0) / 8
        for j in range(4):
            x = -passage + (j + 0.5) * passage * 2 / 4
            g += block((x, ph + 0.5 + 0.2 * (i % 2), z), (passage / 2 - 0.08, 1.0, (2 * hl - 6.0) / 8 + 0.1), stone_color(rnd, 0.06), True)
    # frames of the two entrances
    for sz in (-1, 1):
        z = sz * (hl + 0.7)
        for sx in (-1, 1):
            for j in range(4):
                g += block((sx * (passage + 1.4), j * ph / 4 + ph / 8, z), (2.8, ph / 4 - 0.1, 1.8), STONE[1 if j % 2 else 3])
            g += torch(3.2).scale(1.4).move(sx * (passage + 4.6), 0, sz * (hl + 3.0))
        for j in range(9):
            x = -passage - 3 + (j + 0.5) * (passage * 2 + 6) / 9
            g += block((x, ph + 1.4, z), ((passage * 2 + 6) / 9 - 0.1, 2.6, 2.0), STONE[1 if j % 2 else 3])
        g += ellipsoid((0, ph + 3.9, z), (2.8, 2.2, 1.0), 12, 8, STONE[3])
        for sx in (-1, 1):
            g += ellipsoid((sx * 1.1, ph + 4.3, z + sz * 0.85), (0.55, 0.55, 0.35), 8, 6, EYE, GLOW)
        g += block((0, ph + 3.0, z + sz * 0.95), (2.6, 0.4, 0.3), rgb("5a3a20"))
    # shrine on top
    y = layers * lh
    x, z = hw - layers * step_x, hl - layers * step_z
    for sx in (-1, 1):
        for sz in (-1, 1):
            g += column(6.0, 5).scale(0.9).move(sx * (x - 1.4), y - 0.4, sz * (z - 1.0))
    g += block((0, y + 6.6, 0), (x * 2 + 1, 1.4, z * 2 + 1), STONE[1])
    g += block((0, y + 7.9, 0), (x * 1.5, 1.4, z * 1.4), STONE[3])
    g += lathe([(2.2, y), (3.0, y + 1.6), (2.2, y + 3.4), (0.8, y + 4.6), (0, y + 5.0)], 9, FLAME, GLOW)
    for i in range(14):  # plants on the ledges
        k = rnd.randrange(1, layers - 1)
        x, z = hw - k * step_x - 1.5, hl - k * step_z - 1.0
        sx, sz = rnd.choice((-1, 1)), rnd.choice((-1, 1))
        if rnd.random() < 0.5:
            px, pz = sx * x, sz * rnd.uniform(0, z)
        else:
            px, pz = sx * rnd.uniform(passage, x), sz * z
        g += bigleaf(k + i, 2.0, 5).move(px, k * lh + 0.1, pz)
    return g


def frog_idol(half=11.0, h=9.0):
    """Giant stone frog that sits over the road (along Z); its face looks to +Z."""
    stone, light = rgb("5f8a62"), rgb("c4c98a")
    g = Geo()
    head = ellipsoid((0, h + 4.4, -0.5), (half + 4.0, 5.6, 6.5), 26, 16, stone)
    head.v = [V(v.x, max(v.y, h + 0.6 - 0.6 * (abs(v.x) / half) ** 2), v.z) for v in head.v]
    PR.grad(head, h + 0.6, mul(stone, 0.85), h + 9.5, rgb("8fae5a"))
    head.f = [(i, light if head.fc(i).y < h + 3.4 else c, k) for i, c, k in head.f]
    g += head
    # mouth: a wide dark smile and lips
    for y, r, c in ((h + 3.5, 0.45, rgb("2c4232")), (h + 2.8, 0.55, light)):
        pts = []
        for i in range(13):
            t = i / 12 * 2 - 1
            x = t * (half + 1.6)
            z = -0.5 + 6.5 * math.sqrt(max(0.0, 1 - (x / (half + 4.2)) ** 2 - ((y - h - 4.4) / 5.8) ** 2)) + 0.1
            pts.append((x, y + t * t * 1.6, z))
        g += tube(pts, r, 6, c)
    for x in (-1, 1):
        g += ellipsoid((x * 1.6, h + 6.0, 5.8), (0.45, 0.35, 0.3), 7, 4, rgb("2c4232"))
        cx, cy, cz = x * half * 0.62, h + 9.6, 1.2
        g += ellipsoid((cx, cy, cz), (3.5, 3.3, 3.2), 16, 11, stone)
        g += ellipsoid((cx, cy + 0.2, cz + 2.1), (2.35, 2.25, 1.5), 16, 10, EYE, GLOW)
        g += ellipsoid((cx, cy + 0.2, cz + 3.45), (0.55, 1.6, 0.3), 8, 8, rgb("3a2410"))
        g += torus((0, 0, 0), 2.6, 0.55, 16, 6, light).rot(rx=90).move(cx, cy + 0.2, cz + 2.3)
        # forelegs as the two pillars, toes on the ground
        px = x * (half + 1.9)
        leg = loft([ring(px, -0.6, 0.5, 2.3, 2.6, 10), ring(px, 3.0, 0, 1.7, 1.9, 10), ring(px, 6.5, -0.3, 2.1, 2.3, 10), ring(px, h + 3.0, -1.0, 2.7, 3.0, 10)], stone)
        g += PR.grad(leg, 0, mul(stone, 0.8), h, light)
        for j in (-1, 0, 1):
            g += tube([(px + j * 0.6, 0.6, 1.8), (px + j * 1.7, 0.45, 4.6)], [0.75, 0.5], 6, stone)
            g += ellipsoid((px + j * 1.75, 0.5, 4.8), (0.75, 0.55, 0.75), 8, 5, light)
        g += ellipsoid((x * (half + 6.0), 3.2, -3.6), (3.6, 4.4, 4.8), 14, 9, mul(stone, 0.92))
        g += torus((px, h - 1.4, -0.4), 2.35, 0.4, 14, 5, rgb("e0b23c"))
    # crown and necklace
    for i in range(7):
        x = (i - 3) * 1.9
        g += cone((x, h + 9.5 - abs(i - 3) * 0.2, 0.4), (x * 1.12, h + 12.8 - abs(i - 3) * 0.7, 0.2), 0.8, 6, rgb("e8b830"), MATTE)
    g += ellipsoid((0, h + 8.3, 5.0), (1.0, 1.0, 0.6), 10, 7, rgb("3fe0c0"), GLOW)
    rnd = random.Random(9)
    for i in range(16):
        x = rnd.uniform(-half - 2, half + 2)
        y = h + 4.4 + 5.6 * math.sqrt(max(0, 1 - (x / (half + 4)) ** 2)) - 0.3
        g += ellipsoid((x, y, rnd.uniform(-4, 0)), (rnd.uniform(1, 2), 0.45, rnd.uniform(1, 2)), 8, 4, MOSS[rnd.randrange(2)])
        if i % 2 == 0:
            g += tube([(x, y, -2), (x * 1.05, y - 3.0, -6.4)], 0.1, 3, MOSS[2], caps=False)
    return g


def statue(seed=1):
    """Small guardian: a stone head with glowing eyes."""
    rnd = random.Random(seed)
    c = stone_color(rnd, 0.0)
    g = block((0, 0.3, 0), (3.2, 1.0, 2.8), STONE[2])
    g += rbox((0, 2.6, 0), (2.6, 3.8, 2.2), 0.35, c, taper=0.82)
    g += rbox((0, 3.5, 1.05), (2.5, 0.55, 0.5), 0.15, mul(c, 0.8))
    g += rbox((0, 2.6, 1.2), (0.55, 1.4, 0.55), 0.18, c)
    g += rbox((0, 1.55, 1.05), (1.6, 0.55, 0.35), 0.1, mul(c, 0.62))
    for x in (-1, 1):
        g += ellipsoid((x * 0.62, 3.05, 1.08), (0.36, 0.26, 0.2), 8, 5, rgb("43f0c8"), GLOW)
        g += rbox((x * 1.45, 2.7, 0), (0.4, 1.4, 1.0), 0.12, mul(c, 0.9))
    g += rbox((0, 4.75, 0), (3.0, 0.6, 2.4), 0.15, rgb("e0b23c"))
    for i in range(5):
        g += cone(((i - 2) * 0.6, 4.95, 0), ((i - 2) * 0.75, 6.2 - abs(i - 2) * 0.25, 0), 0.34, 5, MOSS[1], MATTE)
    return g


# ------------------------------------------------------------------ water
def falls(w=11.0, h=18.0):
    """Sheet of falling water, faces +Z; the shader makes it run (second texture coordinate below zero)."""
    g = Geo()
    nx, ny = 8, int(h / 0.8)
    cols = [rgb("7ff0e8"), rgb("d8fffa"), rgb("38cfd6"), rgb("a8f8f0")]
    for j in range(ny + 1):
        t = j / ny
        for i in range(nx + 1):
            s = i / nx - 0.5
            g.v.append(V(s * w * (1 + 0.35 * t), h * (1 - t), 2.6 * t ** 0.45 + 0.5 * math.cos(s * 3.1) + (0.25 if i % 2 else 0)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            g.f.append(((a, a + nx + 1, a + nx + 2, a + 1), cols[(i * 3 + 1) % 4], MATTE))
    return g


def foam(w=14.0, seed=1):
    rnd = random.Random(seed)
    g = Geo()
    for i in range(14):
        x = rnd.uniform(-w / 2, w / 2)
        g += ellipsoid((x, rnd.uniform(-0.2, 0.5), rnd.uniform(1.5, 4.5)), (rnd.uniform(0.8, 1.8), rnd.uniform(0.5, 1.1), rnd.uniform(0.8, 1.6)), 8, 5, rgb("e6fffb"))
    return g


def cliffwall(w=26.0, h=20.0, seed=1):
    """Rock face behind a waterfall, faces +Z: standing blocks of rock with green on every ledge."""
    rnd = random.Random(seed)
    cols = (rgb("6e6a55"), rgb("8a8468"), rgb("5a594a"), rgb("9c926f"))
    g = Geo()
    n = max(5, int(w / 3.6))
    for i in range(n):
        x = -w / 2 + (i + 0.5) * w / n
        side = abs(x) / (w / 2)
        top = h * (0.80 + 0.26 * side + rnd.uniform(-0.08, 0.08))
        front = -1.6 + 2.6 * side ** 2 + rnd.uniform(-0.8, 0.8)
        y = -2.0
        while y < top - 0.5:
            hh = min(rnd.uniform(3.0, 6.0), top - y)
            c = cols[rnd.randrange(4)]
            front -= rnd.uniform(0.0, 0.5)
            b = rbox((x + rnd.uniform(-0.3, 0.3), y + hh / 2, front - 3.0), (w / n + rnd.uniform(0.2, 1.0), hh - 0.05, 6.0), 0.55, c, taper=0.92)
            g += b.rot(ry=rnd.uniform(-9, 9), pivot=(x, y, front - 3.0))
            y += hh
            if rnd.random() < 0.45 or y >= top - 0.5:
                g += ellipsoid((x, y - 0.05, front - 0.8), (w / n * 0.62, 0.55, 1.4), 8, 4, MOSS[rnd.randrange(3)])
                if rnd.random() < 0.5:
                    g += tube([(x + 0.5, y, front + 0.1), (x + 0.7, y - rnd.uniform(1.5, 3.5), front + 0.35)], 0.09, 3, MOSS[2], caps=False)
        if i % 2 == 0:
            g += bigleaf(i + seed, 2.6, 6).move(x, top - 0.2, front - 2.0)
    return g


# ------------------------------------------------------------------ far away
def mountain(r=80, h=60, seed=1, c=(rgb("1f6a55"), rgb("5fa06a"))):
    n = 16
    rings = []
    o = Vector((seed * 3.7, 0, seed))
    for k, (q, y) in enumerate(((1.0, -4), (0.78, h * 0.25), (0.55, h * 0.55), (0.34, h * 0.8), (0.14, h * 0.96), (0.0, h))):
        rg = []
        for i in range(n):
            a = 2 * math.pi * i / n
            f = 1 + 0.4 * mnoise.noise(Vector((math.sin(a) * 1.7, k * 0.4, math.cos(a) * 1.7)) + o)
            rg.append(V(math.sin(a) * r * q * f, y * (0.85 + 0.3 * f) if k > 1 else y, math.cos(a) * r * q * f))
        rings.append(rg)
    return PR.grad(loft(rings, c[0]), 0, c[0], h, c[1])


def far_temple(w=60, lh=8, layers=5):
    g = Geo()
    for k in range(layers):
        s = w - k * w * 0.16
        g += block((0, k * lh + lh / 2, 0), (s, lh, s), rgb("d8a95e") if k % 2 else rgb("c08f4c"))
        g += block((0, k * lh + lh - 0.7, 0), (s + 1.6, 1.4, s + 1.6), rgb("f0cf86"))
    g += block((0, layers * lh + 4, 0), (w * 0.2, 8, w * 0.2), STONE[2])
    g += ellipsoid((0, layers * lh + 11, 0), (3, 4, 3), 8, 6, FLAME, GLOW)
    return g


def parrot(c=rgb("ff3b30")):
    g = ellipsoid((0, 0, 0), (0.3, 0.3, 0.6), 8, 6, c)
    for x in (-1, 1):
        f = Geo()
        f.v = [V(x * 0.2, 0.08, 0.3), V(x * 0.2, 0.08, -0.25), V(x * 1.2, 0.5, -0.15), V(x * 1.2, 0.5, 0.25), V(x * 2.0, 0.2, -0.3)]
        f.f = [((0, 1, 2, 3), rgb("ffd21f"), MATTE), ((3, 2, 4), rgb("1f8bff"), MATTE)]
        g += f
    g += cone((0, 0.05, 0.55), (0, -0.1, 0.9), 0.14, 5, rgb("ffd21f"), MATTE)
    g += cone((0, 0, -0.5), (0, -0.1, -1.6), 0.22, 5, rgb("1f8bff"), MATTE)
    return g


def toucan_fan(seed=1):
    """Spectators: little jungle animals."""
    return PR.fan(PR.GAY[seed % 8], seed)
