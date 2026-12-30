"""Sweet valley: icing hills, a river of chocolate with a long glide over it, doughnut arches, cakes and lollipops."""
import math

import numpy as np

import props as PR
import props_candy as C
from geo import *  # noqa: F403
from tracklib import in_corridor, sm

POINTS = [  # x, z, y, half width
    (-20, 100, 4.0, 9.0), (40, 100, 4.0, 9.0), (96, 91, 5.5, 8.5), (130, 60, 10.0, 8.0), (128, 16, 13.0, 8.0), (100, -10, 15.0, 8.0),
    (82, -40, 16.0, 8.0), (92, -74, 17.0, 8.0), (86, -106, 18.0, 8.0), (56, -125, 19.0, 8.5), (10, -126, 19.0, 9.0), (-52, -126, 11.0, 9.0),
    (-102, -120, 10.0, 8.5), (-138, -92, 9.0, 8.0), (-130, -52, 9.0, 8.0), (-105, -24, 6.0, 8.0), (-100, 12, 3.8, 8.0),
    (-122, 48, 3.5, 8.0), (-112, 84, 3.5, 8.0), (-74, 101, 3.8, 8.5),
]
THEME = dict(
    seed=11, scale=1.08, shoulder=4.0, blend=18, margin=70,
    tex=dict(below="candy", land="icing", side="icing"), surfaces=["biscuit", "waffle"], tile_road=6.0, tile_land=6.0,
    road_tint=(1.0, 0.97, 0.93),
    water=dict(y=0.0, color=(0.36, 0.17, 0.07), material="chocolate"),
    light=dict(sun=(-0.48, 0.72, 0.42), sun_power=5.2, sun_color=(1.0, 0.95, 0.86), sun_size=1.4, sky_top=(0.42, 0.50, 1.0), sky_low=(1.0, 0.80, 0.90), sky_power=0.75,
               ground=(0.60, 0.40, 0.45)),
    exposure=0.58, sat=1.24, glow=3.0,
)
S = THEME["scale"]


def river_x(z):
    return -18 * S + 14 * np.sin(z / 34.0 + 0.6)


def stream_z(x):
    return -8 * S + 7 * np.sin(x / 22.0)


def shape(b):
    r = b.r
    # the jump: a waffle ramp that opens the glider, over the chocolate river
    g0 = r.at(10, 0)
    b.gap = (g0, g0 + 30)
    y0, y1 = 18.6, 12.6
    for k, i in enumerate(r.span(g0 - 40, g0 + 90)):
        s = -40 + k * r.step
        r.y[i] = y0 if s < 2 else y1 if s > 32 else y0 + (y1 - y0) * (s - 2) / 30
    ys = r.y.copy()
    for _ in range(2):
        ys = np.convolve(np.r_[ys[-4:], ys, ys[:4]], np.ones(9) / 9, "same")[4:-4]
    keep = np.zeros(r.n, bool)
    keep[r.span(g0 - 10, g0 + 40)] = True
    r.y[:] = np.where(keep, r.y, ys)
    r.gap[r.span(g0 + 1, g0 + 29)] = True
    r.tilt[r.span(g0 - 20, g0 + 70)] = 0
    b.ramp(g0 - 12.0, 12.0, 2.3, -r.w[r.i(g0)], r.w[r.i(g0)], c1=rgb("ff5fa2"), c2=rgb("fff0cf"), kind=2)
    # waffle bridge over the stream in the west
    a, z = r.at(15, 8), r.at(16, 8)
    b.bridge = (a, z)
    i = r.span(a, z)
    r.bridge[i] = True
    r.surf[i] = 1
    r.sl[i] = r.sr[i] = 0.5
    r.drop[i] = 0.0
    r.tilt[i] = 0


def relief(b, x, z, d, inside):
    n = b.nz(x, z, 36, 2)
    m = b.nz(x + 60, z + 11, 19, 2)
    base = 5.0 + 8.0 * sm(20, -90, z) * sm(-40, 60, x) + 2.0 * sm(-20, -90, z)
    hills = np.maximum(n, 0) * 9.0 + np.maximum(m, 0) * 4.0
    inner = base + 1.0 + hills * sm(6, 30, d)
    outer = base + hills * sm(6, 30, d) + 11.0 * sm(26, 75, d) * (0.55 + b.nz(x, z, 50, 2))
    h = np.where(inside, inner, outer)
    # the river of chocolate and its lake
    g = sm(25, 14, np.abs(x - river_x(z))) * sm(-6, -30, z) * sm(2, 7, d + 6 * sm(-60, -90, z))
    g = np.maximum(g, sm(46, 24, np.hypot((x - 4 * S) * 0.85, z - 30 * S) + 12 * m) * sm(5, 14, d))
    # a moat of chocolate along the outer side of the west half and of the start, a bay by the start inside
    g = np.maximum(g, sm(4, 8, d) * sm(44, 28, d + 9 * m) * (~inside) * sm(-20, -55, x) * sm(-70, -35, z))
    g = np.maximum(g, sm(34, 18, np.hypot((x + 56 * S) * 0.8, z - 70 * S) + 8 * m) * sm(5, 10, d))
    g = np.maximum(g, sm(38, 20, np.hypot((x - 40 * S) * 0.8, z - 68 * S) + 10 * m) * sm(5, 10, d))
    g = np.maximum(g, sm(15, 6, np.abs(z - stream_z(x))) * sm(-10, -40, x))  # the stream under the waffle bridge
    g = np.maximum(g, sm(16, 8, np.abs(z - (10 + 14 * sm(-60, -20, x)) - 0.0)) * sm(-60, -40, x) * sm(10, -5, x) * sm(5, 12, d))
    return h * (1 - g) + (-3.0 + 0.8 * m) * g


def paint_land(b, a):
    p, nr = a["pos"], a["nrm"]
    y = p[:, 1]
    n = b.nz(p[:, 0], p[:, 2], 46, 1)
    m = b.nz(p[:, 0] + 77, p[:, 2] - 13, 30, 2)
    c = np.ones((len(p), 4))
    mint, pink, lilac = np.array((0.52, 0.93, 0.72)), np.array((1.0, 0.60, 0.78)), np.array((0.78, 0.66, 1.0))
    col = np.tile(mint, (len(p), 1))
    k = sm(0.02, 0.14, n)[:, None]
    col = col * (1 - k) + pink * k
    k = (sm(0.18, 0.30, m) * sm(0.1, -0.1, n))[:, None]
    col = col * (1 - k) + lilac * k
    # cut chocolate on the steep sides
    k = sm(0.78, 0.6, nr[:, 1])[:, None]
    col = col * (1 - k) + np.array((0.58, 0.34, 0.20)) * (1.0 + 0.25 * np.sin(y * 1.9))[:, None] * k
    # white icing caps on the hill tops, chocolate shores
    k = sm(21.0, 25.0, y + m * 3)[:, None]
    col = col * (1 - k) + np.array((1.0, 0.96, 0.94)) * k
    k = sm(2.6, 0.8, y + m)[:, None]
    col = col * (1 - k) + np.array((0.62, 0.36, 0.22)) * k
    c[:, :3] = col * (1.0 - 0.07 * sm(-0.3, 0.8, b.nz(p[:, 0], p[:, 2], 9, 2)))[:, None]
    c[:, 3] = 0
    return c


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
    R, W = C.HOT, C.WHITE_
    g0, g1 = b.gap
    carve(b, g0 + 3, g1 - 3, -3.5, 40.0, 2.6)
    b.auto_curbs(r, (1.0, 0.25, 0.55), (1.0, 0.97, 0.95))
    # icing edge of the cookie road: a wavy white band and a chocolate line
    for u in (-1, 1):
        b.line(r, g1, g0, lambda i, u=u: u * (r.w[i] - 0.45 - 0.16 * math.sin(i * 1.9)), 0.8, (1.0, 0.97, 0.93))
        b.line(r, g1, g0, lambda i, u=u: u * (r.w[i] - 1.35), 0.16, (0.45, 0.22, 0.09), lift=0.03)
    b.line(r, g1, g0, 0.0, 0.34, (1.0, 0.95, 0.90), dash=(2, 3))
    b.start_line(r, 0.0)
    x, y, z, yaw = r.point(1.2, 0)
    b.put("gate", lambda: PR.start_gate(r.w[0] + 1.6, C.HOT, C.SKY), x, z, y, yaw, r=4)
    k = 0
    for side in (-1, 1):
        for row in range(2):
            for i in range(11):
                s = -22 + i * 3.3 + rnd.uniform(-0.4, 0.4)
                x, y, z, yaw = r.point(s % r.length, side * (r.w[0] + 6.4 + row * 1.7))
                k += 1
                v = (k * 5 + row) % 6
                gy = float(b.land.height(x, z)[0])
                b.put("bear%d" % v, lambda v=v: C.gummy_bear(C.CANDY[v], v), x, z, gy + 0.8 + row * 0.8, yaw - 90 * side + rnd.uniform(-15, 15), 1.15, extra=lambda q: (0.0, 1.0), r=0.8)
                if i % 3 == 1:
                    cc = C.CREAM if row else C.PINK
                    b.put("seat%d" % row, lambda cc=cc: rbox((0, 0, 0), (1.7, 1.8, 10.0), 0.0, cc), x, z, gy + row * 0.8, yaw)
    # ---- barriers: marshmallows, gumdrops in the bends; wafer rails on the bridge
    kc = np.abs(r.curv)
    on_b = np.convolve(np.r_[kc[-8:], kc, kc[:8]] > 1 / 70, np.ones(15), "same")[8:-8] > 0
    for side in (-1, 1):
        solid = ~r.bridge & ~r.gap
        b._runs(r, solid & on_b, lambda a, c, s=side: b.along(r, a, c, s, 4.2, "gums%d" % (s + 1), lambda: C.gumrow(4.2, s + 2), 0.5, sharp=180))
        b._runs(r, solid & ~on_b, lambda a, c, s=side: b.along(r, a, c, s, 4.4, "marsh%d" % (s + 1), lambda: C.marshmallow(4.4, C.PINK if s < 0 else C.SKY), 0.5, sharp=60))
    a, c = b.bridge
    b.deck(r, a, c, lambda: C.candy_cane(3.0, 0.3, segs=14).move(0, -2.0, 0), lambda: PR.rope_fence(4.0, C.WAFER, C.CHERRY), color=C.WAFER2)
    # the ramp over the river: giant canes at both sides, rails of the take off
    g0, g1 = b.gap
    for s in (g0 - 14, g0 - 1, g1 + 4):
        i = r.i(s)
        for u in (-1, 1):
            x, y, z, yaw = r.point(s % r.length, u * (r.w[i] + r.sr[i] + 1.6))
            b.put("bigcane%d" % u, lambda u=u: C.candy_cane(9.0, 0.6), x, z, y - 0.5, yaw + (0 if u < 0 else 180), r=1.5)
    for k_, s in enumerate((g0 + 8, g0 + 20)):
        x, y, z, yaw = r.point(s % r.length, 0)
        for u in (-1, 1):
            xx, yy, zz, _ = r.point(s % r.length, u * 14.5)
            b.put("glollip%d" % k_, lambda k_=k_: C.lollipop(19.0, 3.6, C.CANDY[k_], C.WHITE_), xx, zz, -1.0, yaw + 90 * 0, r=3)
    # cliffs of the take off and the landing: chocolate blocks
    for s, face in ((g0, 1), (g1, -1)):
        for u in (-8, -4, 0, 4, 8):
            x, y, z, yaw = r.point((s + (-1.2 if face > 0 else 1.2)) % r.length, u)
            b.put("chocwall", lambda: rbox((0, -5.2, 0), (4.1, 9.6, 2.0), 0.45, C.CHOC2), x, z, y - 0.3, yaw, sharp=50)
            b.put("chocicing", lambda: rbox((0, 0, 0), (4.3, 0.9, 2.3), 0.3, C.PINK), x, z, y - 0.75, yaw, sharp=50)
    # ---- doughnut arches
    for k_, (s, col) in enumerate(((r.at(2, 6), C.HOT), (r.at(5, 6), C.CHOC), (r.at(8, -6), C.SKY), (r.at(14, 4), C.LILAC), (r.at(18, -6), C.MINT))):
        i = r.i(s)
        x, y, z, yaw = r.point(s, 0)
        half = r.w[i] + r.sr[i] + 0.4
        b.put("donut%d" % k_, lambda half=half, col=col, k_=k_: C.doughnut_arch(half, 2.3, col, k_), x, z, y - 0.3, yaw, sharp=60, r=3)
        for u in (-1, 1):
            b.spots.append((r.point(s, u * (half + 2))[0], r.point(s, u * (half + 2))[2], 4))
    # chevrons
    for s in (r.at(3, -14), r.at(3, 6), r.at(5, -8), r.at(6, 0), r.at(7, 0), r.at(13, -10), r.at(13, 10), r.at(15, -4), r.at(17, -8), r.at(17, 10)):
        i = r.i(s)
        side = 1 if r.curv[i] > 0 else -1
        x, y, z, yaw = r.point(s, side * (r.w[i] + r.sr[i] + 2.0))
        if not (r.bridge[i] or r.gap[i]):
            b.put("chev%d" % side, lambda q=side: (PR.chevron(C.HOT, W) if q < 0 else PR.chevron(C.HOT, W).mirror_x()), x, z, None, yaw + 180 - side * 24, r=1.6)
    # ---- the big sweets
    def beside(s, u, key, make, r_=4, yaw_off=0.0, scale=1.0, dy=-0.3, **kw):
        i = r.i(s)
        x, y, z, yaw = r.point(s % r.length, u)
        if not in_corridor([r], np.array([x]), np.array([z]), r_ * 0.5)[0] and b.free(x, z, r_ * 0.6):
            gy = float(b.land.height(x, z)[0])
            b.put(key, make, x, z, max(gy, -0.5) + dy, yaw + yaw_off, scale, r=r_, **kw)

    for s, u, v in ((r.at(1, 20), 22, 0), (r.at(4, 0), 24, 1), (r.at(7, 10), -22, 2), (r.at(12, 0), -23, 0), (r.at(16, 14), 24, 1), (r.at(19, 8), -24, 2), (r.at(9, -6), 26, 2)):
        cols = ((C.PINK, C.CREAM, C.LILAC), (C.CHOC2, C.CREAM, C.HOT), (C.MINT, C.PINK, C.SKY))[v]
        beside(s, u, "cake%d" % v, lambda v=v, cols=cols: C.cake(5.5, 3 if v != 1 else 2, cols, v == 2, v), 7)
    lol = ((C.HOT, C.WHITE_), (C.SKY, C.WHITE_), (C.ORANGE, C.LEMON), (C.LILAC, C.MINT))
    for n, (s, side, h) in enumerate(((r.at(1, -6), 1, 9), (r.at(1, 8), 1, 7), (r.at(3, 0), -1, 8), (r.at(4, -14), -1, 10), (r.at(4, 18), -1, 7), (r.at(6, 8), 1, 9), (r.at(7, -14), 1, 7),
                                      (r.at(9, 0), -1, 8), (r.at(9, 16), -1, 10), (r.at(12, -10), 1, 9), (r.at(12, 14), 1, 7), (r.at(14, -14), -1, 9), (r.at(17, 0), 1, 8), (r.at(18, 8), 1, 10), (r.at(19, 0), 1, 7))):
        i = r.i(s)
        v = n % 4
        beside(s, side * (r.w[i] + r.sr[i] + 3.6 + rnd.uniform(0, 2)), "lolli%d_%d" % (v, h % 2), lambda v=v, h=h: C.lollipop(6.6 + (h % 2) * 2.0, 2.0 + (h % 2) * 0.4, *lol[v]), 2.2, 90, rnd.uniform(0.9, 1.2))
    s, n = 14.0, 0
    while s < r.length:
        i = r.i(s)
        side = 1 if (n // 3) % 2 else -1
        if not (r.bridge[i] or r.gap[i]):
            beside(s, side * (r.w[i] + r.sr[i] + 2.2), "cane%d" % (n % 2), lambda n=n: C.candy_cane(5.6, 0.34, C.CHERRY if n % 2 == 0 else rgb("23b25a"), segs=15), 1.2, 0 if side < 0 else 180)
        n += 1
        s += 17.0
    # ---- scattered sweets
    def cup(x, z, y, d):
        v = rnd.randrange(3)
        b.put("cup%d" % v, lambda: C.cupcake(1.5, (C.PINK, C.MINT, C.CHOC2)[v], (C.SKY, C.HOT, C.LEMON)[v], v), x, z, y - 0.2, rnd.uniform(0, 360), rnd.uniform(0.8, 1.5))
    b.scatter(20, 2.6, cup, 2.0, 20, 0.6, 40)

    def tree(x, z, y, d):
        v = rnd.randrange(3)
        h = (6.5, 8.0, 9.5)[v]
        b.put("cotton%d" % v, lambda: C.cotton_tree(h, (C.PINK, rgb("8fd4ff"), rgb("c9a2ff"))[v], v + 2), x, z, y - 0.2, rnd.uniform(0, 360), rnd.uniform(0.85, 1.3))
    b.scatter(44, 3.0, tree, 5, 55, 0.6, 40)
    b.scatter(40, 1.2, lambda x, z, y, d: b.put("gum%d" % rnd.randrange(5), lambda v=rnd.randrange(5): C.gumdrop(0.9, C.CANDY[v]), x, z, y - 0.1, 0, rnd.uniform(0.7, 1.7)), 0.9, 18, 0.6, 40)
    b.scatter(14, 5.0, lambda x, z, y, d: b.put("jelly%d" % rnd.randrange(3), lambda v=rnd.randrange(3): C.jelly_hill(4.6, 4.0, (C.LILAC, C.ORANGE, rgb("59d84a"))[v]), x, z, y - 0.4, 0, rnd.uniform(0.6, 1.4)), 6, 40, 0.6, 40)
    b.scatter(16, 2.0, lambda x, z, y, d: b.put("wafer%d" % rnd.randrange(2), lambda v=rnd.randrange(2): C.wafer_stick(5.5, (C.CHOC, C.HOT)[v]), x, z, y - 0.2, rnd.uniform(0, 360), rnd.uniform(0.8, 1.4), pitch=rnd.uniform(-12, 12), roll=rnd.uniform(-12, 12)), 3, 25, 0.6, 40)
    b.scatter(10, 2.6, lambda x, z, y, d: b.put("choc", C.choc_bar, x, z, y - 0.3, rnd.uniform(0, 360), rnd.uniform(0.9, 1.5)), 3, 24, 0.6, 40)
    b.scatter(9, 1.6, lambda x, z, y, d: b.put("straw", lambda: C.strawberry(1.1), x, z, y - 0.15, rnd.uniform(0, 360), rnd.uniform(0.7, 1.5)), 1.5, 18, 0.6, 40)
    for s, u in ((r.at(2, -16), -18), (r.at(8, 4), -18), (r.at(13, 0), 17), (r.at(18, 16), -17)):
        beside(s, u, "cookie", lambda: C.cookie_prop(3.0), 4, 90, 1.0, -0.5)
    # sweets that stick out of the river
    for x, z, v in ((-2, -40, 0), (-32, -80, 1), (-4, -175, 2), (18, 34, 0), (-12, 16, 1), (-34, -175, 0), (30, 46, 2), (-10, -60, 1)):
        x, z = x * S, z * S
        if float(b.land.height(x, z)[0]) < 0 and not in_corridor([r], np.array([x]), np.array([z]), 3)[0]:
            if v == 0:
                b.put("marshfloat", lambda: C.marshmallow(3.4, C.PINK), x, z, 0.0, rnd.uniform(0, 360), 1.8)
            elif v == 1:
                b.put("strawf", lambda: C.strawberry(2.2), x, z, -1.4, rnd.uniform(0, 360), 1.0)
            else:
                b.put("cherryf", lambda: C.cherry(2.0), x, z, -0.6, rnd.uniform(0, 360), 1.0)
    # ---- far away
    b.put("castle", C.castle_cake, 20 * S, -285, -3, 0, 1.0, far=True, sharp=60)
    for k in range(10):
        a = k * 0.628 + 0.25
        if abs(math.sin(a) * 340 - 20) < 90 and math.cos(a) < -0.6:
            continue
        dist = 345 + 45 * math.sin(k * 2.1)
        v = k % 3
        b.put("peak%d" % v, lambda v=v: C.icecream_peak(68, 62 + v * 16, (C.PINK, rgb("9be8c8"), rgb("c9a2ff"))[v], v + 1), math.sin(a) * dist, math.cos(a) * dist, -4, k * 37, rnd.uniform(0.75, 1.15), far=True, sharp=50)
    for k in range(9):
        a = k * 0.7 + 0.1
        dist = 250 + 25 * math.sin(k * 3)
        v = k % 3
        b.put("flolli%d" % v, lambda v=v: C.lollipop(34, 11, *lol[v]), math.sin(a) * dist, math.cos(a) * dist, 0, math.degrees(a), rnd.uniform(0.7, 1.2), far=True)
    cotton = ((rgb("ffb8da"), rgb("ffeef8")), (rgb("b9d8ff"), rgb("f4fbff")), (rgb("d9c2ff"), rgb("fbf4ff")))
    for k in range(14):
        a = k * 0.45 + rnd.uniform(-0.15, 0.15)
        dist = rnd.uniform(300, 430)
        b.put("cloud%d" % (k % 3), lambda k=k: PR.cloud(k % 3 + 1, 62, cotton[k % 3]), math.sin(a) * dist, math.cos(a) * dist, rnd.uniform(75, 135), math.degrees(a), rnd.uniform(0.8, 1.5), far=True)
    for x, z, y, c in ((-60, -60, 46, 0), (90, 40, 42, 1), (-130, 110, 40, 2)):
        cs = [(C.HOT, C.LEMON, W), (C.SKY, C.MINT, W), (C.LILAC, C.PINK, W)][c]
        b.put("bal%d" % c, lambda cs=cs: PR.balloon(*cs), x, z, y, c * 40, 1.5, far=True)
    # ---- simulation
    for s, u in ((r.at(1, 20), -3.0), (r.at(4, 6), 3.0), (r.at(9, 8), 0.0), (r.at(13, -4), -2.5), (r.at(18, 18), 3.0)):
        b.pad(s, u)
    b.box_row(r.at(2, -20))
    b.box_row(r.at(8, 0))
    b.box_row(r.at(14, 18), (-4.5, -1.5, 1.5, 4.5))
    b.coin_row(r.at(0, 24), 4, 5)
    b.coin_row(r.at(3, 6), -4, 6, du=0.5)
    b.coin_row(r.at(6, -4), 3, 5)
    b.coin_row(g1 + 20, -1.5, 6, 3.4)
    b.coin_row(r.at(12, 6), 4, 5)
    b.coin_row(r.at(15, 14), -3, 5)
    b.coin_row(r.at(17, 6), 3, 6, du=-0.8)
    for s, u0, u1, period, phase, model, style, rad, roll in (
            (r.at(1, 4), -7.0, 1.0, 6.0, 0.0, "jellybear", "walk", 1.3, None),
            (r.at(12, 18), 7.0, -1.0, 6.4, 0.3, "jellybear2", "walk", 1.3, None),
            (r.at(4, 14), -4.0, -1.0, 4.8, 0.2, "sweetball", "roll", 1.6, 44)):
        m = dict(s=s, u0=u0, u1=u1, period=period, phase=phase, r=rad, model=model, style=style, hit="flip" if style == "roll" else "spin", size=1.0)
        if roll:
            m["roll"] = roll
        b.movers.append(m)
