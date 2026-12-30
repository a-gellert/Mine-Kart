"""Lost temple: a stepped pyramid with the road through it, a frog idol, a gorge with a rope bridge and falls, a ruined side road."""
import math

import numpy as np

import props as PR
import props_jungle as J
from geo import *  # noqa: F403
from tracklib import Ribbon, in_corridor, sm

POINTS = [  # x, z, y, half width
    (-20, 90, 3.0, 9.0), (40, 90, 3.0, 9.0), (92, 82, 3.5, 8.5), (128, 54, 5.0, 8.0), (134, 12, 7.0, 8.0), (134, -30, 9.0, 8.0),
    (133, -60, 13.0, 8.0), (108, -83, 16.0, 8.0), (72, -86, 17.0, 8.0), (10, -84, 17.0, 8.0), (-30, -88, 16.5, 8.0), (-80, -94, 15.0, 8.0),
    (-122, -76, 11.5, 8.0), (-138, -36, 8.0, 8.0), (-159, 6, 6.0, 8.0), (-136, 50, 4.0, 8.0), (-104, 82, 3.0, 8.5), (-70, 91, 3.0, 9.0),
]
PYR = (41.0, -85.0)
THEME = dict(
    seed=7, scale=1.12, shoulder=4.0, blend=20, margin=72,
    tex=dict(below="jungle", land="jungle", side="rock"), surfaces=["trail", "temple", "wood"], tile_road=6.0, tile_land=5.5,
    road_tint=(1.0, 0.95, 0.90),
    water=dict(y=0.0, color=(0.10, 0.60, 0.55)),
    light=dict(sun=(-0.62, 0.50, 0.40), sun_power=7.6, sun_color=(1.0, 0.76, 0.42), sun_size=1.4, sky_top=(0.20, 0.52, 0.66), sky_low=(0.80, 0.86, 0.60), sky_power=0.85,
               ground=(0.35, 0.36, 0.16)),
    exposure=0.90, sat=1.18, glow=7.0,
)
S = THEME["scale"]


def pyr():
    return PYR[0] * S, PYR[1] * S


def make_branch(b, s0, s1, side, mids, width, ai):
    """A side road: leaves the main road at s0 near its edge and comes back at s1."""
    r = b.r

    def p(s, u):
        x, y, z, _ = r.point(s % r.length, u)
        return (x, z, y, width)
    e = side * (r.w[r.i(s0)] - 3.0)
    pts = [p(s0, e * 0.7), p(s0 + 14, side * (r.w[0] - 0.5))] + mids + [p(s1 - 14, side * (r.w[0] - 0.5)), p(s1, e * 0.7)]
    q = Ribbon(pts, False, 1.0, 1.6)
    for i in range(q.n):  # where it lies on the main road it follows its surface, a little lower
        j = int(((r.x - q.x[i]) ** 2 + (r.z - q.z[i]) ** 2).argmin())
        u = (q.x[i] - r.x[j]) * r.rx[j] + (q.z[i] - r.z[j]) * r.rz[j]
        d = max(abs(u) - (r.w[j] + r.sl[j]), 0.0)
        k = float(sm(7.0, 0.0, d))
        h = float(r.height(np.array([j]), np.array([np.clip(u, -r.w[j] - r.sl[j], r.w[j] + r.sr[j])]))[0])
        q.y[i] = q.y[i] * (1 - k) + (h - 0.08) * k
        q.tilt[i] *= 1 - k
    q.drop[:] = 0.12
    q.surf[:] = 1
    b.branches.append((q, s0 % r.length, s1 % r.length, side, ai))
    b.all.append(q)
    return q


def shape(b):
    r = b.r
    # pyramid passage and the idol: narrow shoulders
    b.pyr_s = (r.at(8, 4), r.at(9, 2))
    i = r.span(r.at(8, -6), r.at(9, 12))
    r.sl[i] = r.sr[i] = 2.6
    r.surf[i] = 1
    b.idol_s = r.at(4, 0)
    i = r.span(b.idol_s - 14, b.idol_s + 14)
    r.sl[i] = r.sr[i] = 2.0
    r.surf[i] = 1
    r.surf[r.span(r.length - 60, 70)] = 1
    # rope bridge over the gorge with a jump
    a, z = r.at(10, -2), r.at(11, 15)
    b.bridge = (a, z)
    i = r.span(a, z)
    r.bridge[i] = True
    r.surf[i] = 2
    r.sl[i] = r.sr[i] = 0.5
    r.w[i] = 7.4
    r.drop[i] = 0.0
    r.tilt[i] = 0
    g0 = a + 32
    b.gap = (g0, g0 + 11)
    r.gap[r.span(g0 + 1, g0 + 10)] = True
    b.ramp(g0 - 9.0, 9.0, 1.5, -r.w[r.i(g0)], r.w[r.i(g0)], c1=rgb("6e4020"), c2=rgb("d29a52"))
    # the side road through the ruins
    b.short = make_branch(b, r.at(13, -14), r.at(15, 14), -1, [(-130 * S, -12 * S, 7.0, 4.2), (-128 * S, 22 * S, 5.2, 4.2)], 4.2, 0.35)


def gorge_x(z):
    return -62 * S + 7 * np.sin(z / 30.0)


def relief(b, x, z, d, inside):
    n = b.nz(x, z, 40, 3)
    m = b.nz(x + 90, z - 40, 17, 2)
    high = sm(30, -90, z)
    inner = 4.0 + 8.0 * high + 7.5 * n + 2.0 * m + 6.0 * sm(16, 55, d)
    outer = 2.5 + 8.0 * high + 4.0 * n + 1.5 * m + 13.0 * sm(22, 70, d) * (0.6 + 0.8 * b.nz(x, z, 55, 2))
    h = np.where(inside, inner, outer)
    # the plateau of the pyramid
    px, pz = pyr()
    q = np.maximum(np.abs(x - px) - 32, np.abs(z - pz) - 42)
    k = sm(14, 0, q)
    h = h * (1 - k) + 16.6 * k
    # the gorge with its river, a pool at the inner end
    g = sm(27, 13, np.abs(x - gorge_x(z))) * sm(-24, -46, z)
    g = np.maximum(g, sm(34, 14, np.hypot(x + 58 * S, (z + 22 * S) * 1.1)))
    lag = sm(30, 12, np.hypot(x - 40, (z - 20) * 1.3))
    g = np.maximum(g, lag)
    for cx, cz, rad in ((104, -20, 22), (-118, 10, 17), (90, 44, 20), (-10, 56, 17)):
        g = np.maximum(g, sm(rad * S, rad * 0.4 * S, np.hypot(x - cx * S, z - cz * S) + 5 * m) * sm(5, 12, d))
    return h * (1 - g) + (-4.0 + 1.0 * m) * g


def paint_land(b, a):
    p, nr = a["pos"], a["nrm"]
    y = p[:, 1]
    n = b.nz(p[:, 0], p[:, 2], 13, 3)
    m = b.nz(p[:, 0] + 31, p[:, 2] + 7, 29, 2)
    d, _ = b.land.edge(p[:, 0], p[:, 2])
    stone = np.maximum(sm(0.84, 0.66, nr[:, 1]), sm(1.4, 0.4, y))
    stone = np.maximum(stone, sm(2.6, 0.5, d + n * 1.5) * 0.75)
    px, pz = pyr()
    court = sm(8, 0, np.maximum(np.abs(p[:, 0] - px) - 32, np.abs(p[:, 2] - pz) - 42))
    stone = np.maximum(stone, court * sm(-0.2, 0.3, n))
    c = np.ones((len(p), 4))
    green = np.array((0.62, 0.90, 0.74)) + np.clip(m, 0, 1)[:, None] * np.array((0.45, 0.14, -0.18)) - np.clip(-m, 0, 1)[:, None] * np.array((0.18, 0.12, -0.04))
    c[:, :3] = green * (1.0 - 0.14 * sm(-0.3, 0.8, n))[:, None]
    c[:, :3] = c[:, :3] * (1 - stone[:, None]) + np.array((0.90, 0.80, 0.58)) * stone[:, None]
    c[:, :3] *= (1 - 0.3 * sm(1.2, 0.1, y))[:, None]
    c[:, 3] = stone
    return c


def edge_run(b, rb, side, others, L, name, make, off, skip=None):
    """Barrier along one side, except where another road goes through it."""
    on = np.ones(rb.n, bool)
    for i in range(rb.n):
        u = -(rb.wl[i] + rb.sl[i] + off) if side < 0 else rb.wr[i] + rb.sr[i] + off
        x, z = rb.x[i] + rb.rx[i] * u, rb.z[i] + rb.rz[i] * u
        on[i] = not in_corridor(others, np.array([x]), np.array([z]), 0.4)[0]
    on &= ~(rb.bridge | rb.gap)
    if skip is not None:
        on &= ~skip
    if on.all():
        b.along(rb, 0, rb.length, side, L, name, make, off, sharp=50)
    else:
        b._runs(rb, on, lambda a, c: b.along(rb, a, min(c, rb.length) if not rb.closed else c, side, L, name, make, off, sharp=50))


def carve(b, s0, s1, floor, half, slope):
    """A chasm across the road under a bridge or a jump: the blending of the ground would keep it up otherwise."""
    r = b.r
    if s1 < s0:
        s1 += r.length
    cx, _, cz, yaw = r.point(((s0 + s1) / 2) % r.length, 0)
    fx, fz = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    old = b.land.height

    def height(x, z):
        x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
        t, u = (x - cx) * fx + (z - cz) * fz, (x - cx) * -fz + (z - cz) * fx
        low = floor + np.maximum(np.abs(t) - (s1 - s0) / 2, 0) * slope + np.maximum(np.abs(u) - half, 0) * slope * 0.7
        return np.minimum(old(x, z), low + 1.2 * b.nz(x, z, 9, 2))
    b.land.height = height


def decorate(b):
    r, rnd = b.r, b.rnd
    q = b.short
    px, pz = pyr()
    CREAM, GOLD = rgb("ffe9b0"), rgb("ffb428")
    a, c = b.bridge
    g0, g1 = b.gap
    carve(b, a + 6, c - 6, -4.0, 34.0, 2.2)
    b.auto_curbs(r, rgb("e8641e"), rgb("fbe3a0"))
    for u in (-1, 1):
        b.line(r, g1, g0, lambda i, u=u: u * (r.w[i] - 0.7), 0.2, (0.96, 0.82, 0.45))
    b.line(r, g1, g0, 0.0, 0.22, (0.98, 0.90, 0.62), dash=(2, 4))
    b.start_line(r, 0.0)
    x, y, z, yaw = r.point(1.2, 0)
    b.put("gate", lambda: PR.start_gate(r.w[0] + 1.4, rgb("12a58c"), rgb("ffc23a")), x, z, y, yaw, r=4)
    k = 0
    for side in (-1, 1):
        for row in range(2):
            for i in range(10):
                s = -22 + i * 3.6 + rnd.uniform(-0.4, 0.4)
                x, y, z, yaw = r.point(s % r.length, side * (r.w[0] + 6.6 + row * 1.6))
                k += 1
                c = PR.GAY[(k * 5 + row) % 8]
                gy = float(b.land.height(x, z)[0])
                b.put("fan%d" % (k % 12), lambda c=c, k=k: PR.fan(c, k), x, z, gy + 0.9 + row * 0.75, yaw - 90 * side + rnd.uniform(-15, 15), 1.15, extra=lambda v: (0.0, 1.0), r=0.8)
                if i % 3 == 1:
                    b.put("seat", lambda: J.block((0, 0, 0), (1.7, 1.8, 11.0), J.STONE[0]), x, z, gy + row * 0.75, yaw)
    # ---- the big things
    b.spots.append((px, pz, 40))
    for dx in (-24, -8, 8, 24):
        for dz in (-30, 30):
            b.spots.append((px + dx, pz + dz, 14))
    b.put("pyramid", lambda: J.pyramid(34.0, 27.0, 12.6, 10.5), px, pz, 17.0 - 0.1, -90, sharp=40)
    x, y, z, yaw = r.point(b.idol_s, 0)
    b.put("frog", lambda: J.frog_idol(11.6, 8.6), x, z, y, yaw + 180, sharp=60, r=20)
    for u in (-1, 1):
        xx, yy, zz, yw = r.point((b.idol_s - 22) % r.length, u * 13.5)
        b.put("torch", J.torch, xx, zz, None, 0, 1.8, extra=J.flame_sway(2.4), r=1.5)
    # waterfalls: one into the gorge next to the bridge, one by the long west bend
    a, c = b.bridge
    for s, u, h, w, key in (((a + c) / 2 - 8, 23.0, 20.0, 13.0, 1), ((a + c) / 2 + 16, -27.0, 17.0, 10.0, 2)):
        x, y, z, yaw = r.point(s % r.length, u)
        face = yaw + (-128 if u > 0 else 128)
        a_ = math.radians(face)
        fx, fz = math.sin(a_), math.cos(a_)
        top = r.y[r.i(s)] + (10 if key == 1 else 6)
        b.put("cliffw%d" % key, lambda h=h, w=w, key=key: J.cliffwall(w + 12, top + 4, key), x + fx * 0.8, z + fz * 0.8, -4.0, face, r=w)
        b.put("falls%d" % key, lambda h=h, w=w: J.falls(w, top + 0.5), x, z, -0.3, face, extra=lambda v: (0.0, -1.0), sharp=180)
        b.put("foam", lambda: J.foam(12, 3), x + fx * 2.5, z + fz * 2.5, 0.0, face)
    x, y, z, yaw = r.point(r.at(14, 0), -(r.w[0] + 17))
    face = yaw + 90
    fx, fz = math.sin(math.radians(face)), math.cos(math.radians(face))
    gy = float(b.land.height(x, z)[0])
    b.put("cliffw3", lambda: J.cliffwall(20, 17, 5), x + fx * 0.8, z + fz * 0.8, gy - 1.5, face, r=14)
    b.put("falls3", lambda: J.falls(8, 16), x, z, gy - 0.5, face, extra=lambda v: (0.0, -1.0), sharp=180)
    b.put("foam", lambda: J.foam(12, 3), x + fx * 2.0, z + fz * 2.0, gy, face)
    # ---- the bridge
    b.deck(r, a, g0, lambda: PR.pier_post(22.0, 0.45), lambda: PR.rope_fence(4.0, rgb("a86c34"), rgb("ffd978")))
    b.deck(r, g1, c, lambda: PR.pier_post(22.0, 0.45), lambda: PR.rope_fence(4.0, rgb("a86c34"), rgb("ffd978")))
    for s in (a - 3, c + 3):
        for u in (-1, 1):
            x, y, z, yaw = r.point(s % r.length, u * (r.w[r.i(s)] + r.sr[r.i(s)] + 2.2))
            b.put("bcol", lambda: J.column(9.0, 4), x, z, y - 1.0, 0, r=1.6)
            b.put("btorch", lambda: J.torch(0.6), x, z, y + 8.9, 0, 1.6, extra=J.flame_sway(0.6))
    for s in (g0 - 12, g1 + 6):
        for u in (-1, 1):
            x, y, z, yaw = r.point(s % r.length, u * (r.w[r.i(s)] + 0.9))
            b.put("torch", J.torch, x, z, y - 0.4, 0, extra=J.flame_sway(2.4))
    # ---- barriers
    skip = np.zeros(r.n, bool)
    skip[r.span(b.pyr_s[0] - 8, b.pyr_s[1] + 8)] = True
    skip[r.span(b.idol_s - 3, b.idol_s + 3)] = True
    k = [0]
    for side in (-1, 1):
        for v in range(3):
            pass
        edge_run(b, r, side, [q], 5.0, "wall%d" % (side + 2), lambda side=side: J.wall_piece(side + 5, 5.0, 0.95), 0.45, skip)
        edge_run(b, q, side, [r], 4.0, "swall%d" % (side + 2), lambda side=side: J.wall_piece(side + 9, 4.0, 0.8, 0.4), 0.45)
    # the ruined corridor of the side road
    L = q.length
    s = 16.0
    n = 0
    while s < L - 16:
        for side in (-1, 1):
            u = side * (q.w[q.i(s)] + q.sl[q.i(s)] + 1.3)
            x, y, z, yaw = q.point(s, u)
            if not in_corridor([r], np.array([x]), np.array([z]), 1.5)[0]:
                b.put("ruin%d" % (n % 3), lambda n=n: J.ruin_wall(n % 3 + 2, 4.2, 3.4), x, z, y - 0.2, yaw + (180 if side < 0 else 0), r=1.2)
                n += 1
        s += 4.3
    for k_, s in enumerate((L * 0.30, L * 0.52, L * 0.74)):
        x, y, z, yaw = q.point(s, 0)
        b.put("arch%d" % (k_ % 2), lambda k_=k_: J.arch(q.w[0] + q.sl[0] + 1.0, 7.0, k_ + 1), x, z, y, yaw)
        for u in (-1, 1):
            xx, yy, zz, _ = q.point(s + 5, u * (q.w[0] + 1.1))
            b.put("torch", J.torch, xx, zz, yy - 0.3, 0, extra=J.flame_sway(2.4))
    # the two mouths of the short cut are marked
    for s in (4.0,):
        for u in (-1, 1):
            x, y, z, yaw = q.point(15, u * (q.w[0] + 2.6))
            b.put("statue", lambda: J.statue(2), x, z, None, yaw + 180, 1.0, r=2)
    # torches along the road, columns and guardians
    s, n = 30.0, 0
    while s < r.length - 30:
        i = r.i(s)
        side = 1 if n % 2 else -1
        x, y, z, yaw = r.point(s, side * (r.w[i] + r.sr[i] + 2.0))
        if not (r.bridge[i] or r.gap[i] or skip[i]) and not in_corridor([q], np.array([x]), np.array([z]), 1.0)[0] and b.free(x, z, 1):
            b.put("torch", J.torch, x, z, y - 0.3, 0, 1.25, extra=J.flame_sway(2.4), r=1)
        n += 1
        s += 23.0
    for s, side, h, br in ((r.at(1, 8), 1, 9, False), (r.at(1, 22), 1, 6, True), (r.at(1, 36), 1, 9, False), (r.at(2, 0), -1, 9, False), (r.at(2, 14), -1, 5, True),
                           (r.at(7, -20), 1, 10, False), (r.at(7, -6), 1, 7, True), (r.at(7, 8), 1, 10, False), (r.at(12, 4), 1, 8, True), (r.at(12, 18), 1, 10, False),
                           (r.at(16, 0), -1, 9, False), (r.at(16, 14), -1, 6, True), (r.at(17, 4), -1, 9, False)):
        i = r.i(s)
        x, y, z, yaw = r.point(s % r.length, side * (r.w[i] + r.sr[i] + 4.5))
        if b.free(x, z, 1.5) and not in_corridor([r, q], np.array([x]), np.array([z]), 1.0)[0]:
            b.put("col%d%d" % (h, br), lambda h=h, br=br: J.column(h, h, br), x, z, None, rnd.uniform(0, 360), r=2)
    for s, side in ((r.at(3, 0), -1), (r.at(5, 10), -1), (r.at(8, -18), -1), (r.at(12, -6), 1), (r.at(16, 22), 1), (r.at(2, 24), -1), (r.at(6, 6), 1)):
        i = r.i(s)
        x, y, z, yaw = r.point(s % r.length, side * (r.w[i] + r.sr[i] + 5.0))
        if b.free(x, z, 2.5) and not in_corridor([r, q], np.array([x]), np.array([z]), 1.5)[0]:
            b.put("statue", lambda: J.statue(2), x, z, None, yaw - 90 * side, 1.3, r=3)
    # stone arches at the start of the climb and after the falls
    for s, key in ((r.at(2, 30), 4), (r.at(16, -8), 5)):
        x, y, z, yaw = r.point(s % r.length, 0)
        i = r.i(s)
        b.put("garch%d" % key, lambda i=i, key=key: J.arch(r.w[i] + r.sr[i] + 0.8, 8.4, key), x, z, y, yaw)
    # chevrons
    for s in (r.at(3, -12), r.at(3, 8), r.at(6, 8), r.at(7, 0), r.at(12, 0), r.at(14, -10), r.at(14, 10), r.at(15, 8)):
        i = r.i(s)
        side = 1 if r.curv[i] > 0 else -1
        x, y, z, yaw = r.point(s, side * (r.w[i] + r.sr[i] + 1.8))
        if not in_corridor([q], np.array([x]), np.array([z]), 1.0)[0]:
            b.put("chev%d" % side, lambda s_=side: (PR.chevron(rgb("e8641e"), rgb("ffe9b0")) if s_ < 0 else PR.chevron(rgb("e8641e"), rgb("ffe9b0")).mirror_x()), x, z, None, yaw + 180 - side * 24, r=1.6)
    # ---- the jungle
    def tree(x, z, y, d):
        v = rnd.randrange(4)
        h = (13.0, 16.0, 19.0, 15.0)[v]
        b.put("tree%d" % v, lambda: J.jtree(h, v + 1), x, z, y - 0.3, rnd.uniform(0, 360), rnd.uniform(0.85, 1.15))
    def fern(x, z, y, d):
        v = rnd.randrange(3)
        h = (5.5, 7.0, 8.5)[v]
        b.put("fern%d" % v, lambda: J.fernpalm(h, v + 1), x, z, y - 0.2, rnd.uniform(0, 360), rnd.uniform(0.9, 1.2), extra=lambda p: (clamp((p.y - h * 0.6) / h) * 1.2, 0.3), sharp=180)
    b.scatter(30, 2.4, fern, 1.5, 12, 0.6, 30)
    b.shade_row(THEME["light"]["sun"], 46, lambda x, z, y, d: tree(x, z, y, d), 4.0, 2.5, 0, 0.55)
    b.scatter(20, 4.0, tree, 3.5, 16, 0.8, 30)

    def leaves(x, z, y, d):
        v = rnd.randrange(3)
        b.put("bigleaf%d" % v, lambda: J.bigleaf(v + 1, 2.7), x, z, y - 0.15, rnd.uniform(0, 360), rnd.uniform(0.75, 1.35), extra=lambda p: (p.y * 0.06, 0.2), sharp=180)
    b.scatter(80, 1.4, leaves, 0.6, 7, 0.5, 40)
    b.scatter(28, 2.4, leaves, 7, 28, 0.5, 40)
    b.scatter(26, 1.2, lambda x, z, y, d: b.put("flower%d" % (rnd.randrange(3)), lambda v=rnd.randrange(3): J.flower(v + 2, (rgb("ff3f68"), rgb("ff8a1f"), rgb("c94cf0"))[v]), x, z, y - 0.1, rnd.uniform(0, 360), rnd.uniform(0.8, 1.3), sharp=180), 1.0, 12, 0.8, 40)
    b.scatter(30, 1.0, lambda x, z, y, d: b.put("tuft%d" % rnd.randrange(3), lambda v=rnd.randrange(3): PR.tuft(1.1, v + 1, (rgb("17603a"), rgb("8ccf3c")), 7), x, z, y - 0.05, rnd.uniform(0, 360), rnd.uniform(0.8, 1.5),
              extra=lambda v: (v.y * 0.2, 0.3)), 0.7, 14, 0.5, 40)
    ruin_c = (rgb("6b6040"), rgb("c4a970"))
    b.scatter(30, 2.0, lambda x, z, y, d: b.put("rock%d" % rnd.randrange(4), lambda v=rnd.randrange(4): PR.rock(1.0, v + 1, ruin_c), x, z, y - 0.3, rnd.uniform(0, 360), rnd.uniform(0.8, 2.6)), 1.6, 30, -3.5, 30)
    b.scatter(14, 2.5, lambda x, z, y, d: b.put("fallen", lambda: J.fallen(1), x, z, y - 0.2, rnd.uniform(0, 360)), 3, 20, 0.8, 30)
    b.scatter(75, 4.2, lambda x, z, y, d: b.put("canopy%d" % rnd.randrange(3), lambda v=rnd.randrange(3): J.canopy(v + 1, 9.0 + v * 2), x, z, y - 0.5, rnd.uniform(0, 360), rnd.uniform(1.15, 1.75)), 17, 62, 0.8, 60, tries=60)
    # ---- far away
    for k in range(13):
        a = k * 0.483 + 0.2
        dist = 430 + 40 * math.sin(k * 2.3)
        v = k % 3
        b.put("mount%d" % v, lambda v=v: PR.massif(135, 88 + v * 30, v + 4, rgb("2f7a4a"), rgb("6f9a84")), math.sin(a) * dist, math.cos(a) * dist, -4, k * 47, rnd.uniform(0.8, 1.15), far=True, sharp=38)
    for a, dist, sc in ((2.55, 300, 1.15), (5.3, 310, 1.0), (0.9, 320, 0.95)):
        b.put("ftemple", J.far_temple, math.sin(a) * dist, math.cos(a) * dist, 2, math.degrees(a), sc, far=True, sharp=40)
    warm = (rgb("e0b48c"), rgb("fff0c8"))
    for k in range(9):
        a = k * 0.7 + rnd.uniform(-0.2, 0.2)
        dist = rnd.uniform(380, 450)
        b.put("cloud%d" % (k % 3), lambda k=k: PR.cloud(k % 3 + 1, 70, warm), math.sin(a) * dist, math.cos(a) * dist, rnd.uniform(110, 160), math.degrees(a), rnd.uniform(0.8, 1.4), far=True)
    for k, (x, z, y) in enumerate(((-50, -130, 30), (-72, -80, 36), (10, 20, 30), (150, -30, 34), (-150, 40, 27), (60, 110, 25))):
        b.put("parrot%d" % (k % 2), lambda k=k: J.parrot(rgb("ff3b30") if k % 2 == 0 else rgb("19cfc0")), x, z, y, k * 70, 1.5)
    # ---- simulation
    for s, u in ((r.at(1, 24), 3.0), (r.at(5, -8), -3.0), (r.at(8, -4), 0.0), (r.at(12, 4), 2.5), (r.at(16, -14), -2.5)):
        b.pad(s, u)
    b.pad(q.length * 0.42, 0.0, 2.8, rb=1)
    b.box_row(r.at(2, -14))
    b.box_row(r.at(7, 14))
    b.box_row(r.at(12, 22), (-4.5, -1.5, 1.5, 4.5))
    b.coin_row(r.at(1, -6), -4, 6)
    b.coin_row(r.at(3, 6), 4, 5)
    b.coin_row(r.at(5, 6), 0, 6, du=0.7)
    b.coin_row(r.at(9, 14), -3, 5)
    b.coin_row(b.gap[0] - 3, 0, 5, 3.4)
    b.coin_row(r.at(14, -6), 4, 6)
    b.coin_row(20, 0, 5, 3.0, rb=1)
    b.coin_row(q.length * 0.6, -1.5, 7, 3.0, du=0.5, rb=1)
    for s, u0, u1, period, phase in ((r.at(5, 14), -5.0, -2.0, 4.6, 0.0), (r.at(6, 14), 5.0, 1.5, 5.2, 0.45)):
        b.movers.append(dict(s=s, u0=u0, u1=u1, period=period, phase=phase, r=1.7, model="boulder", style="roll", hit="flip", roll=46, size=1.0))
