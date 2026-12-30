"""Snowy mountain at dusk: a lit village, a climb with snowballs, an ice cave, a ski jump with a long glide and a frozen lake."""
import math

import numpy as np

import props as PR
import props_snow as S_
from geo import *  # noqa: F403
from tracklib import in_corridor, sm

POINTS = [  # x, z, y, half width
    (-60, 100, 4.0, 9.0), (0, 100, 4.0, 9.0), (60, 100, 4.0, 9.0), (116, 84, 5.0, 8.5), (134, 40, 9.0, 8.0), (119, 0, 14.0, 8.0),
    (132, -45, 19.0, 8.0), (112, -92, 23.0, 8.0), (60, -110, 25.0, 8.5), (10, -108, 25.0, 9.0), (-42, -115, 22.0, 9.0),
    (-95, -108, 14.0, 9.0), (-140, -76, 10.0, 8.5), (-147, -26, 3.6, 9.5), (-130, 24, 3.5, 11.0), (-136, 68, 3.6, 9.5), (-112, 96, 4.0, 9.0),
]
THEME = dict(
    seed=5, scale=1.06, shoulder=4.0, blend=18, margin=72,
    tex=dict(below="snow", land="snow", side="snow"), surfaces=["packed", "glaze"], tile_road=6.0, tile_land=7.0,
    road_tint=(0.96, 0.97, 1.0),
    water=dict(y=2.7, color=(0.45, 0.70, 0.95), material="frozen"),
    light=dict(sun=(-0.62, 0.42, 0.48), sun_power=5.0, sun_color=(1.0, 0.70, 0.56), sun_size=2.0, sky_top=(0.26, 0.28, 0.85), sky_low=(0.70, 0.50, 0.95), sky_power=1.0,
               ground=(0.55, 0.52, 0.85)),
    exposure=0.62, sat=1.2, glow=12.0,
)
S = THEME["scale"]
LAKE = (-134 * S, 26 * S, 58.0)


def shape(b):
    r = b.r
    # the ski jump
    g0 = r.at(10, 0)
    b.gap = (g0, g0 + 30)
    y0, y1 = 22.4, 16.6
    for k, i in enumerate(r.span(g0 - 36, g0 + 80)):
        s = -36 + k * r.step
        r.y[i] = y0 if s < 2 else y1 if s > 32 else y0 + (y1 - y0) * (s - 2) / 30
    ys = r.y.copy()
    for _ in range(2):
        ys = np.convolve(np.r_[ys[-4:], ys, ys[:4]], np.ones(9) / 9, "same")[4:-4]
    keep = np.zeros(r.n, bool)
    keep[r.span(g0 - 10, g0 + 40)] = True
    r.y[:] = np.where(keep, r.y, ys)
    r.gap[r.span(g0 + 1, g0 + 29)] = True
    r.tilt[r.span(g0 - 20, g0 + 70)] = 0
    b.ramp(g0 - 12.0, 12.0, 2.4, -r.w[r.i(g0)], r.w[r.i(g0)], c1=rgb("e9f1ff"), c2=rgb("2f86f0"), kind=2)
    # the frozen lake: the road is ice there
    i = r.span(r.at(13, -6), r.at(15, 10))
    r.surf[i] = 1
    r.tilt[i] *= 0.4


def relief(b, x, z, d, inside):
    n = b.nz(x, z, 40, 2)
    m = b.nz(x + 60, z + 11, 19, 2)
    base = 5.5 + 16.0 * sm(50, -100, z) * sm(-90, 30, x) + 3.0 * sm(-20, -100, z)
    hills = np.maximum(n, 0) * 8.0 + np.maximum(m, 0) * 3.5
    inner = base + hills * sm(6, 30, d) + 9.0 * sm(15, 55, d) * sm(60, -40, z)
    outer = base + hills * sm(6, 30, d) + 20.0 * sm(24, 80, d) * (0.6 + b.nz(x, z, 55, 2)) * (1.0 - 0.6 * sm(-60, -130, x) * sm(0, 60, z))
    h = np.where(inside, inner, outer)
    # the village street stays flat
    k = sm(34, 16, np.abs(z - 100 * S)) * sm(105, 75, np.abs(x))
    h = h * (1 - k) + 4.4 * k
    lake = sm(LAKE[2] + 12, LAKE[2] - 6, np.hypot(x - LAKE[0], z - LAKE[1]) + 8 * m)
    return h * (1 - lake) - 0.8 * lake


def paint_land(b, a):
    p, nr = a["pos"], a["nrm"]
    y = p[:, 1]
    n = b.nz(p[:, 0], p[:, 2], 30, 2)
    col = np.tile(np.array((0.97, 0.98, 1.0)), (len(p), 1))
    k = sm(0.0, 0.3, n)[:, None]
    col = col * (1 - k * 0.6) + np.array((0.80, 0.84, 1.0)) * k * 0.6
    k = sm(0.80, 0.60, nr[:, 1])[:, None]  # bare rock in violet strata
    col = col * (1 - k) + np.array((0.42, 0.40, 0.66)) * (1.0 + 0.22 * np.sin(y * 1.3))[:, None] * k
    for x, z, rad in getattr(b, "warm", ()):  # pools of orange light under the windows and the lamps
        k = (sm(rad, rad * 0.25, np.hypot(p[:, 0] - x, p[:, 2] - z)) * 0.85)[:, None]
        col = col * (1 - k) + np.array((1.0, 0.66, 0.40)) * k
    c = np.ones((len(p), 4))
    c[:, :3] = col
    c[:, 3] = 0
    return c


def flatten_lake(b):
    """The ground under the ice: the blending of the roads would lift the shores far out."""
    old = b.land.height

    def height(x, z):
        x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
        h = old(x, z)
        d, _ = b.land.edge(x, z)
        k = sm(1.0, 5.0, d) * sm(LAKE[2] + 6, LAKE[2] - 10, np.hypot(x - LAKE[0], z - LAKE[1]) + 9 * b.nz(x, z, 21, 2))
        return h * (1 - k) + np.minimum(h, -0.6) * k
    b.land.height = height


def carve(b, s0, s1, floor, half, slope):
    """A chasm under the jump."""
    r = b.r
    cx, _, cz, yaw = r.point(((s0 + s1) / 2) % r.length, 0)
    fx, fz = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    old = b.land.height

    def height(x, z):
        x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
        t, u = (x - cx) * fx + (z - cz) * fz, (x - cx) * -fz + (z - cz) * fx
        low = floor + np.maximum(np.abs(t) - (s1 - s0) / 2, 0) * slope + np.maximum(np.abs(u) - half, 0) * slope * 0.7
        return np.minimum(old(x, z), low + 1.5 * b.nz(x, z, 9, 2))
    b.land.height = height


def decorate(b):
    r, rnd = b.r, b.rnd
    g0, g1 = b.gap
    b.warm = []
    flatten_lake(b)
    carve(b, g0 + 3, g1 - 3, 5.0, 34.0, 2.4)
    b.auto_curbs(r, (0.93, 0.22, 0.30), (0.97, 0.98, 1.0))
    for u in (-1, 1):
        b.line(r, g1, g0, lambda i, u=u: u * (r.w[i] - 0.5), 0.6, (0.96, 0.98, 1.0))
        b.line(r, g1, g0, lambda i, u=u: u * (r.w[i] - 1.1), 0.14, (0.20, 0.55, 0.95), lift=0.03)
    b.line(r, g1, g0, 0.0, 0.26, (1.0, 0.80, 0.25), dash=(2, 3))
    b.start_line(r, 0.0)
    x, y, z, yaw = r.point(1.2, 0)
    b.put("gate", lambda: PR.start_gate(r.w[0] + 1.6, rgb("e8364a"), rgb("2f7fe8")), x, z, y, yaw, r=4)

    def ground(x, z):
        return float(b.land.height(x, z)[0])

    def open_at(x, z, rad):
        return not in_corridor([r], np.array([x]), np.array([z]), rad * 0.6)[0] and ground(x, z) > 2.9

    def beside(s, u, key, make, rad=3.0, yaw_off=0.0, scale=1.0, dy=-0.2, face=False, **kw):
        x, y, z, yaw = r.point(s % r.length, u)
        if open_at(x, z, rad) and b.free(x, z, rad * 0.6):
            a = yaw + (-90 if u > 0 else 90) if face else yaw
            b.put(key, make, x, z, ground(x, z) + dy, a + yaw_off, scale, r=rad, **kw)
            if key.startswith("house") or key == "chapel":
                t = math.radians(a + yaw_off)
                b.warm.append((x + math.sin(t) * 5.5, z + math.cos(t) * 5.5, 9.0))

    def out(s, extra_=0.0):
        i = r.i(s)
        return r.w[i] + r.sr[i] + extra_
    # ---- spectators: snowmen at the start and on the lake shore
    k = 0
    for side in (-1, 1):
        for row in range(2):
            for i in range(10):
                s = -20 + i * 3.5 + rnd.uniform(-0.5, 0.5)
                x, y, z, yaw = r.point(s % r.length, side * (r.w[0] + 6.0 + row * 1.8))
                k += 1
                v = (k * 3 + row) % 5
                gy = ground(x, z)
                b.put("snowman%d" % v, lambda v=v: S_.snowman(v), x, z, gy + row * 0.8, yaw - 90 * side + rnd.uniform(-15, 15), 1.2, extra=lambda q: (0.0, 1.0), r=0.8)
                if i % 3 == 1:
                    b.put("seat%d" % row, lambda row=row: rbox((0, -0.9, 0), (1.8, 1.8, 10.0), 0.0, rgb("8a4a2a") if row else rgb("a9623a")), x, z, gy + row * 0.8, yaw)
    # ---- the village
    n = 0
    for s in (-34, 22, 40, 58, 76, 94):
        for side in (-1, 1):
            if -24 < s < 18:
                continue
            v = n % 4
            n += 1
            f = 1 + (n % 3 == 0)
            beside(s + side * 4, side * out(s, 9.5 + rnd.uniform(0, 2)), "house%d_%d" % (v, f), lambda v=v, f=f: S_.house(v, 6.0 + v % 2, 5.0, f), 5.5, rnd.uniform(-10, 10), 1.15, face=True, sharp=45)
    for s, side in ((-52, 1), (-6, -1), (6, 1), (30, -1), (68, 1), (110, -1), (128, 1), (-64, -1)):
        beside(s, side * out(s, 23 + rnd.uniform(0, 5)), "house%d_%d" % (n % 4, 1), lambda v=n % 4: S_.house(v, 6.0 + v % 2, 5.0, 1), 5.5, rnd.uniform(-25, 25), 1.2, face=True, sharp=45)
        n += 1
    beside(46, -out(46, 27), "chapel", S_.chapel, 7, 0, 1.1, face=True, sharp=45)
    beside(-12, out(-12, 22), "firlit", S_.fir_lit, 5, 0, 1.35)
    beside(84, out(84, 17), "firlit", S_.fir_lit, 5, 0, 1.1)
    for k_, s in enumerate((-40, -26, 30, 52, 72)):
        x, y, z, yaw = r.point(s % r.length, 0)
        b.put("garland%d" % (k_ % 2), lambda q=k_ % 2: S_.lights_string(2 * (r.w[0] + 6.0), 9.0, 18, 1.0, q), x, z, y, yaw, r=1)
    for k_, s in enumerate((r.at(3, 4), r.at(6, -6), r.at(12, 6), r.at(16, 2))):
        i = r.i(s)
        x, y, z, yaw = r.point(s, 0)
        half = r.w[i] + r.sr[i] + 0.3
        b.put("arch%d" % k_, lambda half=half, k_=k_: S_.light_arch(half, 8.0, k_), x, z, y - 0.2, yaw, r=2)
    s, n = 10.0, 0
    while s < r.length:
        i = r.i(s)
        side = 1 if n % 2 else -1
        if not r.gap[i]:
            x, y, z, yaw = r.point(s, side * (r.w[i] + r.sr[i] + 1.5))
            b.put("lamp", S_.lamp, x, z, y - 0.3, yaw + (0 if side < 0 else 180))
            x, _, z, _ = r.point(s, side * (r.w[i] + r.sr[i] + 2.6))
            b.warm.append((x, z, 6.0))
        s += 24.0
        n += 1
    # ---- barriers: banks of snow with marker lamps
    for side in (-1, 1):
        b._runs(r, ~r.gap, lambda a, c, s=side: b.along(r, a, c, s, 4.6, "bank%d" % (s + 1), lambda: S_.snowbank(4.6, s + 2), 0.55, sharp=180))
    # ---- the ice cave
    c0, c1 = r.at(8, -16), r.at(9, 10)
    sm_ = []
    for s in np.linspace(c0, c1, 17):
        i = r.i(s)
        x, y, z, yaw = r.point(s % r.length, 0)
        sm_.append((x, y, z, r.rx[i], r.rz[i], r.w[i] + r.sr[i] + 1.0))
    mx, my, mz = sm_[8][0], sm_[8][1], sm_[8][2]
    b.put("cave", lambda: S_.cave([(p[0] - mx, p[1] - my, p[2] - mz, p[3], p[4], p[5]) for p in sm_], 3), mx, mz, my, 0, sharp=20)
    for k_, s in enumerate(np.arange(c0 + 5, c1 - 3, 7.0)):
        i = r.i(s)
        for u in (-1, 1):
            x, y, z, yaw = r.point(s % r.length, u * (r.w[i] + r.sr[i] + 0.2 - (k_ % 2) * 0.4))
            v = (k_ + (u > 0)) % 3
            cols = ((S_.ICE3, S_.ICE), (S_.ICE, S_.ICE2), (rgb("e6b0ff"), rgb("9a5cf0")))[v]
            b.put("cry%d" % v, lambda v=v, cols=cols: S_.crystal(v + 2, cols[0], cols[1], 2.2), x, z, y - 0.3, rnd.uniform(0, 360), rnd.uniform(0.8, 1.3))
    for k_, s in enumerate(np.arange(c0 + 6, c1 - 4, 9.0)):  # clusters under the vault
        x, y, z, yaw = r.point(s % r.length, (-4.5, 4.0, 0.0)[k_ % 3])
        b.put("chand%d" % (k_ % 2), lambda q=k_ % 2: S_.crystal(q + 21, S_.ICE3, S_.ICE if q else rgb("d59cff"), 2.0), x, z, y + 9.6, rnd.uniform(0, 360), 1.0, pitch=180)
    for s in (c0 - 4, c1 + 4):
        for u in (-1, 1):
            beside(s, u * out(s, 7.0), "crybig", lambda: S_.crystal(7, S_.ICE3, S_.ICE, 4.5), 1.5, rnd.uniform(0, 360))
    # ---- the ski jump: the tower, the flags, the cliffs
    i = r.i(g0)
    for u, s in ((1, g0 - 6), (-1, g1 + 26)):
        beside(s, u * out(s, 9.0), "skitower", S_.ski_tower, 4.0, 0 if u > 0 else 180, 1.0, sharp=50)
    for s in (g0 - 16, g0 - 1, g1 + 4):
        i = r.i(s)
        for u in (-1, 1):
            x, y, z, yaw = r.point(s % r.length, u * (r.w[i] + r.sr[i] + 1.4))
            b.put("flag%d" % u, lambda u=u: S_.flag(rgb("e8364a") if u < 0 else rgb("2f7fe8"), 6.0), x, z, y - 0.4, yaw, r=1)
    for s, face in ((g0, 1), (g1, -1)):
        for u in (-8, -4, 0, 4, 8):
            x, y, z, yaw = r.point((s + (-1.2 if face > 0 else 1.2)) % r.length, u)
            b.put("icewall", lambda: rbox((0, -6.0, 0), (4.1, 11.0, 2.0), 0.5, rgb("5f86d8")), x, z, y - 0.4, yaw, sharp=30)
            b.put("icecap", lambda: rbox((0, 0, 0), (4.3, 0.9, 2.3), 0.35, S_.SNOW), x, z, y - 0.75, yaw, sharp=50)
    x, y, z, yaw = r.point((g0 + 15) % r.length, 0)
    for k_, (dx, dz) in enumerate(((-13, -4), (13, 5), (-22, 6), (23, -6), (2, -16))):
        b.put("crygap%d" % (k_ % 2), lambda q=k_ % 2: S_.crystal(q + 11, S_.ICE3, S_.ICE if q else rgb("b070f0"), 4.0), x + dx, z + dz, max(ground(x + dx, z + dz), 2.7) - 0.3, rnd.uniform(0, 360))
    # ---- chevrons
    for s in (r.at(3, -14), r.at(3, 8), r.at(4, 6), r.at(5, -8), r.at(6, 2), r.at(7, -4), r.at(11, 4), r.at(12, -4), r.at(12, 14), r.at(16, -10), r.at(16, 10)):
        i = r.i(s)
        side = 1 if r.curv[i] > 0 else -1
        x, y, z, yaw = r.point(s, side * (r.w[i] + r.sr[i] + 2.2))
        if not r.gap[i]:
            b.put("chev%d" % side, lambda q=side: (PR.chevron(rgb("e8364a"), PR.WHITE_) if q < 0 else PR.chevron(rgb("e8364a"), PR.WHITE_).mirror_x()), x, z, None, yaw + 180 - side * 24, r=1.6)
    # ---- the cable car from the village to the summit
    line = ((-78, 62), (-12, 14), (58, -44), (150, -132))
    pts = []
    for k_, (x, z) in enumerate(line):
        x, z = x * S, z * S
        cy = (22, 35, 48, 64)[k_]
        gy = ground(x, z)
        h = cy - gy - 0.5
        b.put("pylon%d" % k_, lambda h=h: S_.pylon(h), x, z, gy, 38.0, r=3, far=True)
        pts.append(V(x, cy, z))
    for k_ in range(len(pts) - 1):
        a, c = pts[k_], pts[k_ + 1]
        sag = [a.lerp(c, t / 8) - V(0, 2.4 * math.sin(math.pi * t / 8), 0) for t in range(9)]
        b.put("cable%d" % k_, lambda sag=sag, a=a: tube([tuple(p - a) for p in sag], 0.12, 4, rgb("252a4a"), caps=False), a.x, a.z, a.y, far=True)
        for j, t in enumerate((2, 6)):
            p = sag[t]
            col = (rgb("ff4a5e"), rgb("ffc928"), rgb("35c8a0"))[(k_ + j) % 3]
            b.put("cabin%d" % ((k_ + j) % 3), lambda col=col: S_.cabin(col), p.x, p.z, p.y, 38.0, far=True, sharp=40)
    # ---- the forest and the small things
    def pines(x, z, y, d):
        v = rnd.randrange(3)
        h = (6.5, 9.0, 11.5)[v]
        b.put("pine%d" % v, lambda: S_.pine(h, v + 2, 4 if v else 3, 8), x, z, y - 0.3, rnd.uniform(0, 360), rnd.uniform(0.8, 1.2))
    b.scatter(100, 2.4, pines, 3.5, 30, 2.9, 60)
    b.scatter(190, 2.6, lambda x, z, y, d: b.put("fpine%d" % rnd.randrange(2), lambda v=rnd.randrange(2): S_.pine_far(10 + 3 * v, v), x, z, y - 0.5, rnd.uniform(0, 360), rnd.uniform(0.8, 1.5)), 30, 90, 2.9, 80)
    b.scatter(34, 1.6, lambda x, z, y, d: b.put("rock%d" % rnd.randrange(3), lambda v=rnd.randrange(3): S_.rock_snow(v + 1), x, z, y - 0.3, rnd.uniform(0, 360), rnd.uniform(1.0, 2.8)), 2.0, 34, 2.0, 60)
    b.scatter(8, 2.0, lambda x, z, y, d: b.put("logs", S_.logpile, x, z, y - 0.15, rnd.uniform(0, 360)), 3, 12, 2.9, 30)
    for s, u in ((r.at(4, 6), 13), (r.at(12, -10), -14), (r.at(6, 6), -13), (r.at(16, 6), 14)):
        beside(s, u, "snowman_big", lambda: S_.snowman(2), 2.5, 180, 3.2)
    # ---- shore of the lake
    for k_ in range(16):
        a = k_ * 0.393
        x, z = LAKE[0] + math.sin(a) * (LAKE[2] - 4), LAKE[1] + math.cos(a) * (LAKE[2] - 4)
        if not in_corridor([r], np.array([x]), np.array([z]), 3)[0]:
            gy = max(ground(x, z), 2.6)
            if k_ % 3 == 0:
                b.put("lakelamp", S_.lamp, x, z, gy - 0.2, rnd.uniform(0, 360))
            else:
                b.put("cry1", lambda: S_.crystal(3, S_.ICE3, S_.ICE, 2.2), x, z, gy - 0.4, rnd.uniform(0, 360), rnd.uniform(0.8, 1.6))
    # ---- far away: mountains
    for k in range(13):
        a = k * 0.483 + 0.2
        sunward = math.sin(a) < -0.2 and math.cos(a) > -0.2
        dist = (460 if sunward else 390) + 35 * math.sin(k * 2.1)
        v = k % 3
        b.put("peak%d" % v, lambda v=v: PR.massif(150, 128 + v * 34, v + 1, rgb("8a86c6"), rgb("6d68ac"), S_.SNOW, 0.42), math.sin(a) * dist, math.cos(a) * dist, -6, k * 37, (0.6 if sunward else 1.0) * rnd.uniform(0.8, 1.15), far=True, sharp=38)
    for x, z, y, c in ((60, 20, 48, 0), (-90, -40, 44, 1)):
        cs = [(rgb("e8364a"), rgb("ffc928"), PR.WHITE_), (rgb("2f7fe8"), rgb("ff72d0"), PR.WHITE_)][c]
        b.put("bal%d" % c, lambda cs=cs: PR.balloon(*cs), x, z, y, c * 40, 1.4, far=True)
    # ---- simulation
    for s, u in ((r.at(1, 10), -3.0), (r.at(4, 10), 3.0), (r.at(7, 6), 0.0), (r.at(11, 16), -2.5), (r.at(14, 10), 3.5)):
        b.pad(s, u)
    b.box_row(r.at(2, -10))
    b.box_row(r.at(7, 20))
    b.box_row(r.at(14, -20), (-6, -3, 0, 3, 6))
    b.coin_row(r.at(0, 24), 4, 5)
    b.coin_row(r.at(3, 6), -4, 6, du=0.5)
    b.coin_row(r.at(5, 8), 3, 5)
    b.coin_row(r.at(8, 0), -3, 6, du=0.9)
    b.coin_row(g1 + 22, 1.5, 6, 3.4)
    b.coin_row(r.at(13, 4), -4, 6)
    b.coin_row(r.at(15, -4), 3, 6, du=-0.8)
    for s, u0, u1, period, phase, model, style, rad, roll in (
            (r.at(4, 16), -5.4, -3.0, 4.8, 0.0, "snowball", "roll", 1.6, 44),
            (r.at(6, 14), 5.4, 2.8, 5.4, 0.45, "snowball", "roll", 1.6, 44),
            (r.at(16, -16), -6.5, 0.5, 8.5, 0.2, "pengsled", "drive", 1.3, None)):
        m = dict(s=s, u0=u0, u1=u1, period=period, phase=phase, r=rad, model=model, style=style, hit="flip" if style == "roll" else "spin", size=1.0)
        if roll:
            m["roll"] = roll
        b.movers.append(m)
