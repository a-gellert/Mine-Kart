"""Scenery of the snowy mountain at dusk. Same rules as props.py: metres, y = 0 on the ground, sRGB colours."""
import math
import random

from mathutils import Vector, noise as mnoise

import props as PR
from geo import *  # noqa: F403

SNOW, SNOW2, SNOW_D = rgb("f4f7ff"), rgb("dfe8ff"), rgb("b7c4f4")
PINE, PINE2 = (rgb("0e3f4a"), rgb("1f7a5e")), (rgb("12354f"), rgb("2a6a7a"))
LOG, LOG2, TRIM = rgb("8a4a2a"), rgb("a9623a"), rgb("e7b56a")
WARM, WARM2 = rgb("ffa82a"), rgb("ffdc6a")
ICE, ICE2, ICE3 = rgb("7fd8ff"), rgb("3f8fe8"), rgb("b6f2ff")
BULBS = [rgb("ff4a5e"), rgb("ffc928"), rgb("43e06a"), rgb("3fb8ff"), rgb("ff72d0")]


def mul(c, k):
    return tuple(clamp(x * k) for x in c)


def bulb(p, r, c):
    """A tiny glowing lamp: an eight sided bead."""
    g = Geo()
    x, y, z = p
    g.v = [V(x, y + r, z), V(x + r, y, z), V(x, y, z + r), V(x - r, y, z), V(x, y, z - r), V(x, y - r, z)]
    f = []
    for i in range(4):
        a, b = 1 + i, 1 + (i + 1) % 4
        f += [(0, b, a), (5, a, b)]
    g.f = [(i, c, GLOW) for i in f]
    return g


def pine(h=9.0, seed=1, tiers=4, n=9, col=PINE):
    """Fir with snow on every tier."""
    rnd = random.Random(seed)
    g = tube([(0, -0.5, 0), (0, h * 0.3, 0)], 0.09 + h * 0.02, 5, rgb("5a3a2c"), caps=False)
    for i in range(tiers):
        t = i / tiers
        r = h * 0.30 * (1 - t * 0.68)
        y0 = h * (0.16 + 0.68 * t)
        y1 = y0 + h * (0.34 - 0.10 * t)
        lo = ring(0, y0, 0, r, r, n, i * 0.7)
        lo = [p + V(0, -h * 0.035 if j % 2 else h * 0.02, 0) if True else p for j, p in enumerate(lo)]
        lo = [V(p.x * (1.0 if j % 2 else 0.8), p.y, p.z * (1.0 if j % 2 else 0.8)) for j, p in enumerate(lo)]
        mid = [V(p.x * 0.62, y0 + (y1 - y0) * 0.36 + (0.03 * h if j % 2 == 0 else -0.01 * h), p.z * 0.62) for j, p in enumerate(lo)]
        top = [V(0, y1, 0)] * n
        a = loft([lo, mid], col[0])
        g += PR.grad(a, y0 - 0.3, col[0], y0 + (y1 - y0) * 0.4, col[1])
        g += loft([mid, top], SNOW if i % 2 == 0 else SNOW2)
    return g


def pine_far(h=10.0, seed=1):
    g = Geo()
    for i in range(3):
        r = h * 0.3 * (1 - i * 0.24)
        y0 = h * (0.08 + 0.26 * i)
        lo, mid = ring(0, y0, 0, r, r, 6), ring(0, y0 + h * 0.14, 0, r * 0.55, r * 0.55, 6)
        g += loft([lo, mid], PINE2[seed % 2])
        g += loft([mid, [V(0, y0 + h * 0.4, 0)] * 6], SNOW_D if i < 2 else SNOW)
    return g


def gable(w, d, y, rise, over, col, thick=0.45):
    """Roof with its ridge along Z, covered with thick snow."""
    g = Geo()
    hw, hd = w / 2 + over, d / 2 + over
    for x in (-1, 1):
        for y_, c, k in ((0.0, col, 0), (thick, SNOW, 1)):
            f = Geo()
            yy = y + y_
            f.v = [V(x * (hw - 0.08 * k), yy, -hd), V(0, yy + rise, -hd), V(0, yy + rise, hd), V(x * (hw - 0.08 * k), yy, hd)]
            f.f = [((0, 1, 2, 3) if x > 0 else (3, 2, 1, 0), c, MATTE)]
            g += f
        f = Geo()
        f.v = [V(x * hw, y, -hd), V(x * (hw - 0.08), y + thick, -hd), V(x * (hw - 0.08), y + thick, hd), V(x * hw, y, hd)]
        f.f = [((0, 1, 2, 3) if x < 0 else (3, 2, 1, 0), SNOW2, MATTE)]
        g += f
        for z in (-hd, hd):
            f = Geo()
            f.v = [V(x * hw, y, z), V(0, y + rise, z), V(0, y + rise + thick, z), V(x * (hw - 0.08), y + thick, z)]
            f.f = [((0, 1, 2, 3), SNOW2, MATTE)]
            g += f
    return g


def window(x, y, z, w=1.0, h=1.1):
    """Looks along +Z."""
    g = rbox((x, y, z), (w + 0.28, h + 0.28, 0.14), 0.0, TRIM)
    for dx in (-1, 1):
        for dy in (-1, 1):
            f = Geo()
            cx, cy = x + dx * w / 4, y + dy * h / 4
            f.v = [V(cx - w / 4 + 0.05, cy - h / 4 + 0.05, z + 0.09), V(cx + w / 4 - 0.05, cy - h / 4 + 0.05, z + 0.09),
                   V(cx + w / 4 - 0.05, cy + h / 4 - 0.05, z + 0.09), V(cx - w / 4 + 0.05, cy + h / 4 - 0.05, z + 0.09)]
            f.f = [((0, 1, 2, 3), WARM2 if dy > 0 else WARM, GLOW)]
            g += f
    g += rbox((x, y - h / 2 - 0.22, z + 0.12), (w + 0.5, 0.18, 0.3), 0.0, SNOW)
    return g


def house(seed=1, w=6.0, d=5.0, floors=1):
    """Wooden house, the front looks to +Z."""
    rnd = random.Random(seed)
    g = Geo()
    H = 3.0 * floors
    log = (LOG, LOG2, rgb("7a3b34"), rgb("6b4a6a"))[seed % 4]
    g += rbox((0, 0.0, 0), (w + 0.6, 1.2, d + 0.6), 0.0, rgb("7a7f9c"))
    n = int(H / 0.5)
    for i in range(n):
        g += rbox((0, 0.6 + i * 0.5 + 0.25, 0), (w + (0.25 if i % 2 else 0), 0.47, d + (0 if i % 2 else 0.25)), 0.0, log if i % 2 else mul(log, 1.14))
    top = 0.6 + H
    for z in (-d / 2, d / 2):  # gable ends
        f = Geo()
        f.v = [V(-w / 2, top, z), V(w / 2, top, z), V(0, top + w * 0.36, z)]
        f.f = [((0, 1, 2) if z > 0 else (2, 1, 0), mul(log, 1.05), MATTE)]
        g += f
    g += gable(w, d, top - 0.15, w * 0.40, 0.75, rgb("5a2f3a"))
    zf = d / 2 + 0.14
    g += rbox((0, 1.7, zf - 0.02), (1.25, 2.2, 0.16), 0.0, rgb("3f8a7a") if seed % 2 else rgb("a83a44"))
    g += bulb((0.34, 1.7, zf + 0.14), 0.09, WARM2)
    for x in (-w * 0.31, w * 0.31):
        for k in range(floors):
            g += window(x, 2.2 + k * 3.0, zf)
    g += window(0, top + w * 0.12, zf, 0.8, 0.8)
    for side in (-1, 1):  # windows on the side walls
        f = Geo()
        f += window(0, 2.2, 0, 1.1, 1.1)
        g += f.rot(ry=90 * side).move(side * (w / 2 + 0.14), 0, 0)
    cx = w * 0.26 * (1 if seed % 2 else -1)
    g += rbox((cx, top + w * 0.30, -d * 0.2), (0.75, 2.0, 0.75), 0.0, rgb("8a5a5a"))
    g += rbox((cx, top + w * 0.30 + 1.1, -d * 0.2), (0.95, 0.3, 0.95), 0.0, SNOW)
    for i in range(3):  # smoke
        g += ellipsoid((cx + 0.35 * i * i, top + w * 0.30 + 1.9 + i * 0.95, -d * 0.2), (0.4 + i * 0.2,) * 3, 7, 5, rgb("cfc4ea"))
    # lights under the eaves
    m = 11
    for i in range(m):
        x = -w / 2 - 0.6 + (w + 1.2) * i / (m - 1)
        g += bulb((x, top - 0.28 - 0.16 * math.sin(i * math.pi / 2.5) ** 2, d / 2 + 0.78), 0.11, BULBS[i % 5])
    return g


def chapel(seed=1):
    g = house(2, 6.5, 7.0, 1)
    g += rbox((0, 5.0, -1.0), (3.0, 10.0, 3.0), 0.0, rgb("6b4a6a"))
    g += window(0, 8.3, 0.57, 0.9, 1.3)
    g += lathe([(2.4, 10.0), (1.0, 13.0), (0.0, 16.0)], 4, SNOW2, phase=math.pi / 4).move(0, 0, -1.0)
    g += bulb((0, 16.3, -1.0), 0.35, WARM2)
    return g


def lamp(h=4.0):
    g = tube([(0, -0.3, 0), (0, h, 0)], 0.11, 5, rgb("2f3355"))
    g += tube([(0, h, 0), (0.7, h + 0.25, 0)], 0.07, 4, rgb("2f3355"), caps=False)
    g += rbox((0.75, h - 0.1, 0), (0.42, 0.55, 0.42), 0.0, WARM2)
    g.f[-6:] = [(i, c, GLOW) for i, c, _ in g.f[-6:]]
    g += lathe([(0.45, h + 0.18), (0.0, h + 0.55)], 4, SNOW, phase=math.pi / 4).move(0.75, 0, 0)
    return g


def lights_string(L=12.0, y=5.0, n=14, sag=0.8, seed=0):
    """Two poles and a string of coloured lamps along X."""
    g = Geo()
    for x in (-L / 2, L / 2):
        g += tube([(x, -0.3, 0), (x, y + 0.2, 0)], 0.09, 5, rgb("4a3a5a"))
        g += bulb((x, y + 0.4, 0), 0.18, WARM2)
    pts = [V(-L / 2 + L * i / n, y - sag * math.sin(math.pi * i / n), 0) for i in range(n + 1)]
    g += tube(pts, 0.022, 3, rgb("2a2a44"), caps=False)
    for i in range(1, n):
        g += bulb((pts[i].x, pts[i].y - 0.17, 0), 0.13, BULBS[(i + seed) % 5])
    return g


def light_arch(half=10.0, h=8.0, seed=0):
    """Arch of garlands over a road that runs along Z."""
    g = Geo()
    for x in (-1, 1):
        g += tube([(x * (half + 0.8), -0.5, 0), (x * (half + 0.8), h * 0.6, 0)], 0.32, 7, LOG)
        g += ellipsoid((x * (half + 0.8), h * 0.6 + 0.1, 0), (0.5, 0.35, 0.5), 7, 4, SNOW)
    pts = [V((half + 0.8) * math.cos(math.pi * i / 20), h * 0.6 + h * 0.52 * math.sin(math.pi * i / 20), 0) for i in range(21)]
    g += tube(pts, 0.34, 6, rgb("14584a"), caps=False)
    for i in range(1, 40):
        a = math.pi * i / 40
        g += bulb(((half + 0.8) * math.cos(a), h * 0.6 + h * 0.52 * math.sin(a) - 0.38, 0.28 if i % 2 else -0.28), 0.22, BULBS[(i + seed) % 5])
    return g


def snowbank(L=4.0, seed=1):
    """Barrier along Z: two lumps of snow and a marker stick with a lamp."""
    rnd = random.Random(seed)
    g = Geo()
    for i in range(2):
        z = -L / 2 + L * (i + 0.5) / 2
        e = ellipsoid((rnd.uniform(-0.1, 0.1), 0.2, z), (0.85, rnd.uniform(0.6, 0.85), L * 0.33), 7, 4, SNOW, lat0=-20)
        g += PR.grad(e, 0.0, SNOW_D, 0.85, SNOW)
    if seed % 2:
        g += tube([(-0.55, 0, 0), (-0.55, 1.45, 0)], 0.07, 4, rgb("e8364a"), caps=False)
        g += bulb((-0.55, 1.6, 0), 0.17, WARM)
    return g


def snowman(seed=1):
    """Spectator."""
    c = BULBS[seed % 5]
    g = ellipsoid((0, 0.36, 0), (0.46, 0.42, 0.46), 9, 6, SNOW2)
    g += ellipsoid((0, 0.92, 0), (0.34, 0.31, 0.34), 9, 6, SNOW)
    g += ellipsoid((0, 1.36, 0), (0.26, 0.25, 0.26), 9, 6, SNOW)
    g += cone((0, 1.35, 0.23), (0, 1.33, 0.58), 0.07, 5, rgb("ff8a1f"), MATTE)
    for x in (-1, 1):
        g += bulb((x * 0.09, 1.43, 0.25), 0.04, rgb("202540"))
        g += tube([(x * 0.28, 0.98, 0), (x * 0.72, 1.45 if seed % 2 else 0.9, 0.05)], 0.035, 3, rgb("6a4430"), caps=False)
    g += torus((0, 1.14, 0), 0.24, 0.09, 9, 4, c)
    g += lathe([(0.25, 1.53), (0.19, 1.83), (0.0, 1.86)], 8, c)
    g += ellipsoid((0, 1.9, 0), (0.08, 0.08, 0.08), 6, 4, SNOW)
    return g


def crystal(seed=1, c1=ICE, c2=ICE2, h=2.4, glow=True):
    rnd = random.Random(seed)
    g = Geo()
    for i in range(5):
        a = rnd.random() * 6.28
        L = h * (1.0 if i == 0 else rnd.uniform(0.35, 0.75))
        tilt = 0.0 if i == 0 else rnd.uniform(0.3, 0.8)
        base = V(math.sin(a) * 0.3 * (i > 0), 0, math.cos(a) * 0.3 * (i > 0))
        d = V(math.sin(a) * tilt, 1.0, math.cos(a) * tilt).normalized()
        r = L * 0.14
        tip = base + d * L
        g += tube([tuple(base - d * 0.3), tuple(base + d * L * 0.72)], [r, r * 0.9], 6, c2, GLOW if glow else MATTE, caps=False)
        g += cone(tuple(base + d * L * 0.72), tuple(tip), r * 0.9, 6, c1, GLOW if glow else MATTE)
    return g


def cave(samples, seed=1):
    """An ice cave built along the road. samples: [(x, y, z, rx, rz, half)] — the road centre, its right vector, half width."""
    rnd = random.Random(seed)
    N = 13

    def rings(grow, rise, rough):
        out = []
        for k, (x, y, z, rx, rz, half) in enumerate(samples):
            rg = []
            for i in range(N):
                a = math.pi * i / (N - 1)
                q = 1 + rough * mnoise.noise(Vector((k * 0.55, i * 0.8, seed)))
                u = -math.cos(a) * (half + grow) * q
                v = math.sin(a) ** 0.62 * (rise) * q - (1.2 if i in (0, N - 1) else 0)
                rg.append(V(x + rx * u, y + v, z + rz * u))
            out.append(rg)
        return out
    inner, outer = rings(0.0, 10.5, 0.13), rings(5.5, 16.0, 0.22)
    g = Geo()

    def skin(a, b, flip, col, lit=0.0):
        base = len(g.v)
        for p in a + b:
            g.v.append(p)
        for i in range(N - 1):
            q = (base + i, base + i + 1, base + N + i + 1, base + N + i)
            on = 1 <= i <= N - 3 and rnd.random() < lit  # veins of light in the ice
            g.f.append((tuple(reversed(q)) if flip else q, ICE2 if on else col(i), GLOW if on else MATTE))

    def facing(rg, want_in):
        """True when the quads made from these rings must be turned over."""
        a, b = rg[0], rg[1]
        m = N // 2
        nrm = (a[m + 1] - a[m]).cross(b[m + 1] - a[m])
        return (nrm.y < 0) != want_in
    fi, fo = facing(inner, True), facing(outer, False)
    for k in range(len(samples) - 1):
        skin(inner[k], inner[k + 1], fi, lambda i: (ICE3, rgb("8aa8f8"), ICE, rgb("b59cf5"))[(i + k * 3 + rnd.randrange(2)) % 4], 0.10)
        skin(outer[k], outer[k + 1], fo, lambda i: SNOW if 2 <= i <= N - 4 else rgb("8d93c8"))
    for k, flip in ((0, False), (len(samples) - 1, True)):
        a, b = inner[k], outer[k]
        # the front faces look out of the cave
        fwd = V(samples[1][0] - samples[0][0], 0, samples[1][2] - samples[0][2])
        want = -fwd if k == 0 else fwd
        m = N // 2
        nrm = (a[m + 1] - a[m]).cross(b[m + 1] - a[m])
        skin(a, b, nrm.dot(want) < 0, lambda i: ICE3 if i % 2 else SNOW2)
    # icicles on the two mouths and inside
    for k in list(range(0, len(samples), 2)) + [len(samples) - 1]:
        end = k in (0, len(samples) - 1)
        for i in range(3, N - 3, 1 if end else 3):
            p = inner[k][i]
            L = rnd.uniform(0.6, 1.8 if end else 1.3)
            g += cone(tuple(p + V(0, 0.1, 0)), tuple(p + V(0, -L, 0)), L * 0.16, 4, ICE3 if rnd.random() < 0.6 else SNOW, GLOW if not end and rnd.random() < 0.4 else MATTE)
    return g


def pylon(h=16.0):
    g = Geo()
    for x in (-1, 1):
        for z in (-1, 1):
            g += tube([(x * 1.6, -1, z * 1.6), (x * 0.5, h, z * 0.5)], 0.22, 5, rgb("4a5488"), caps=False)
    for y in (h * 0.3, h * 0.62):
        k = 1.6 - 1.1 * y / h
        for a, b in (((-k, -k), (k, -k)), ((k, -k), (k, k)), ((k, k), (-k, k)), ((-k, k), (-k, -k))):
            g += tube([(a[0], y, a[1]), (b[0], y, b[1])], 0.1, 4, rgb("4a5488"), caps=False)
    g += rbox((0, h + 0.3, 0), (4.4, 0.6, 1.2), 0.0, rgb("e8485a"))
    g += rbox((0, h + 0.7, 0), (4.5, 0.25, 1.3), 0.0, SNOW)
    g += bulb((0, h + 1.2, 0), 0.3, rgb("ff5a5a"))
    return g


def cabin(c=rgb("ff4a5e")):
    """Hangs from the cable: the cable is at y = 0."""
    g = tube([(0, 0, 0), (0, -1.4, 0)], 0.09, 5, rgb("303858"))
    g += rbox((0, -2.6, 0), (2.3, 2.3, 2.8), 0.3, c)
    g += rbox((0, -1.35, 0), (2.5, 0.25, 3.0), 0.0, SNOW)
    for side in (-1, 1):
        for zz in (-0.62, 0.62):
            f = window(0, 0, 0, 0.85, 0.9)
            g += f.rot(ry=90 * side).move(side * 1.17, -2.35, zz)
        g += window(0, 0, 0, 1.5, 0.9).rot(ry=0 if side > 0 else 180).move(0, -2.35, side * 1.43)
    return g


def peak(r=90, h=90, seed=1, col=(rgb("7470b4"), rgb("928cc8"))):
    """A sharp mountain with a jagged snow cap."""
    n = 22
    rings = []
    o = Vector((seed * 3.1, 0, seed * 1.3))
    for k, (q, y) in enumerate(((1.0, -4), (0.72, 0.24), (0.5, 0.45), (0.33, 0.64), (0.18, 0.82), (0.06, 0.95), (0.0, 1.0))):
        rg = []
        for i in range(n):
            a = 2 * math.pi * i / n
            f = 1 + 0.45 * mnoise.noise(Vector((math.sin(a) * 2.2, k * 0.45, math.cos(a) * 2.2)) + o) + (0.12 if i % 2 else -0.08)
            yy = y if k == 0 else h * y * (0.93 + 0.14 * f)
            rg.append(V(math.sin(a) * r * q * f, yy, math.cos(a) * r * q * f))
        rings.append(rg)
    g = loft(rings, col[0])
    out = []
    for idx, _, k in g.f:
        p = g.fc(idx)
        a = math.atan2(p.x, p.z)
        line = h * (0.34 + 0.10 * math.sin(a * 7 + seed) + 0.07 * math.sin(a * 13))
        c = SNOW if p.y > line else col[1] if p.y > h * 0.25 else col[0]
        out.append((idx, c, k))
    g.f = out
    return g


def ski_tower(h=14.0):
    """Start hill of the ski jump beside the road: slope down towards +Z."""
    g = Geo()
    for z, y in ((-12, h), (-6, h * 0.62), (0, h * 0.34), (6, h * 0.2)):
        for x in (-2.2, 2.2):
            g += tube([(x, -2, z), (x, y, z)], 0.28, 6, LOG, caps=False)
    pts = [(-15, h * 1.12), (-12, h), (-6, h * 0.62), (0, h * 0.34), (6, h * 0.2), (10, h * 0.25)]
    for (z0, y0), (z1, y1) in zip(pts, pts[1:]):
        f = Geo()
        f.v = [V(-2.6, y0 + 0.3, z0), V(2.6, y0 + 0.3, z0), V(2.6, y1 + 0.3, z1), V(-2.6, y1 + 0.3, z1)]
        f.f = [((3, 2, 1, 0), SNOW, MATTE)]
        g += f
        for x in (-2.7, 2.7):
            g += tube([(x, y0 + 0.2, z0), (x, y1 + 0.2, z1)], 0.3, 5, rgb("e8485a"), caps=False)
            g += bulb((x, y1 + 0.75, z1), 0.3, WARM)
    for i, x in enumerate((-2.7, 2.7)):
        g += tube([(x, h * 1.12, -15), (x, h * 1.12 + 3, -15)], 0.12, 5, TRIM)
        f = Geo()
        f.v = [V(x, h * 1.12 + 3, -15), V(x, h * 1.12 + 2, -15), V(x + 1.8, h * 1.12 + 2.5, -15)]
        f.f = [((0, 1, 2), BULBS[i * 3], MATTE)]
        g += f
    return g


def fir_lit(h=11.0, seed=1):
    """The festive tree with lamps."""
    g = pine(h, seed, 5, 11)
    for i in range(46):
        t = i / 46
        a = i * 2.4
        r = h * 0.29 * (1 - t * 0.82) + 0.12
        g += bulb((math.sin(a) * r, h * (0.17 + 0.76 * t), math.cos(a) * r), 0.17, BULBS[i % 5])
    g += bulb((0, h * 1.02, 0), 0.55, WARM2)
    return g


def logpile(seed=1):
    g = Geo()
    for i, (x, y) in enumerate(((-0.7, 0.3), (0, 0.3), (0.7, 0.3), (-0.35, 0.9), (0.35, 0.9), (0, 1.5))):
        g += tube([(x, y, -1.2), (x, y, 1.2)], 0.33, 7, LOG if i % 2 else LOG2)
    g += ellipsoid((0, 1.85, 0), (0.6, 0.25, 1.25), 8, 4, SNOW)
    return g


def rock_snow(seed=1):
    g = PR.rock(1.0, seed, (rgb("4a4a7a"), rgb("8a86b8")))
    g.f = [(i, SNOW if g.fc(i).y > 0.78 else c, k) for i, c, k in g.f]
    return g


def flag(c, h=6.0):
    g = tube([(0, -0.3, 0), (0, h, 0)], 0.1, 5, rgb("2f3355"))
    f = Geo()
    f.v = [V(0, h, 0), V(0, h - 1.4, 0), V(1.8, h - 0.7, 0)]
    f.f = [((0, 1, 2), c, MATTE), ((2, 1, 0), c, MATTE)]
    g += f
    g += bulb((0, h + 0.2, 0), 0.22, WARM2)
    return g
