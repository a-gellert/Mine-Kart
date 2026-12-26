"""Karts. A kart looks along +Z, its right side is -X, the wheels stand on y = 0.

Every vertex carries what moves it: uv0 = (part, pivot x), uv1 = (pivot y, pivot z), see art/materials/kart.vp.
Parts: 0 still, 1 head, 2 left arm, 3 steering wheel (karts) or right arm (drivers: 6), 4 springy, 5 tail.
Wheels and upgrades are shared models (kits): the game hangs them on the mount points of the kart.
Paint: PAINT takes the first colour of the player, LIGHT the second one, DARK the first one darkened.
"""
import math

import numpy as np
from geo import *  # noqa: F403
import geo as G

INK = rgb("20242f")
RUB = rgb("2b2e38")
STEEL = rgb("d5dbe6")
GOLD = rgb("ffc53a")
SEAT = rgb("3a3f52")
LAMP = (1.0, 0.97, 0.80)
RLAMP = (1.0, 0.16, 0.12)
W1 = (1.0, 1.0, 1.0)


def hull(sec, n=16, color=W1, code=PAINT, p=2.8, cap=True):
    """Soft body: super-ellipses (z, half width, centre y, half height[, power]) from back to front."""
    n *= FINE
    rings = []
    for q in sec:
        z, hw, yc, hh = q[:4]
        e = 2.0 / (q[4] if len(q) > 4 else p)
        r = []
        for j in range(n):
            a = 2 * math.pi * (j + 0.5) / n
            c, s = math.cos(a), math.sin(a)
            r.append(V(hw * math.copysign(abs(c) ** e, c), yc + hh * math.copysign(abs(s) ** e, s), z))
        rings.append(r)
    return loft(rings, color, code, cap0=cap, cap1=cap).oriented()


def smooth_sec(keys, n=12):
    """More sections between the key ones (Catmull-Rom)."""
    k = [tuple(q) + ((2.8,) if len(q) == 4 else ()) for q in keys]
    out = []
    for i in range(len(k) - 1):
        a, b, c, d = k[max(i - 1, 0)], k[i], k[i + 1], k[min(i + 2, len(k) - 1)]
        m = max(1, round(n * abs(c[0] - b[0]) / abs(k[-1][0] - k[0][0])))
        for j in range(m):
            t = j / m
            out.append(tuple(0.5 * (2 * q1 + (q2 - q0) * t + (2 * q0 - 5 * q1 + 4 * q2 - q3) * t * t + (3 * q1 - q0 - 3 * q2 + q3) * t ** 3) for q0, q1, q2, q3 in zip(a, b, c, d)))
    out.append(k[-1])
    return out


def fender(x, z, r, w, a0=-10, a1=190, th=0.05, color=W1, code=PAINT, n=9, y=None):
    """Arched guard over a wheel standing at z with radius r."""
    y = r if y is None else y
    n, m = n * FINE, 8 * FINE
    rings = []
    for i in range(n + 1):
        a = math.radians(lerp(a0, a1, i / n))
        edge = min(i, n - i) / n
        k = 0.72 + 0.28 * min(1, edge * 4)
        ring_ = []
        for j in range(m):
            b = 2 * math.pi * (j + 0.5) / m
            dx = w / 2 * k * math.copysign(abs(math.cos(b)) ** 0.7, math.cos(b))
            dr = th * math.sin(b) + (0.05 * (1 - (dx / (w / 2)) ** 2))
            R = r + 0.07 + dr
            ring_.append(V(x + dx, y + math.sin(a) * R, z + math.cos(a) * R))
        rings.append(ring_)
    return loft(rings, color, code, cap0=True, cap1=True).oriented()


def pipe(pts, r, color=STEEL, code=METAL, n=8, mouth=True):
    g = tube(pts, r, n, color, code)
    if mouth:
        a, b = Vector(pts[-2]), Vector(pts[-1])
        d = (b - a).normalized()
        r1 = r if not isinstance(r, (list, tuple)) else r[-1]
        g += tube([b - d * 0.01, b + d * 0.035], [r1 * 1.22, r1 * 1.22], n, color, code)
        g += tube([b + d * 0.02, b + d * 0.040], [r1 * 0.85, r1 * 0.85], n, INK, MATTE)
    return g


def lamp(x, y, z, r=0.085, color=LAMP):
    g = ellipsoid((x, y, z), (r * 1.25, r * 1.25, r * 0.8), 10, 6, STEEL, METAL)
    g += ellipsoid((x, y, z + r * 0.42), (r, r, r * 0.62), 10, 6, color, GLOW)
    return g


def back_lamp(x, y, z, sx=0.09, sy=0.05):
    return ellipsoid((x, y, z), (sx, sy, 0.035), 8, 5, RLAMP, GLOW)


def star_disc(c, r, color=W1, code=METAL, n=5, d=0.02, axis=1):
    g = Geo()
    for z in (0, 1):
        for i in range(n * 2):
            a = math.pi * i / n
            q = r if i % 2 == 0 else r * 0.5
            g.v.append(V(axis * d * z, math.cos(a) * q, math.sin(a) * q) + Vector(c))
    m = n * 2
    g.f.append((tuple(range(m, 2 * m)), color, code))
    for i in range(m):
        g.f.append(((i, (i + 1) % m, m + (i + 1) % m, m + i), color, code))
    return g


# ------------------------------------------------------------------- wheels
def knob(x, y, hx, h, hz):
    """Five faces without a bottom."""
    g = Geo()
    for yy, k in ((y, 1.0), (y + h, 0.72)):
        g.v += [V(x - hx * k, yy, -hz * k), V(x - hx * k, yy, hz * k), V(x + hx * k, yy, hz * k), V(x + hx * k, yy, -hz * k)]
    g.f = [(q, RUB, SKIN) for q in ((4, 5, 6, 7), (1, 0, 4, 5)[::1], (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4))]
    g.f[1] = ((0, 1, 5, 4), RUB, SKIN)
    g.f[2] = ((1, 2, 6, 5), RUB, SKIN)
    g.f[3] = ((2, 3, 7, 6), RUB, SKIN)
    return g


def wheel(r, w, stage=0, side=1, fat=1.0):
    """Around the X axis at the origin; side = +1: the outer face looks to +X."""
    rim_c, rim_k = ((W1, LIGHT), (STEEL, METAL), (GOLD, METAL))[stage]
    n = 15 * FINE
    prof = [(0.62, -0.50), (0.88, -0.50), (1.0, -0.26), (1.0, 0.26), (0.88, 0.50), (0.62, 0.50)]
    g = Geo()
    rings = []
    for q, x in prof:
        rings.append([V(x * w, math.cos(2 * math.pi * i / n) * r * q, math.sin(2 * math.pi * i / n) * r * q) for i in range(n)])
    tyre = loft(rings, RUB, SKIN).oriented()
    # tread: knobs, more of them on better tyres
    knobs = (0, 7, 8)[stage]
    soft = Geo()
    for i in range(knobs):
        a = 2 * math.pi * i / knobs
        for sx in (-1, 1):
            b = a + (0.5 if sx > 0 else 0) * 2 * math.pi / knobs
            k = knob(sx * w * 0.27, r * 0.97, w * 0.23, r * 0.09, r * 0.12)
            soft += k.rot(rx=math.degrees(b))
    if stage == 0:  # a painted line on the side wall
        tyre += torus((0, 0, 0), r * 0.80, 0.018, 15, 3, W1, SKIN).rot(rz=90).move(side * w * 0.52)
    elif stage == 2:
        tyre += torus((0, 0, 0), r * 0.80, 0.022, 15, 3, GOLD, GLOW).rot(rz=90).move(side * w * 0.52)
    g += tyre
    # rim
    x = side * w * 0.30
    disc = lathe([(0.0, 0), (r * 0.60, 0.03), (r * 0.66, 0.10)], 13, rim_c, rim_k).rot(rz=-90 * side).move(x)
    g += disc
    m = (5, 5, 6)[stage]
    for i in range(m):
        s = knob(0, 0, r * 0.23, 0.05, r * (0.10 if stage == 0 else 0.075)).rot(rz=-90 * side).move(x + side * 0.03, r * 0.34, 0).paint(rim_c, rim_k)
        g += s.rot(rx=360 * i / m)
    g += ellipsoid((x + side * 0.07, 0, 0), (0.06, r * 0.20, r * 0.20), 8, 4, GOLD if stage else STEEL, METAL)
    inner = lathe([(0.0, 0), (r * 0.64, 0.0)], 10, INK, MATTE).rot(rz=90 * side).move(-side * w * 0.42)
    g += inner
    return g, soft


def disc_wheel(r, w, stage=0, side=1):
    """The saucer hovers: glowing discs lie flat instead of wheels."""
    c = (rgb("6ff3ff"), rgb("7dffb0"), rgb("ffd84a"))[stage]
    g = lathe([(r * 0.55, -0.10), (r * 0.95, -0.05), (r, 0.0), (r * 0.9, 0.06), (r * 0.4, 0.10), (0, 0.11)], 16, STEEL, METAL)
    g += torus((0, -0.075, 0), r * 0.70, 0.045, 16, 4, c, GLOW)
    for i in range(3 + stage):
        a = 2 * math.pi * i / (3 + stage)
        g += ellipsoid((math.sin(a) * r * 0.66, 0.075, math.cos(a) * r * 0.66), (0.045, 0.03, 0.045), 6, 3, c, GLOW)
    return g, Geo()


# ------------------------------------------------------------------- what the upgrades look like
def engine_kit(stage, s=1.0):
    """Behind the driver, origin at the mount point."""
    g = Geo()
    if stage == 0:
        g += rbox((0, 0.10, 0), (0.44, 0.20, 0.26), 0.04, STEEL, METAL)
        for x in (-0.13, 0, 0.13):
            g += ellipsoid((x, 0.22, 0), (0.05, 0.05, 0.07), 8, 5, RLAMP, SKIN)
        for x in (-1, 1):
            g += pipe([(x * 0.16, 0.08, -0.1), (x * 0.20, 0.07, -0.26), (x * 0.20, 0.12, -0.40)], 0.052)
    elif stage == 1:
        g += rbox((0, 0.12, 0), (0.54, 0.24, 0.32), 0.05, W1, LIGHT)
        for x in (-1, 1):
            for k in range(3):
                g += ellipsoid((x * 0.17, 0.27, -0.10 + k * 0.10), (0.055, 0.055, 0.045), 8, 5, STEEL, METAL)
            g += pipe([(x * 0.22, 0.12, -0.1), (x * 0.30, 0.12, -0.26), (x * 0.31, 0.24, -0.44)], [0.06, 0.065, 0.075])
            g += pipe([(x * 0.12, 0.06, -0.1), (x * 0.14, 0.04, -0.28), (x * 0.14, 0.09, -0.46)], [0.05, 0.055, 0.06])
        g += lathe([(0.12, 0.24), (0.13, 0.34), (0.08, 0.40), (0, 0.41)], 10, STEEL, METAL)
    else:
        for x in (-1, 1):
            j = lathe([(0.0, -0.34), (0.10, -0.34), (0.135, -0.30), (0.16, -0.10), (0.165, 0.12), (0.14, 0.26), (0.10, 0.30), (0.0, 0.24)], 14, GOLD, METAL).rot(rx=90)
            j += torus((0, 0, 0), 0.135, 0.028, 14, 5, STEEL, METAL).rot(rx=90).move(0, 0, -0.31)
            j += ellipsoid((0, 0, -0.32), (0.10, 0.10, 0.03), 10, 4, rgb("7ff0ff"), GLOW)
            j += torus((0, 0, 0), 0.170, 0.018, 14, 4, W1, LIGHT).rot(rx=90).move(0, 0, 0.05)
            g += j.move(x * 0.20, 0.18, -0.08)
        g += rbox((0, 0.12, 0.02), (0.30, 0.20, 0.30), 0.05, INK, SKIN)
        g += ellipsoid((0, 0.27, 0.02), (0.07, 0.07, 0.12), 10, 6, rgb("7ff0ff"), GLOW)
    return g.scale(s)


def side_kit(stage, side, L=0.7):
    """Air intakes and bottles at the side, origin at the middle of the flank."""
    g = Geo()
    if stage == 0:
        g += rbox((0, 0, 0), (0.10, 0.15, L * 0.62), 0.045, W1, LIGHT)
        for k in range(3):
            g += rbox((side * 0.05, 0.0, (k - 1) * L * 0.16), (0.02, 0.09, L * 0.07), 0.008, INK, MATTE)
    elif stage == 1:
        g += rbox((0, -0.02, 0), (0.15, 0.17, L * 0.80), 0.06, W1, LIGHT)
        b = lathe([(0, -0.24), (0.062, -0.22), (0.075, -0.18), (0.075, 0.12), (0.05, 0.19), (0.03, 0.20), (0.03, 0.24), (0, 0.25)], 10, rgb("36b6ff"), METAL).rot(rx=90)
        g += b.move(side * 0.03, 0.13, 0)
        for z in (-0.12, 0.08):
            g += torus((0, 0, 0), 0.080, 0.014, 12, 4, STEEL, METAL).rot(rx=90).move(side * 0.03, 0.13, z)
    else:
        g += rbox((0, -0.02, 0), (0.17, 0.18, L * 0.92), 0.07, W1, LIGHT)
        for q in (-1, 1):
            b = lathe([(0, -0.26), (0.055, -0.24), (0.066, -0.20), (0.066, 0.14), (0.045, 0.21), (0.028, 0.22), (0.028, 0.27), (0, 0.28)], 10, GOLD, METAL).rot(rx=90)
            g += b.move(side * 0.02 + q * 0.055, 0.12, 0)
        g += rbox((side * 0.085, -0.02, 0), (0.02, 0.035, L * 0.75), 0.008, rgb("7ff0ff"), GLOW)
    return g


def wing_kit(stage, w=1.2):
    """Spoiler, origin at the rear deck."""
    g = Geo()

    def plate(width, y, z, depth, th, color, code, tip=True, sweep=0.08):
        sec = []
        for i in range(9):
            f = i / 8 * 2 - 1
            sec.append((f * width / 2, y + 0.05 * f * f, z - sweep * f * f, depth * (1 - 0.18 * f * f)))
        rings = []
        for x, yy, zz, d in sec:
            rings.append([V(x, yy + th * math.sin(a) * (0.7 + 0.3 * math.cos(a)) + 0.10 * d * -math.cos(a) * 0.6, zz + d / 2 * math.cos(a)) for a in [2 * math.pi * j / 10 for j in range(10)]])
        p = loft(rings, color, code, cap0=True, cap1=True).oriented()
        if tip:
            for s in (-1, 1):
                p += rbox((s * width / 2, y + 0.05, z - sweep), (0.035, 0.20, depth * 1.05), 0.016, W1, LIGHT if code == PAINT else PAINT)
        return p
    if stage == 0:
        g += plate(w * 0.80, 0.24, -0.04, 0.24, 0.022, W1, PAINT, False)
        for s in (-1, 1):
            g += rbox((s * w * 0.22, 0.12, -0.02), (0.04, 0.24, 0.12), 0.014, STEEL, METAL)
    elif stage == 1:
        g += plate(w, 0.36, -0.08, 0.32, 0.028, W1, PAINT)
        for s in (-1, 1):
            g += rbox((s * w * 0.24, 0.17, -0.03), (0.045, 0.36, 0.14), 0.016, STEEL, METAL)
    else:
        g += plate(w * 1.08, 0.48, -0.12, 0.36, 0.030, W1, PAINT)
        g += plate(w * 0.92, 0.28, -0.02, 0.22, 0.022, GOLD, METAL, False)
        for s in (-1, 1):
            g += rbox((s * w * 0.26, 0.23, -0.04), (0.05, 0.48, 0.15), 0.018, GOLD, METAL)
            g += ellipsoid((s * w * 0.54, 0.55, -0.36), (0.04, 0.05, 0.05), 8, 5, rgb("7ff0ff"), GLOW)
        g += rbox((0, 0.50, -0.31), (w * 0.86, 0.025, 0.02), 0.008, rgb("7ff0ff"), GLOW)
    return g


# ------------------------------------------------------------------- the karts
class Kart:
    def __init__(self, front=(0.60, 0.80, 0.33, 0.30), rear=(0.62, -0.68, 0.40, 0.38), seat=(0.40, -0.12), steer=(0.70, 0.42), engine=(0.42, -0.80), wing=(0.62, -0.92),
                 side=(0.52, 0.36, 0.05), hover=False, wing_w=1.2, engine_s=1.0):
        self.front, self.rear, self.seat, self.steer, self.engine, self.wing, self.side = front, rear, seat, steer, engine, wing, side
        self.hover, self.wing_w, self.engine_s = hover, wing_w, engine_s
        self.body = Geo()
        self.pieces = []  # geo, part, pivot

    def add(self, g, part=0, pivot=(0, 0, 0)):
        self.pieces.append((g, part, pivot))

    def finish(self):
        y, z = self.steer
        st = torus((0, 0, 0), 0.145, 0.024, 14, 5, INK, SKIN)
        st += rbox((0, 0, 0), (0.27, 0.025, 0.05), 0.01, STEEL, METAL)
        st += ellipsoid((0, 0.01, 0), (0.05, 0.03, 0.05), 8, 4, W1, PAINT)
        self.add(st.rot(rx=-58).move(0, y, z), 3, (0, y, z))
        self.body += tube([(0, y - 0.02, z + 0.02), (0, y - 0.18, z + 0.30)], 0.025, 6, STEEL, METAL)
        return self

    def kit_places(self, levels):
        """(name of the shared model, x, y, z, scale x, y, z) of everything that is not in the body mesh; levels: engine, accel, tires, turbo."""
        out = []
        st = (0, 0, 1, 1, 2, 2)[levels[2]]
        for x, z, r, w in (self.front, self.rear):
            for s in (1, -1):
                if self.hover:
                    out.append(("disc%d" % st, s * x, 0.22, z, r / WHEEL_R * 1.0, 1, r / WHEEL_R))
                else:
                    out.append(("wheel%d" % st, s * x, r, z, s * w / WHEEL_W * (1 + 0.08 * st), r / WHEEL_R, r / WHEEL_R))
        q = lambda v: (v - 1) // 2
        if levels[0]:
            out.append(("engine%d" % q(levels[0]), 0, *self.engine, self.engine_s, self.engine_s, self.engine_s))
        if levels[1]:
            for s in (1, -1):
                out.append(("side%d" % q(levels[1]), s * self.side[0], self.side[1], self.side[2], s, 1, 1))
        if levels[3]:
            out.append(("wing%d" % q(levels[3]), 0, *self.wing, self.wing_w / 1.2, 1, 1))
        return out


WHEEL_R, WHEEL_W = 0.40, 0.38


def kits():
    """Shared models: wheels around their centre, the outer face to +X; upgrades at their mount points."""
    out = {}
    for st in (0, 1, 2):
        for name, (g, soft) in (("wheel", wheel(WHEEL_R, WHEEL_W, st)), ("disc", disc_wheel(WHEEL_R, 0.2, st))):
            parts = []
            for q, sharp in ((g, 48), (soft, 180)):
                if q.v:
                    parts.append(tagged(arrays(q, sharp, ao_with(q, bvh_of([g]), 0.2, 0.5, None))))
            out["%s%d" % (name, st)] = join(parts)
        for name, g in (("engine", engine_kit(st)), ("side", side_kit(st, 1)), ("wing", wing_kit(st, 1.2))):
            out["%s%d" % (name, st)] = tagged(arrays(g, 48, ao_with(g, bvh_of([g]), 0.2, 0.5, None)))
    return out


def tagged(a, part=0, piv=(0, 0, 0)):
    n = len(a["pos"])
    a["uv"] = np.tile(np.array([part, piv[0]], np.float32), (n, 1))
    a["uv1"] = np.tile(np.array([piv[1], piv[2]], np.float32), (n, 1))
    return a


def seat_geo(y, z, color=SEAT, w=0.46):
    g = rbox((0, y + 0.02, z), (w, 0.12, 0.42), 0.05, color, SKIN)
    b = rbox((0, 0.24, 0), (w, 0.50, 0.12), 0.055, color, SKIN).rot(rx=-14).move(0, y + 0.02, z - 0.23)
    b += rbox((0, 0.30, 0.055), (w * 0.62, 0.30, 0.03), 0.014, W1, LIGHT).rot(rx=-14).move(0, y + 0.02, z - 0.23)
    return g + b


def rim(sec, color=W1, code=LIGHT, r=0.045):
    """Soft edge around the cockpit: (z, half width, y) points."""
    left = [V(x, y, z) for z, x, y in sec]
    right = [V(-x, y, z) for z, x, y in reversed(sec)]
    pts = left + right
    pts.append(pts[0])
    return tube(pts, r, 7, color, code, caps=False)


def buggy():
    k = Kart(wing=(0.60, -0.98), engine=(0.40, -0.86))
    b = k.body
    b += hull(smooth_sec([(-1.06, 0.34, 0.40, 0.13), (-0.98, 0.42, 0.41, 0.18), (-0.45, 0.47, 0.37, 0.18), (0.10, 0.46, 0.34, 0.16), (0.55, 0.42, 0.36, 0.17), (0.95, 0.34, 0.36, 0.16), (1.18, 0.22, 0.34, 0.11), (1.27, 0.08, 0.33, 0.05)]))
    b += hull(smooth_sec([(0.36, 0.30, 0.50, 0.03), (0.55, 0.34, 0.50, 0.08), (0.85, 0.27, 0.47, 0.09), (1.10, 0.15, 0.40, 0.06)]), color=W1, code=LIGHT)
    b += rim([(0.40, 0.18, 0.55), (0.30, 0.34, 0.54), (-0.10, 0.40, 0.53), (-0.42, 0.36, 0.56)])
    b += ellipsoid((0, 0.47, -0.02), (0.36, 0.05, 0.42), 14, 5, INK, MATTE)
    b += seat_geo(0.46, -0.14)
    for s in (-1, 1):
        b += fender(s * 0.62, -0.68, 0.40, 0.42, 8, 172)
        b += fender(s * 0.60, 0.80, 0.33, 0.34, 8, 150)
        b += lamp(s * 0.27, 0.52, 1.02, 0.085)
        b += back_lamp(s * 0.28, 0.46, -1.075)
        # roll bar
        b += tube([(s * 0.34, 0.50, -0.46), (s * 0.35, 0.90, -0.50), (s * 0.27, 1.10, -0.50)], 0.035, 8, STEEL, METAL)
        b += tube([(s * 0.34, 0.84, -0.50), (s * 0.38, 0.52, -0.92)], 0.026, 6, STEEL, METAL)
    b += tube([(0.27, 1.10, -0.50), (0.0, 1.14, -0.50), (-0.27, 1.10, -0.50)], 0.035, 8, STEEL, METAL)
    b += tube([(0.52, 0.30, 1.02), (0.34, 0.30, 1.28), (0, 0.30, 1.36), (-0.34, 0.30, 1.28), (-0.52, 0.30, 1.02)], 0.045, 8, STEEL, METAL)
    b += tube([(0.45, 0.28, -1.05), (0.25, 0.28, -1.18), (-0.25, 0.28, -1.18), (-0.45, 0.28, -1.05)], 0.04, 8, STEEL, METAL)
    # a flag on a springy rod
    f = tube([(-0.36, 0.55, -0.96), (-0.37, 1.45, -1.02)], 0.012, 5, STEEL, METAL)
    f += loft([[V(-0.37, 1.42, -1.02), V(-0.37, 1.22, -1.01)], [V(-0.37, 1.34, -1.36), V(-0.37, 1.30, -1.36)]], rgb("ff5a36"), MATTE, closed=False)
    f += loft([[V(-0.375, 1.22, -1.01), V(-0.375, 1.42, -1.02)], [V(-0.375, 1.30, -1.36), V(-0.375, 1.34, -1.36)]], rgb("ff5a36"), MATTE, closed=False)
    k.add(f, 4, (-0.36, 0.55, -0.96))
    return k


def coco():
    k = Kart(seat=(0.42, -0.08), engine=(0.36, -0.84), wing=(0.66, -0.86), side=(0.56, 0.42, 0.06), wing_w=1.1)
    b = k.body
    shell, shell2, meat = rgb("8a5a34"), rgb("6d4325"), rgb("fff6e6")
    g = ellipsoid((0, 0.62, 0.02), (0.56, 0.44, 0.86), 20, 9, shell, SKIN, -90, 0)
    # fibres: darker stripes of the husk
    g.paint(shell2, SKIN, lambda c: math.sin(c.x * 23 + c.y * 4) > 0.35)
    b += g
    b += rim([(0.80, 0.22, 0.63), (0.50, 0.47, 0.63), (0.0, 0.555, 0.63), (-0.50, 0.47, 0.63), (-0.80, 0.18, 0.63)], meat, SKIN, 0.055)
    b += ellipsoid((0, 0.56, 0.0), (0.50, 0.06, 0.78), 16, 5, meat, SKIN)
    b += seat_geo(0.50, -0.12, rgb("ff7f8e"))
    # painted nose with a flower
    b += hull(smooth_sec([(0.60, 0.34, 0.34, 0.08), (0.86, 0.34, 0.36, 0.14), (1.06, 0.26, 0.36, 0.13), (1.20, 0.12, 0.35, 0.07)]))
    for i in range(6):
        a = math.pi / 3 * i
        b += ellipsoid((math.cos(a) * 0.11, 0.66 + math.sin(a) * 0.11, 0.90), (0.075, 0.075, 0.03), 8, 5, W1, LIGHT)
    b += ellipsoid((0, 0.66, 0.92), (0.07, 0.07, 0.045), 8, 5, GOLD, SKIN)
    for s in (-1, 1):
        b += fender(s * 0.62, -0.68, 0.40, 0.40, 12, 168)
        b += fender(s * 0.60, 0.80, 0.33, 0.34, 12, 150)
        b += lamp(s * 0.24, 0.42, 1.10, 0.075)
        b += tube([(s * 0.56, 0.33, 0.52), (s * 0.60, 0.30, 0.0), (s * 0.56, 0.33, -0.36)], 0.07, 7, rgb("d9a35c"), SKIN)
        b += back_lamp(s * 0.26, 0.50, -0.82, 0.07, 0.05)
    # palm leaves behind the seat
    lf = Geo()
    for i, a in enumerate((-52, -18, 18, 52)):
        pts = []
        leaf = Geo()
        m = 6
        for q in range(m + 1):
            t = q / m
            wd = 0.13 * math.sin(math.pi * (0.12 + 0.88 * t)) + 0.004
            y, z = 0.62 * t, -0.34 * t * t
            leaf.v += [V(-wd, y - 0.03, z), V(0, y, z + 0.03), V(wd, y - 0.03, z)]
        for q in range(m):
            o = q * 3
            c = rgb("55c93f") if q % 2 else rgb("3faf3a")
            for u in (0, 1):
                leaf.f += [((o + u, o + u + 1, o + u + 4, o + u + 3), c, SKIN), ((o + u + 3, o + u + 4, o + u + 1, o + u), c, SKIN)]
        lf += leaf.rot(rz=a).move(0, 0.62, -0.78)
    k.add(lf, 4, (0, 0.62, -0.78))
    # a straw instead of an exhaust
    st = tube([(-0.30, 0.55, -0.62), (-0.34, 1.10, -0.66), (-0.40, 1.24, -0.80)], 0.036, 8, W1, SKIN)
    st.paint(rgb("ff4d6d"), SKIN, lambda c: int(c.y * 14) % 2 == 0)
    b += st
    return k


def bath():
    k = Kart(seat=(0.44, -0.10), engine=(0.40, -0.92), wing=(0.74, -0.92), side=(0.60, 0.40, 0.05))
    b = k.body
    en, inn = rgb("fbfdff"), rgb("bfe9ff")
    rings = []
    for y, sx, sz in ((0.24, 0.36, 0.70), (0.28, 0.44, 0.80), (0.42, 0.51, 0.88), (0.60, 0.555, 0.94), (0.68, 0.60, 0.99), (0.72, 0.64, 1.03), (0.75, 0.63, 1.02), (0.745, 0.57, 0.95), (0.66, 0.53, 0.90)):
        rings.append(ring(0, y, 0.0, sx, sz, 22, 0, 2.6))
    g = loft(rings, en, SKIN, cap0=True)
    b += g
    b += loft([ring(0, 0.235, 0, 0.45, 0.82, 22, 0, 2.6), ring(0, 0.33, 0, 0.50, 0.875, 22, 0, 2.6), ring(0, 0.45, 0, 0.545, 0.92, 22, 0, 2.6), ring(0, 0.46, 0, 0.50, 0.86, 22, 0, 2.6)], W1, PAINT)
    b += ellipsoid((0, 0.63, 0.0), (0.54, 0.05, 0.92), 18, 5, inn, SKIN)
    # foam
    import random
    rn = random.Random(5)
    for i in range(20):
        a = i / 20 * 2 * math.pi
        b += ellipsoid((math.sin(a) * 0.45, 0.69 + rn.uniform(-0.02, 0.04), math.cos(a) * 0.80), (rn.uniform(0.08, 0.13),) * 3, 8, 5, rgb("ffffff"), SKIN)
    b += seat_geo(0.52, -0.14, rgb("ff8fb0"))
    for s in (-1, 1):
        b += fender(s * 0.66, -0.68, 0.40, 0.36, 20, 160, code=LIGHT)
        b += fender(s * 0.64, 0.80, 0.33, 0.30, 20, 145, code=LIGHT)
        b += lamp(s * 0.30, 0.52, 0.98, 0.08)
        b += back_lamp(s * 0.30, 0.56, -0.98)
        # golden taps
        b += tube([(s * 0.16, 0.74, 0.96), (s * 0.16, 0.90, 0.97)], 0.035, 8, GOLD, METAL)
        for a in range(4):
            b += ellipsoid((s * 0.16 + math.sin(a * 1.571) * 0.055, 0.91, 0.97 + math.cos(a * 1.571) * 0.055), (0.03, 0.022, 0.03), 6, 4, GOLD, METAL)
    b += tube([(0, 0.74, 0.98), (0, 0.98, 0.98), (0, 1.03, 0.90), (0, 0.98, 0.78)], 0.045, 9, GOLD, METAL)
    # a rubber duck on the nose
    d = ellipsoid((0, 0.09, 0), (0.12, 0.09, 0.15), 12, 7, rgb("ffd329"), SKIN)
    d += ellipsoid((0, 0.22, 0.06), (0.085, 0.085, 0.085), 12, 7, rgb("ffd329"), SKIN)
    d += ellipsoid((0, 0.205, 0.15), (0.045, 0.02, 0.05), 8, 5, rgb("ff7a1a"), SKIN)
    d += cone((0, 0.11, -0.11), (0, 0.20, -0.19), 0.05, 7, rgb("ffd329"), SKIN)
    for s in (-1, 1):
        d += ellipsoid((s * 0.045, 0.25, 0.128), (0.016, 0.02, 0.012), 6, 4, INK, GLOW)
    k.add(d.move(0.36, 0.74, 0.72).scale(1.0), 4, (0.36, 0.74, 0.72))
    # shower head behind
    b += tube([(-0.40, 0.70, -0.88), (-0.42, 1.36, -0.92), (-0.36, 1.46, -0.80), (-0.26, 1.42, -0.68)], 0.028, 8, GOLD, METAL)
    b += lathe([(0.0, 0.02), (0.10, 0.0), (0.10, -0.03), (0.0, -0.035)][::-1], 12, GOLD, METAL).rot(rx=30).move(-0.24, 1.38, -0.63)
    return k


def hotrod():
    k = Kart(front=(0.60, 0.98, 0.30, 0.24), rear=(0.66, -0.70, 0.47, 0.46), seat=(0.38, -0.34), steer=(0.68, 0.18), engine=(0.46, -0.98), wing=(0.70, -1.04), side=(0.44, 0.34, -0.06), wing_w=1.25)
    b = k.body
    b += hull(smooth_sec([(-1.12, 0.36, 0.44, 0.14), (-0.98, 0.42, 0.44, 0.22), (-0.45, 0.42, 0.42, 0.22), (0.10, 0.36, 0.40, 0.18), (0.55, 0.29, 0.40, 0.17), (1.00, 0.24, 0.41, 0.17), (1.14, 0.20, 0.41, 0.16)], 14))
    # chrome grille
    b += rbox((0, 0.42, 1.16), (0.38, 0.34, 0.06), 0.05, STEEL, METAL)
    for i in range(5):
        b += rbox(((i - 2) * 0.062, 0.42, 1.195), (0.028, 0.26, 0.02), 0.008, INK, MATTE)
    # the block with stacks in front of the driver
    b += rbox((0, 0.60, 0.58), (0.36, 0.18, 0.46), 0.04, STEEL, METAL)
    for s in (-1, 1):
        for i in range(4):
            z = 0.42 + i * 0.115
            b += pipe([(s * 0.16, 0.60, z), (s * 0.30, 0.58, z), (s * 0.36, 0.70, z - 0.05)], 0.036)
        b += fender(s * 0.66, -0.70, 0.47, 0.46, 20, 160)
        b += tube([(s * 0.22, 0.34, 0.98), (s * 0.52, 0.30, 0.98)], 0.03, 6, STEEL, METAL)
        b += lamp(s * 0.34, 0.60, 1.06, 0.085)
        b += back_lamp(s * 0.26, 0.50, -1.13)
        # flames painted on the flanks
        for j, (z0, L, y) in enumerate(((0.92, 0.70, 0.46), (0.86, 0.52, 0.38), (0.88, 0.60, 0.52))):
            fl = loft([[V(0, y - 0.035, z0), V(0, y + 0.035, z0)], [V(0, y - 0.03, z0 - L * 0.5), V(0, y + 0.045, z0 - L * 0.5)], [V(0, y + 0.03, z0 - L), V(0, y + 0.034, z0 - L)]], W1, LIGHT, closed=False)
            hw = lambda z: 0.245 + (0.42 - 0.245) * clamp((1.0 - z) / 1.2)
            fl.deform(lambda v: V(s * (hw(v.z) + 0.012), v.y, v.z))
            if s > 0:
                fl.f = [(tuple(reversed(i)), c, q) for i, c, q in fl.f]
            b += fl
    b += rbox((0, 0.76, 0.58), (0.20, 0.14, 0.26), 0.05, W1, LIGHT)
    b += rbox((0, 0.80, 0.72), (0.16, 0.08, 0.03), 0.015, INK, MATTE)
    b += rim([(0.24, 0.16, 0.60), (0.10, 0.30, 0.60), (-0.30, 0.37, 0.62), (-0.62, 0.32, 0.66)])
    b += ellipsoid((0, 0.53, -0.20), (0.33, 0.06, 0.42), 14, 5, INK, MATTE)
    b += seat_geo(0.46, -0.36, rgb("8c2a2a"))
    return k


def bee():
    k = Kart(seat=(0.46, -0.10), engine=(0.44, -0.94), wing=(0.80, -0.84), side=(0.56, 0.40, 0.05), wing_w=1.0)
    b = k.body
    yel, blk = W1, rgb("2c2530")
    g = hull(smooth_sec([(-1.16, 0.10, 0.52, 0.09, 2.2), (-1.05, 0.28, 0.52, 0.22, 2.2), (-0.70, 0.46, 0.51, 0.32, 2.2), (-0.20, 0.53, 0.48, 0.32, 2.3), (0.30, 0.50, 0.46, 0.29, 2.3), (0.75, 0.42, 0.46, 0.28, 2.2), (1.06, 0.26, 0.45, 0.20, 2.2), (1.18, 0.08, 0.44, 0.08, 2.2)], 20), 20)
    g.paint(blk, SKIN, lambda c: -1.05 < c.z < 0.55 and int((c.z + 1.05) / 0.20) % 2 == 1)
    b += g
    b += cone((0, 0.52, -1.10), (0, 0.55, -1.36), 0.07, 8, blk, SKIN)
    b += rim([(0.40, 0.18, 0.76), (0.26, 0.33, 0.77), (-0.10, 0.39, 0.78), (-0.42, 0.33, 0.80), (-0.52, 0.16, 0.81)], blk, SKIN)
    b += ellipsoid((0, 0.72, -0.06), (0.34, 0.06, 0.42), 14, 5, INK, MATTE)
    b += seat_geo(0.60, -0.16, rgb("5a4a66"))
    for s in (-1, 1):
        # big eyes of the bee
        b += ellipsoid((s * 0.20, 0.62, 0.92), (0.13, 0.15, 0.12), 14, 9, rgb("ffffff"), SKIN)
        b += ellipsoid((s * 0.205, 0.63, 0.995), (0.075, 0.095, 0.06), 12, 7, INK, SKIN)
        b += ellipsoid((s * 0.225, 0.67, 1.045), (0.025, 0.03, 0.02), 6, 4, W1, GLOW)
        b += fender(s * 0.62, -0.68, 0.40, 0.40, 15, 165)
        b += fender(s * 0.60, 0.80, 0.33, 0.32, 15, 150)
        b += back_lamp(s * 0.22, 0.60, -1.05, 0.06, 0.05)
        a = tube([(s * 0.12, 0.72, 0.84), (s * 0.17, 0.98, 0.92), (s * 0.24, 1.08, 1.04)], 0.018, 6, blk, SKIN)
        a += ellipsoid((s * 0.24, 1.09, 1.05), (0.05, 0.05, 0.05), 8, 6, W1, LIGHT)
        k.add(a, 4, (s * 0.12, 0.72, 0.84))
        wg = Geo()
        for (L, wd, yaw, up) in ((0.62, 0.24, 28, 34), (0.44, 0.18, 58, 16)):
            e = ellipsoid((L / 2, 0, 0), (L / 2, 0.012, wd / 2), 12, 4, rgb("d9f6ff"), GLASS)
            wg += e.rot(rz=up).rot(ry=yaw)
        if s < 0:
            wg.scale(-1, 1, 1)
        k.add(wg.move(s * 0.24, 0.78, -0.42), 4, (s * 0.24, 0.78, -0.42))
    b += tube([(-0.12, 0.40, 1.165), (0, 0.365, 1.19), (0.12, 0.40, 1.165)], 0.016, 6, INK, SKIN)
    return k


def truck():
    k = Kart(front=(0.70, 0.80, 0.46, 0.40), rear=(0.70, -0.72, 0.48, 0.42), seat=(0.68, -0.10), steer=(0.98, 0.34), engine=(0.70, -0.74), wing=(0.98, -0.86), side=(0.56, 0.58, 0.05), wing_w=1.2)
    b = k.body
    b += hull(smooth_sec([(-1.12, 0.46, 0.66, 0.13, 5), (-1.06, 0.52, 0.66, 0.20, 5), (-0.40, 0.54, 0.64, 0.21, 5), (0.30, 0.54, 0.64, 0.21, 5), (0.90, 0.52, 0.66, 0.21, 5), (1.12, 0.48, 0.64, 0.18, 5), (1.20, 0.40, 0.62, 0.11, 5)]))
    b += hull(smooth_sec([(0.44, 0.40, 0.86, 0.04, 5), (0.52, 0.44, 0.88, 0.07, 5), (0.98, 0.42, 0.86, 0.07, 5), (1.10, 0.36, 0.82, 0.04, 5)]), code=LIGHT)
    b += rbox((0, 0.42, 0), (0.44, 0.14, 1.9), 0.05, INK, SKIN)
    # open bed
    for s in (-1, 1):
        b += rbox((s * 0.50, 0.92, -0.80), (0.08, 0.18, 0.62), 0.03, W1, PAINT)
        b += fender(s * 0.70, -0.72, 0.48, 0.44, 15, 165, th=0.06)
        b += fender(s * 0.70, 0.80, 0.46, 0.42, 15, 160, th=0.06)
        b += lamp(s * 0.36, 0.70, 1.18, 0.10)
        b += back_lamp(s * 0.40, 0.72, -1.13, 0.07, 0.07)
        b += tube([(s * 0.44, 0.84, -0.46), (s * 0.42, 1.46, -0.52)], 0.042, 8, STEEL, METAL)
        b += tube([(s * 0.30, 0.34, 0.80), (s * 0.60, 0.44, 0.80)], 0.05, 7, STEEL, METAL)
        b += tube([(s * 0.30, 0.34, -0.72), (s * 0.60, 0.46, -0.72)], 0.05, 7, STEEL, METAL)
        b += pipe([(s * 0.50, 0.72, 0.36), (s * 0.60, 0.80, 0.34), (s * 0.60, 1.30, 0.26)], [0.05, 0.05, 0.055])
        for q in (-0.24, 0.0, 0.24):
            pass
    b += tube([(0.42, 1.46, -0.52), (-0.42, 1.46, -0.52)], 0.042, 8, STEEL, METAL)
    for x in (-0.27, -0.09, 0.09, 0.27):
        b += lamp(x, 1.545, -0.50, 0.065)
    # bull bar
    b += tube([(0.42, 0.44, 1.16), (0.42, 0.78, 1.34), (0.30, 0.92, 1.36), (-0.30, 0.92, 1.36), (-0.42, 0.78, 1.34), (-0.42, 0.44, 1.16)], 0.04, 8, STEEL, METAL)
    b += tube([(0.42, 0.66, 1.29), (-0.42, 0.66, 1.29)], 0.03, 7, STEEL, METAL)
    b += rbox((0, 0.50, 1.22), (0.92, 0.12, 0.10), 0.045, STEEL, METAL)
    b += ellipsoid((0, 0.86, -0.06), (0.42, 0.05, 0.44), 14, 5, INK, MATTE)
    b += seat_geo(0.74, -0.14, rgb("4d5a3a"))
    return k


def ufo():
    k = Kart(front=(0.56, 0.66, 0.30, 0.2), rear=(0.62, -0.60, 0.34, 0.2), seat=(0.52, -0.08), steer=(0.80, 0.42), engine=(0.52, -0.80), wing=(0.72, -0.78), side=(0.76, 0.52, 0.0), hover=True, wing_w=1.1)
    b = k.body
    g = lathe([(0.0, 0.26), (0.30, 0.27), (0.46, 0.32), (0.80, 0.42), (0.92, 0.50), (0.93, 0.54), (0.84, 0.60), (0.60, 0.67), (0.50, 0.70), (0.46, 0.68), (0.0, 0.64)], 28, W1, PAINT, 0.94, 1.12)
    g.paint(STEEL, METAL, lambda c: c.y < 0.36)
    g.paint(W1, LIGHT, lambda c: 0.60 < c.y and (c.x / 0.94) ** 2 + (c.z / 1.12) ** 2 > 0.30)
    b += g
    for i in range(14):
        a = 2 * math.pi * (i + 0.5) / 14
        c = (rgb("ffe45c"), rgb("6ff3ff"), rgb("ff7ad9"))[i % 3]
        b += ellipsoid((math.sin(a) * 0.93 * 0.94 * 0.97, 0.515, math.cos(a) * 0.93 * 1.12 * 0.97), (0.055, 0.045, 0.055), 8, 5, c, GLOW)
    b += torus((0, 0.31, 0), 0.40, 0.06, 20, 6, rgb("6ff3ff"), GLOW, 1, 1.15)
    b += ellipsoid((0, 0.67, -0.02), (0.42, 0.04, 0.50), 16, 5, INK, MATTE)
    b += seat_geo(0.60, -0.14, rgb("4a4f86"))
    # half a glass dome behind the head
    d = ellipsoid((0, 0.66, -0.05), (0.50, 0.66, 0.56), 18, 9, rgb("bff4ff"), GLASS, 0, 90)
    d.f = [q for q in d.f if d.fc(q[0]).z < -0.22]
    back = d.copy()
    back.f = [(tuple(reversed(i)), c, q) for i, c, q in back.f]
    b += d + back
    for s in (-1, 1):
        a = tube([(s * 0.30, 0.66, -0.72), (s * 0.40, 1.12, -0.88)], 0.018, 6, STEEL, METAL)
        a += ellipsoid((s * 0.40, 1.15, -0.89), (0.06, 0.06, 0.06), 10, 6, rgb("ff7ad9"), GLOW)
        k.add(a, 4, (s * 0.30, 0.66, -0.72))
        b += lamp(s * 0.24, 0.60, 0.92, 0.07)
    return k


def dragster():
    k = Kart(front=(0.58, 1.10, 0.27, 0.22), rear=(0.64, -0.70, 0.46, 0.46), seat=(0.34, -0.22), steer=(0.60, 0.28), engine=(0.44, -0.98), wing=(0.74, -1.10), side=(0.50, 0.32, -0.02), wing_w=1.35)
    b = k.body
    b += hull(smooth_sec([(-1.16, 0.26, 0.44, 0.18, 2.4), (-0.95, 0.38, 0.42, 0.24, 2.4), (-0.40, 0.44, 0.36, 0.22, 2.5), (0.15, 0.36, 0.33, 0.17, 2.5), (0.70, 0.24, 0.31, 0.13, 2.4), (1.25, 0.14, 0.27, 0.09, 2.2), (1.62, 0.05, 0.24, 0.04, 2.0)], 18), 18)
    # nose stripe and front wing
    b += hull(smooth_sec([(0.34, 0.10, 0.475, 0.02), (0.60, 0.12, 0.45, 0.025), (1.10, 0.08, 0.375, 0.02), (1.45, 0.04, 0.30, 0.015)], 8), 8, W1, LIGHT)
    f = Geo()
    for s in (-1, 1):
        w = loft([[V(0, 0.20, 1.52), V(0, 0.235, 1.40), V(0, 0.20, 1.26), V(0, 0.18, 1.40)], [V(s * 0.62, 0.17, 1.40), V(s * 0.62, 0.20, 1.31), V(s * 0.62, 0.17, 1.22), V(s * 0.62, 0.155, 1.31)]], W1, LIGHT, cap1=True)
        f += w.oriented() if s > 0 else w.oriented()
        f += rbox((s * 0.62, 0.22, 1.30), (0.03, 0.16, 0.30), 0.012, W1, PAINT)
        # intakes along the flanks
        b += hull(smooth_sec([(-0.86, 0.10, 0.36, 0.13, 3), (-0.60, 0.14, 0.36, 0.16, 3), (-0.05, 0.14, 0.34, 0.15, 3), (0.16, 0.11, 0.33, 0.12, 3)], 6), 12).move(s * 0.40)
        b += ellipsoid((s * 0.40, 0.33, 0.165), (0.095, 0.10, 0.02), 10, 4, INK, MATTE)
        b += lamp(s * 0.155, 0.36, 0.98, 0.055, rgb("bff6ff"))
        b += tube([(s * 0.16, 0.27, 1.10), (s * 0.52, 0.27, 1.10)], 0.022, 6, STEEL, METAL)
        b += rbox((s * 0.40, 0.505, -0.36), (0.02, 0.02, 0.86), 0.006, rgb("7ff0ff"), GLOW)
    b += f
    # one big jet between the wheels
    j = lathe([(0.10, 0.30), (0.20, 0.26), (0.245, 0.0), (0.225, -0.34), (0.19, -0.44), (0.165, -0.44), (0.15, -0.30)], 18, STEEL, METAL).rot(rx=90).move(0, 0.56, -0.92)
    j += torus((0, 0, 0), 0.215, 0.030, 18, 6, GOLD, METAL).rot(rx=90).move(0, 0.56, -1.33)
    j += ellipsoid((0, 0.56, -1.26), (0.15, 0.15, 0.04), 12, 4, rgb("7ff0ff"), GLOW)
    b += j
    b += back_lamp(0.18, 0.36, -1.15, 0.05, 0.035) + back_lamp(-0.18, 0.36, -1.15, 0.05, 0.035)
    # fin
    fin = loft([[V(0.02, 0.60, -0.52), V(-0.02, 0.60, -0.52), V(-0.02, 0.60, -1.20), V(0.02, 0.60, -1.20)], [V(0.014, 1.02, -1.02), V(-0.014, 1.02, -1.02), V(-0.014, 1.02, -1.32), V(0.014, 1.02, -1.32)]], W1, PAINT, cap1=True).oriented()
    b += fin
    b += rim([(0.34, 0.12, 0.50), (0.20, 0.26, 0.51), (-0.16, 0.33, 0.55), (-0.50, 0.28, 0.61)], W1, LIGHT)
    b += ellipsoid((0, 0.47, -0.10), (0.29, 0.06, 0.42), 14, 5, INK, MATTE)
    b += seat_geo(0.42, -0.24, rgb("2f3550"))
    return k


LIST = [("buggy", buggy), ("coco", coco), ("bath", bath), ("hotrod", hotrod), ("bee", bee), ("truck", truck), ("ufo", ufo), ("dragster", dragster)]


def pack(k):
    """Body and its moving parts -> one set of arrays."""
    solid = bvh_of([k.body] + [g for g, _, _ in k.pieces])
    out = []
    for g, part, piv in [(k.body, 0, (0, 0, 0))] + k.pieces:
        out.append(tagged(arrays(g, 48, ao_with(g, solid, 0.34, 0.62)), part, piv))
    return join(out)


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
