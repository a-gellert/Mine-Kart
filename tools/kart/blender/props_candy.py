"""Scenery of the sweet valley. Same rules as props.py: metres, y = 0 on the ground, sRGB colours."""
import math
import random

from mathutils import Vector

import props as PR
from geo import *  # noqa: F403

PINK, HOT, MINT, LILAC = rgb("ff8fc4"), rgb("ff3f8e"), rgb("66e3b4"), rgb("b58cff")
SKY, LEMON, ORANGE, CHERRY = rgb("5cc8ff"), rgb("ffd93a"), rgb("ff9a2a"), rgb("e8123c")
WHITE_, CREAM = rgb("fff8f0"), rgb("fff0cf")
CHOC, CHOC2 = rgb("5b2d12"), rgb("8a4a22")
SPONGE, WAFER, WAFER2 = rgb("f4bc62"), rgb("e6a144"), rgb("b86f24")
CANDY = [HOT, SKY, LEMON, MINT, LILAC, ORANGE]


def mul(c, k):
    return tuple(clamp(x * k) for x in c)


def disc(cy, R, thick, c1, c2, turns=2.0, arms=3, ns=30, nr=5, y_is_up=True):
    """A flat round candy in the XY plane with a two-colour swirl, both sides."""
    g = Geo()
    for side in (1, -1):
        base = len(g.v)
        for i in range(nr + 1):
            q = i / nr
            for j in range(ns):
                a = 2 * math.pi * j / ns + q * turns * side
                r = R * q
                g.v.append(V(math.sin(a) * r, cy + math.cos(a) * r, side * thick * (1 - 0.7 * q ** 4)))
        for i in range(nr):
            for j in range(ns):
                a, b = base + i * ns + j, base + i * ns + (j + 1) % ns
                col = c1 if int(j * arms * 2 / ns) % 2 == 0 else c2
                q = (a, b, b + ns, a + ns)
                g.f.append((q if side > 0 else tuple(reversed(q)), col, MATTE))
    rim = [V(math.sin(2 * math.pi * j / ns) * R, cy + math.cos(2 * math.pi * j / ns) * R, 0) for j in range(ns + 1)]
    g += tube(rim, thick * 0.75, 6, c1, caps=False)
    return g


def lollipop(h=7.0, R=2.2, c1=HOT, c2=WHITE_):
    g = tube([(0, -0.5, 0), (0, h - R * 0.8, 0)], 0.22, 8, WHITE_)
    g += disc(h, R, 0.45, c1, c2, 2.6, 3, 24, 4)
    g += torus((0, h - R - 0.25, 0), 0.3, 0.16, 10, 5, c1)
    return g


def candy_cane(h=7.0, r=0.42, c1=CHERRY, c2=WHITE_, segs=26):
    """Stick with a hook towards +X, striped."""
    pts = []
    hook = 1.25
    straight = h - hook
    n = int(segs * 0.6)
    for i in range(n):
        pts.append(V(0, -0.4 + (straight + 0.4) * i / n, 0))
    m = segs - n
    for i in range(m + 1):
        a = math.pi * i / m
        pts.append(V(hook - hook * math.cos(a), straight + hook * math.sin(a), 0))
    g = tube(pts, r, 8, c1, caps=True)
    # twisted stripes: colour by the ring number and the place around it
    n_ = 8
    g.f = [(idx, c1 if ((min(idx) // n_) + int((min(i % n_ for i in idx)) / 2)) % 4 < 2 else c2, k) for idx, _, k in g.f]
    return g


def frosting_rim(y, R, col, n=20, drip=0.6):
    """Icing that runs over an edge."""
    lo = [p + V(0, -drip * (1.0 if i % 4 == 1 else 0.55 if i % 4 in (0, 2) else 0.12), 0) for i, p in enumerate(ring(0, y, 0, R * 1.04, R * 1.04, n))]
    return loft([lo, ring(0, y + 0.1, 0, R * 1.05, R * 1.05, n), ring(0, y + 0.42, 0, R * 0.9, R * 0.9, n)], col, cap1=True)


def cherry(r=0.6):
    g = ellipsoid((0, r * 0.85, 0), (r, r * 0.92, r), 10, 7, CHERRY)
    g += tube([(0, r * 1.6, 0), (r * 0.3, r * 2.4, 0), (r * 0.75, r * 2.75, 0)], r * 0.1, 4, rgb("3f8c2a"), caps=False)
    g += ellipsoid((-r * 0.35, r * 1.25, r * 0.55), (r * 0.18, r * 0.22, r * 0.14), 6, 4, WHITE_)
    return g


def cream_puff(r=1.0, c=WHITE_):
    """A swirl of whipped cream."""
    n = 10
    rings = []
    for i, (q, y) in enumerate(((1.0, 0), (1.08, 0.3), (0.72, 0.55), (0.78, 0.78), (0.45, 1.05), (0.46, 1.25), (0.12, 1.6), (0.0, 1.75))):
        rings.append([p * 1 for p in ring(0, y * r, 0, q * r * 1.0, q * r * 1.0, n, i * 0.35)])
        rings[-1] = [V(p.x * (1.0 + 0.16 * (j % 2)), p.y, p.z * (1.0 + 0.16 * (j % 2))) for j, p in enumerate(rings[-1])]
    return PR.grad(loft(rings, c), 0, mul(c, 0.9), r * 1.7, c)


def cake(R=4.0, tiers=2, cols=(PINK, CREAM, LILAC), candles=False, seed=1):
    g = lathe([(R * 1.18, -0.6), (R * 1.2, 0.25), (R * 1.05, 0.4)], 20, WHITE_)
    y = 0.3
    for k in range(tiers):
        r = R * (1 - k * 0.3)
        h = R * 0.55
        g += lathe([(r, y), (r, y + h)], 20, SPONGE)
        g += lathe([(r * 1.015, y + h * 0.38), (r * 1.015, y + h * 0.54)], 20, cols[(k + 1) % len(cols)])
        g += frosting_rim(y + h, r, cols[k % len(cols)], 20, h * 0.42)
        y += h + 0.4
        n = 7 if k == 0 else 5
        if k < tiers - 1:
            for i in range(n):
                a = 2 * math.pi * i / n
                g += cream_puff(R * 0.1).move(math.sin(a) * r * 0.82, y - 0.05, math.cos(a) * r * 0.82)
        else:
            g += cream_puff(R * 0.22).move(0, y - 0.05, 0)
            g += cherry(R * 0.16).move(0, y + R * 0.32, 0)
            for i in range(n):
                a = 2 * math.pi * i / n + 0.4
                if candles:
                    c = CANDY[i % 6]
                    g += tube([(math.sin(a) * r * 0.7, y - 0.1, math.cos(a) * r * 0.7), (math.sin(a) * r * 0.7, y + R * 0.35, math.cos(a) * r * 0.7)], R * 0.04, 6, c)
                    g += cone((math.sin(a) * r * 0.7, y + R * 0.38, math.cos(a) * r * 0.7), (math.sin(a) * r * 0.7, y + R * 0.55, math.cos(a) * r * 0.7), R * 0.05, 6, rgb("ffb020"), GLOW)
                else:
                    g += cherry(R * 0.09).move(math.sin(a) * r * 0.72, y - 0.05, math.cos(a) * r * 0.72)
    return g


def cupcake(r=1.4, c=PINK, c2=SKY, seed=1):
    n = 18
    cup = loft([ring(0, -0.2, 0, r * 0.72, r * 0.72, n), ring(0, r * 0.95, 0, r, r, n)], c2, cap0=True)
    cup.f = [(i, c2 if j % 2 else mul(c2, 0.78), k) for j, (i, _, k) in enumerate(cup.f)]
    g = cup
    g += frosting_rim(r * 0.95, r * 1.02, c, 16, r * 0.25)
    g += cream_puff(r * 0.82, c).move(0, r * 1.25, 0)
    g += cherry(r * 0.3).move(0, r * 2.55, 0)
    return g


def gumdrop(r=0.8, c=HOT):
    g = lathe([(r * 0.95, -0.2), (r, r * 0.3), (r * 0.74, r * 1.05), (0.0, r * 1.36)], 7, c)
    return PR.grad(g, 0, mul(c, 0.82), r * 1.4, tuple(lerp(a, 1.0, 0.45) for a in c))


def jelly_hill(r=5.0, h=4.0, c=LILAC):
    g = lathe([(r, -0.8), (r * 0.97, h * 0.3), (r * 0.82, h * 0.68), (r * 0.52, h * 0.92), (r * 0.2, h * 1.0), (0, h * 1.02)], 16, c)
    PR.grad(g, 0, mul(c, 0.7), h, tuple(lerp(a, 1.0, 0.35) for a in c))
    g += ellipsoid((-r * 0.4, h * 0.82, r * 0.35), (r * 0.2, h * 0.09, r * 0.12), 8, 5, WHITE_)
    return g


def marshmallow(L=3.4, c=PINK, seed=1):
    """Barrier along Z: two fat marshmallows."""
    g = Geo()
    for i, col in enumerate((c, WHITE_)):
        z = -L / 2 + L * (i + 0.5) / 2
        m = lathe([(0.58, -0.25), (0.72, 0.05), (0.72, 0.8), (0.55, 1.02), (0.0, 1.06)], 9, col, sz=1.12)
        g += PR.grad(m, 0, mul(col, 0.86), 1.0, col).move(0, 0, z)
    return g


def gumrow(L=3.4, seed=1):
    g = Geo()
    for i in range(2):
        g += gumdrop(0.72, CANDY[(seed + i * 3) % 6]).move(0, 0, -L / 2 + L * (i + 0.5) / 2)
    return g


def cotton_tree(h=7.0, c=PINK, seed=1):
    rnd = random.Random(seed)
    g = tube([(0, -0.5, 0), (0.2, h * 0.5, 0), (0, h * 0.75, 0)], [0.34, 0.24, 0.2], 6, CREAM)
    balls = [(0, h * 0.95, 0, h * 0.27)]
    for i in range(5):
        a = i * 1.256 + rnd.random()
        balls.append((math.sin(a) * h * 0.22, h * rnd.uniform(0.82, 1.02), math.cos(a) * h * 0.22, h * rnd.uniform(0.14, 0.19)))
    b = PR.blob(balls, h * 0.11, c)
    PR.grad(b, h * 0.68, mul(c, 0.82), h * 1.2, tuple(lerp(a, 1.0, 0.55) for a in c))
    return g + b


def wafer_stick(h=5.0, c=CHOC):
    g = tube([(0, -0.3, 0), (0, h, 0)], 0.36, 9, WAFER)
    g.f = [(i, WAFER if int(g.fc(i).y * 1.6 + math.atan2(g.fc(i).x, g.fc(i).z)) % 2 else WAFER2, k) for i, _, k in g.f]
    g += lathe([(0.4, h - 0.9), (0.42, h + 0.1), (0.2, h + 0.35), (0, h + 0.38)], 9, c)
    return g


def choc_bar(seed=1):
    """Broken chocolate slabs stuck into the ground."""
    g = Geo()
    for i in range(3):
        for j in range(4):
            if i == 2 and j > 1:
                continue
            g += rbox((i * 1.05 - 1.05, j * 1.05 + 0.2, 0), (0.98, 0.98, 0.55), 0.18, CHOC2 if (i + j) % 5 == 0 else CHOC)
    return g.rot(rz=9).rot(rx=-8)


def cookie_prop(r=2.0, seed=1):
    rnd = random.Random(seed)
    g = lathe([(0, -0.3), (r * 0.9, -0.3), (r, 0), (r * 0.92, 0.32), (0, 0.4)], 16, rgb("e0a054")).rot(rx=90)
    for i in range(9):
        a, q = rnd.random() * 6.28, math.sqrt(rnd.random()) * r * 0.75
        for z in (-0.4, 0.3):
            g += ellipsoid((math.cos(a) * q, math.sin(a) * q, z), (r * 0.12, r * 0.12, r * 0.07), 7, 4, CHOC)
    return g.move(0, r * 0.82, 0)


def doughnut_arch(half=11.0, tube_r=2.1, icing=HOT, seed=1):
    """Half of a giant doughnut over the road, which runs along Z."""
    rnd = random.Random(seed)
    R = half + tube_r
    n, m = 22, 10
    dough = rgb("e59c45")
    rings = []
    for i in range(n + 1):
        a = math.radians(-8 + 196 * i / n)
        c = V(math.cos(a) * R, math.sin(a) * R, 0)
        out = V(math.cos(a), math.sin(a), 0)
        rings.append([c + out * (math.cos(2 * math.pi * j / m) * tube_r) + V(0, 0, math.sin(2 * math.pi * j / m) * tube_r) for j in range(m)])
    g = loft(rings, dough, flip=False)
    col = []
    for idx, _, k in g.f:
        p = g.fc(idx)
        a = math.atan2(p.y, p.x)
        d = math.hypot(p.x, p.y) - R  # >0: the outer side
        iced = d > -tube_r * (0.12 + 0.3 * (0.5 + 0.5 * math.sin(a * 23)))
        col.append((idx, icing if iced else dough, k))
    g.f = col
    for i in range(46):
        a = math.radians(rnd.uniform(2, 178))
        phi = rnd.uniform(-1.5, 1.5)
        out = V(math.cos(a), math.sin(a), 0)
        nrm = out * math.cos(phi) + V(0, 0, math.sin(phi))
        p = out * R + nrm * (tube_r + 0.07)
        t = nrm.cross(V(math.cos(a * 7 + i), math.sin(i), math.cos(i * 3))).normalized()
        g += tube([tuple(p - t * 0.5), tuple(p + t * 0.5)], 0.17, 3, (WHITE_, LEMON, SKY, MINT)[i % 4])
    return g


def gummy_bear(c=HOT, seed=1, up=True):
    """Spectator: a glossy jelly bear."""
    light = tuple(lerp(a, 1.0, 0.35) for a in c)
    g = ellipsoid((0, 0.55, 0), (0.42, 0.52, 0.36), 9, 7, c)
    g += ellipsoid((0, 1.28, 0), (0.37, 0.34, 0.33), 9, 6, c)
    g += ellipsoid((0, 1.2, 0.3), (0.17, 0.12, 0.1), 7, 4, light)
    for x in (-1, 1):
        g += ellipsoid((x * 0.27, 1.58, 0), (0.13, 0.13, 0.09), 7, 4, c)
        g += ellipsoid((x * 0.13, 1.36, 0.3), (0.05, 0.07, 0.04), 5, 3, CHOC)
        g += tube([(x * 0.33, 0.75, 0.05), (x * 0.62, 1.15 if up else 0.55, 0.1)], [0.13, 0.11], 6, c)
        g += ellipsoid((x * 0.25, 0.1, 0.12), (0.17, 0.13, 0.24), 7, 4, c)
    return PR.grad(g, 0, mul(c, 0.82), 1.6, light)


def strawberry(r=1.0, seed=1):
    rnd = random.Random(seed)
    g = lathe([(0, 0), (r * 0.5, r * 0.3), (r * 0.95, r * 1.2), (r * 0.85, r * 1.75), (0, r * 2.05)], 10, CHERRY)
    for i in range(8):
        a, t = rnd.random() * 6.28, rnd.uniform(0.3, 0.85)
        q = r * (0.45 + 0.55 * t) * 0.99
        g += ellipsoid((math.sin(a) * q, t * r * 1.8, math.cos(a) * q), (r * 0.06, r * 0.09, r * 0.06), 5, 3, LEMON)
    for i in range(6):
        a = i * math.pi / 3
        g += cone((0, r * 2.02, 0), (math.sin(a) * r * 0.85, r * 1.85, math.cos(a) * r * 0.85), r * 0.22, 4, rgb("3fae34"), MATTE)
    return g


def castle_cake(seed=1):
    """The castle on the horizon."""
    g = cake(34, 3, (PINK, CREAM, MINT), False, 2)
    y = 34 * 0.55 * 3 + 1.0
    towers = [(0, 0, 8.0, 36, y - 1)]
    for i in range(5):
        a = i * 1.256
        towers.append((math.sin(a) * 23, math.cos(a) * 23, 4.6, 34, 34 * 0.55 * 1 + 0.7))
    for i, (x, z, r, h, y0) in enumerate(towers):
        g += lathe([(r, y0), (r * 0.9, y0 + h)], 12, CREAM if i % 2 else WHITE_).move(x, 0, z)
        g += frosting_rim(y0 + h, r * 1.05, CANDY[i % 6], 12, 2.5).move(x, 0, z)
        g += lathe([(r * 1.2, y0 + h), (r * 0.55, y0 + h + r * 1.5), (0, y0 + h + r * 3.0)], 12, CANDY[(i + 1) % 6]).move(x, 0, z)
        g += cherry(r * 0.3).move(x, y0 + h + r * 2.8, z)
        for k in range(3):
            a = k * 2.1
            g += ellipsoid((x + math.sin(a) * r * 0.95, y0 + h * 0.6, z + math.cos(a) * r * 0.95), (1.4, 2.2, 1.4), 7, 5, rgb("ffb428"), GLOW)
    return g


def icecream_peak(r=60, h=55, c=PINK, seed=1):
    """A far mountain of ice cream."""
    n = 30
    rings = []
    for k, (q, y) in enumerate(((1.0, -4), (0.8, h * 0.35), (0.62, h * 0.55), (0.5, h * 0.75), (0.3, h * 0.92), (0.1, h * 1.0), (0, h * 1.02))):
        rings.append([V(math.sin(2 * math.pi * i / n) * r * q * (1 + 0.14 * math.sin(i * 2.3 + seed + k)), y, math.cos(2 * math.pi * i / n) * r * q * (1 + 0.14 * math.cos(i * 1.7 + k))) for i in range(n)])
    g = loft(rings, c)
    out = []
    for idx, _, k in g.f:
        p = g.fc(idx)
        a = math.atan2(p.x, p.z)
        top = p.y > h * (0.55 + 0.12 * math.sin(a * 5 + seed))
        out.append((idx, WHITE_ if top else c, k))
    g.f = out
    g += cherry(r * 0.11).move(0, h * 0.99, 0)
    return g


def chimney_waffle(s=1.0):
    g = Geo()
    for i in range(3):
        g += rbox((0, 0.55 + i * 0.9, 0), (1.3, 0.85, 1.3), 0.14, WAFER if i % 2 else SPONGE)
    g += cream_puff(0.8, PINK).move(0, 3.0, 0)
    return g
