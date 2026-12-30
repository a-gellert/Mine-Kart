"""Lagoon: a sunny island, a pier with a jump, the jaws of a giant shark."""
import math

import numpy as np

import props as PR
from geo import *  # noqa: F403
from tracklib import OPEN, WALL, sm

POINTS = [  # x, z, y, half width
    (-62, 66, 3.2, 9.0), (0, 68, 3.2, 9.0), (62, 62, 3.4, 9.0), (112, 40, 4.0, 8.5), (132, -4, 6.0, 8.0), (112, -48, 9.0, 8.0),
    (66, -64, 11.0, 8.0), (30, -40, 10.0, 8.0), (-4, -14, 8.0, 8.0), (-44, -36, 6.0, 8.0), (-66, -86, 4.2, 8.0), (-112, -100, 3.6, 7.5),
    (-150, -66, 3.4, 7.5), (-154, -8, 3.4, 7.5), (-128, 46, 3.2, 8.5),
]
THEME = dict(
    seed=4, scale=1.22, shoulder=5.0, blend=15, margin=66,
    tex=dict(below="beach", land="grass", side="sand"), surfaces=["asphalt", "wood"], tile_road=5.0, tile_land=5.0,
    road_tint=(1.0, 0.99, 0.97),
    water=dict(y=0.0, color=(0.10, 0.62, 0.72)),
    light=dict(sun=(-0.55, 0.62, 0.46), sun_power=6.2, sun_color=(1.0, 0.93, 0.80), sun_size=1.0, sky_top=(0.22, 0.50, 1.0), sky_low=(0.75, 0.90, 1.0), sky_power=0.62),
    exposure=0.80, sat=1.12,
)


def shape(b):
    r = b.r
    a, z = r.at(11, -26), r.at(12, 26)          # the pier
    b.pier = (a, z)
    i = r.span(a, z)
    r.bridge[i] = True
    r.surf[i] = 1
    r.sl[i] = r.sr[i] = 0.5
    r.drop[i] = 0.0
    r.tilt[i] = 0
    r.y[i] = 3.9
    r.y[:] = np.convolve(np.concatenate([r.y[-6:], r.y, r.y[:6]]), np.hanning(13)[1:-1] / np.hanning(13)[1:-1].sum(), "same")[6:-6]
    g0 = r.at(11, 24)
    b.gap = (g0, g0 + 11)
    r.gap[r.span(g0 + 1, g0 + 10)] = True
    b.ramp(g0 - 9.0, 9.0, 1.5, -r.w[r.i(g0)], r.w[r.i(g0)])


def relief(b, x, z, d, inside):
    n = b.nz(x, z, 38, 3)
    hill = 4.0 + 5.5 * n + 7.0 * sm(10, 45, d)
    # inside the loop: green hills, a lagoon in the middle of the west side
    lag = sm(62, 30, np.hypot(x + 112, (z + 26) * 0.8))
    inner = hill * (1 - lag) + (-3.0) * lag
    outer = 3.0 + 1.4 * n - 10.0 * sm(9, 44, d)
    east = sm(60, 130, x) * sm(40, -40, z) * sm(8, 20, d) * sm(60, 34, d)
    outer = outer + east * (9 + 5 * n)
    return np.where(inside, inner, outer)


def paint_land(b, a):
    p, nr = a["pos"], a["nrm"]
    y = p[:, 1]
    n = b.nz(p[:, 0], p[:, 2], 14, 3)
    d, _ = b.land.edge(p[:, 0], p[:, 2])
    sand = np.maximum(sm(3.4, 1.9, y + n * 0.8), sm(5.5, 1.0, d + n * 3.0))
    sand = np.maximum(sand, sm(0.80, 0.62, nr[:, 1]) * 0.7)
    c = np.ones((len(p), 4))
    c[:, :3] = (1.0 - 0.16 * sm(-0.3, 0.8, n))[:, None]
    wet = sm(0.9, 0.1, y)
    c[:, :3] *= (1 - 0.22 * wet)[:, None]
    c[:, 3] = sand
    return c


def decorate(b):
    r, rnd = b.r, b.rnd
    R, W = PR.RED, PR.WHITE_
    b.auto_curbs(r, (0.95, 0.20, 0.22), (0.97, 0.97, 0.97))
    for u in (-1, 1):
        b.line(r, 0, r.length, lambda i, u=u: u * (r.w[i] - 0.75), 0.22, (0.96, 0.96, 0.94))
    b.line(r, 0, r.length, 0.0, 0.24, (0.98, 0.86, 0.35), dash=(2, 3))
    b.start_line(r, 0.0)
    # start: gate, stands with fans, flags
    x, y, z, yaw = r.point(1.2, 0)
    b.put("gate", lambda: PR.start_gate(r.w[0] + 1.6, R, PR.YEL), x, z, y, yaw, r=4)
    k = 0
    for side in (-1, 1):
        for row in range(3):
            for i in range(15):
                s = -26 + i * 2.6 + rnd.uniform(-0.5, 0.5)
                u = side * (r.w[0] + 6.8 + row * 1.5)
                x, y, z, yaw = r.point(s % r.length, u)
                k += 1
                c = PR.GAY[(k * 5 + row) % 8]
                b.put("fan%d" % (k % 12), lambda c=c, k=k: PR.fan(c, k), x, z, None if row == 0 else float(b.land.height(x, z)[0]) + row * 0.35, yaw - 90 * side + rnd.uniform(-15, 15) + 180 * (side > 0) * 0, 1.15,
                      extra=lambda v: (0.0, 1.0), r=0.8)
    for s, side in ((-34, 1), (-22, -1), (14, 1), (14, -1)):
        x, y, z, yaw = r.point(s % r.length, side * (r.w[0] + 10.5))
        b.put("pen", lambda: PR.pennants(10, 11, 4.6), x, z, None, yaw + 90, r=1)
    # barriers: inflatable where the road bends, rope along the pier
    pa, pz = b.pier
    kc = np.abs(r.curv)
    lim = kc > 1 / 75
    for side in (-1, 1):
        on = np.convolve(np.r_[lim[-8:], lim, lim[:8]].astype(float), np.ones(17), "same")[8:-8] > 0
        on &= ~r.bridge
        b._runs(r, on, lambda a, c, s=side: b.along(r, a, c, s, 4.0, "bump", lambda: PR.bumper(4.0, R, W), 0.45, sharp=180))
        rest = ~on & ~r.bridge
        b._runs(r, rest, lambda a, c, s=side: b.along(r, a, c, s, 4.0, "rope", lambda: PR.rope_fence(4.0), 0.3, sharp=180))
    g0, g1 = b.gap
    b.deck(r, pa, g0, PR.pier_post, lambda: PR.rope_fence(4.0))
    b.deck(r, g1, pz, PR.pier_post, lambda: PR.rope_fence(4.0))
    # chevrons on the outside of the sharp bends
    for s in (r.at(4, -6), r.at(4, 14), r.at(6, 2), r.at(6, 18), r.at(9, -2), r.at(9, 12), r.at(12, 20), r.at(14, 4), r.at(14, 20), r.at(3, 12)):
        i = r.i(s)
        side = 1 if r.curv[i] > 0 else -1
        x, y, z, yaw = r.point(s, side * (r.w[i] + r.sr[i] + 1.8))
        b.put("chev%d" % side, lambda q=side: (PR.chevron(R, W) if q < 0 else PR.chevron(R, W).rot(ry=0).mirror_x()), x, z, None, yaw + 180 - side * 24, r=1.6)
    # the shark over the road
    s = r.at(13, 6)
    i = r.i(s)
    x, y, z, yaw = r.point(s, 0)
    b.put("shark", lambda: PR.shark_arch(r.w[i] * 2 + 6.5, 8.6), x, z, y, yaw + 180, sharp=60, r=11)
    # beach life
    for q in range(26):
        pass
    def beach(x, z, y, d):
        k = rnd.randrange(10)
        yaw = rnd.uniform(0, 360)
        c = PR.GAY[rnd.randrange(8)]
        cn = "%.2f" % c[0] + "%.2f" % c[1]
        if k < 5:
            b.put("umb" + cn, lambda: PR.umbrella(c), x, z, y, yaw)
            for dx in (-0.9, 0.9):
                a = math.radians(yaw)
                b.put("lng" + cn, lambda: PR.lounger(c), x + math.cos(a) * dx, z - math.sin(a) * dx, None, yaw)
        elif k < 7:
            b.put("ball", PR.ball, x, z, y, yaw, rnd.uniform(0.9, 1.6))
        elif k < 9:
            for j in range(3):
                c2 = PR.GAY[(rnd.randrange(8))]
                b.put("surf%d" % (j + rnd.randrange(3) * 3), lambda: PR.surfboard(c, c2), x + j * 0.9, z + j * 0.2, None, yaw + rnd.uniform(-8, 8), rnd.uniform(0.9, 1.1), sink=0.15)
        else:
            b.put("crate", PR.crate, x, z, y, yaw)
    b.scatter(34, 2.4, beach, 2.5, 22, 1.0, 3.6)
    huts = [(PR.ORANGE, 1), (PR.TEAL, 2), (PR.PINK, 3), (rgb("6fb7ff"), 4)]
    def hut(x, z, y, d):
        c, q = huts[rnd.randrange(4)]
        i = ((r.x - x) ** 2 + (r.z - z) ** 2).argmin()
        yaw = math.degrees(math.atan2(r.x[i] - x, r.z[i] - z))
        b.put("hut%d" % q, lambda: PR.hut(c), x, z, y + 0.5, yaw, 1.15)
    b.scatter(9, 5.0, hut, 4.0, 20, 1.2, 9)
    for s, u in ((40, 19), (r.at(14, 30), -20)):
        x, y, z, yaw = r.point(s % r.length, u)
        if b.free(x, z, 3):
            b.put("kiosk", PR.kiosk, x, z, None, yaw - 90, 1.15, r=3.4)
    x, y, z, yaw = r.point(r.at(5, 6), r.w[0] + 26)
    b.put("lighthouse", PR.lighthouse, x, z, None, yaw + 90, 1.25, r=6)
    # palms: near the road first, then everywhere on the sand and the hills
    hs = [(7.2, 1.7, 1), (8.6, 2.4, 2), (6.4, 1.0, 3), (9.4, 2.9, 4)]
    def palm(x, z, y, d):
        h, l, q = hs[rnd.randrange(4)]
        b.put("palm%d" % q, lambda: PR.palm(h, l, q), x, z, y - 0.15, rnd.uniform(0, 360), rnd.uniform(1.15, 1.6), extra=PR.palm_sway(h), sharp=180)
    b.shade_row(THEME["light"]["sun"], 17, palm, 2.0)
    b.scatter(24, 2.6, palm, 0.2, 7, 1.3, 14)
    b.scatter(46, 3.4, palm, 8, 60, 1.6, 20)
    fl = [[PR.PINK, W], [PR.YEL, PR.ORANGE], [PR.VIOLET, PR.PINK], [PR.RED, PR.YEL]]
    b.scatter(60, 1.5, lambda x, z, y, d: b.put("bush%d" % (rnd.randrange(4)), lambda q=rnd.randrange(4): PR.bush(1.25, q + 1, flowers=fl[q]), x, z, y - 0.1, rnd.uniform(0, 360), rnd.uniform(0.7, 1.4),
              extra=lambda v: (v.y * 0.10, 0.5)), 1.5, 34, 3.0, 20)
    b.scatter(90, 0.7, lambda x, z, y, d: b.put("tuft%d" % rnd.randrange(3), lambda q=rnd.randrange(3): PR.tuft(1.0, q + 1), x, z, y - 0.04, rnd.uniform(0, 360), rnd.uniform(0.8, 1.6),
              extra=lambda v: (v.y * 0.25, 0.3)), 0.8, 16, 2.6, 20)
    sandy = (rgb("9d8265"), rgb("f0d9ac"))
    b.scatter(40, 1.6, lambda x, z, y, d: b.put("rock%d" % rnd.randrange(4), lambda q=rnd.randrange(4): PR.rock(1.0, q + 1, sandy), x, z, y - 0.3, rnd.uniform(0, 360), rnd.uniform(0.7, 2.4)), 2.0, 50, -1.2, 20)
    b.scatter(9, 6, lambda x, z, y, d: b.put("cliff%d" % rnd.randrange(3), lambda q=rnd.randrange(3): PR.cliff(12, 9, q + 1, sandy), x, z, y - 1.2, rnd.uniform(0, 360), rnd.uniform(0.8, 1.3)), 9, 50, 4, 20)
    # on the water and far away
    for x, z, yaw, c in ((-205, 40, 30, R), (-60, 150, 110, PR.TEAL), (90, 145, 60, PR.ORANGE), (205, 60, 200, PR.VIOLET), (-140, -45, 10, PR.YEL), (60, -160, 80, PR.PINK)):
        b.put("boat%.2f" % c[0], lambda c=c: PR.sailboat(c, (W, c)), x, z, 0.1, yaw, 1.35, far=True)
    for k in range(9):
        a = k * 0.698 + 0.3
        q = 330 + 90 * math.sin(k * 2.1)
        if k == 4:
            b.put("volc", lambda: PR.volcano(120, 92), math.sin(a) * 430, math.cos(a) * 430, -2, 0, far=True)
        else:
            b.put("isl%d" % (k % 3), lambda k=k: PR.island(46, 20, k % 3 + 1), math.sin(a) * q, math.cos(a) * q, -1, k * 50, rnd.uniform(0.7, 1.3), far=True, sharp=180)
    for k in range(13):
        a = k * 0.483 + rnd.uniform(-0.12, 0.12)
        q = rnd.uniform(300, 420)
        b.put("cloud%d" % (k % 4), lambda k=k: PR.cloud(k % 4 + 1, 60), math.sin(a) * q, math.cos(a) * q, rnd.uniform(75, 125), math.degrees(a) + rnd.uniform(-20, 20), rnd.uniform(0.8, 1.5), far=True)
    for x, z, y, c in ((-20, -100, 42, 0), (90, 10, 48, 1), (-120, 90, 40, 2)):
        cs = [(R, PR.YEL, W), (PR.BLUE, PR.TEAL, W), (PR.VIOLET, PR.PINK, W)][c]
        b.put("bal%d" % c, lambda cs=cs: PR.balloon(*cs), x, z, y, c * 40, 1.5, far=True)
    # simulation
    L = r.length
    b.pad(r.at(2, 10), 3.0)
    b.pad(r.at(7, -14), -3.0)
    b.pad(r.at(10, -20), 0.0)
    b.pad(r.at(13, 34), -3.5)
    b.box_row(r.at(3, -34))
    b.box_row(r.at(8, -8))
    b.box_row(r.at(13, -20), (-4.5, -1.5, 1.5, 4.5))
    b.coin_row(r.at(1, 0), -4, 6)
    b.coin_row(r.at(4, -10), 5, 5)
    b.coin_row(r.at(5, 20), -4, 6, du=0.6)
    b.coin_row(r.at(7, 18), 4, 6, du=-1.2)
    b.coin_row(r.at(9, 10), 4.5, 5)
    b.coin_row(b.gap[0] - 2, 0, 5, 3.4)
    b.coin_row(r.at(14, 0), 4, 6)
