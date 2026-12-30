"""Night city by the sea: roofs and highways, a harbour with reflections, a tunnel of running rings, a leap from roof to roof."""
import math

import numpy as np

import props as PR
import props_mine as M
import props_neon as N
from geo import *  # noqa: F403
from tracklib import OPEN, WALL, sm

POINTS = [  # x, z, y, half width
    (-40, 130, 8, 9.0), (30, 130, 8, 9.0), (95, 128, 8, 9.0), (138, 100, 9, 8.5), (142, 54, 12, 8.0), (118, 16, 15, 8.0),
    (120, -28, 18, 8.0), (146, -74, 21, 8.0), (134, -118, 23, 8.5), (82, -136, 24, 8.5), (30, -122, 22.5, 9.0), (-30, -106, 18, 9.0),
    (-74, -120, 15, 8.0), (-126, -116, 13, 8.0), (-147, -71, 12, 8.0), (-124, -36, 11, 8.0), (-92, -11, 10, 8.0), (-87, 24, 10, 8.0),
    (-112, 56, 10, 8.0), (-125, 96, 9, 8.0), (-102, 126, 8, 9.0),
]
THEME = dict(
    cells=dict(light=0.5, rail=0.5),
    seed=23, scale=0.93, shoulder=2.2, blend=3.5, margin=60, bank=1.1, fine=4.5,
    tex=dict(below="neon", land="city", side="neon"), surfaces=["wetroad", "neon"], tile_road=11.0, tile_land=6.0,
    road_tint=(0.95, 0.96, 1.0),
    water=dict(y=0.0, color=(0.05, 0.05, 0.20), material="harbor"),
    light=dict(sun=(0.56, 0.27, -0.78), sun_power=2.6, sun_color=(0.66, 0.74, 1.0), sun_size=3.0, sky_top=(0.30, 0.24, 0.95), sky_low=(0.62, 0.30, 0.90), sky_power=1.15,
               ground=(0.25, 0.12, 0.45)),
    exposure=0.95, sat=1.18, glow=2.0,
)
GAP = 30.0


def shape(b):
    r = b.r
    r.el[:] = r.er[:] = WALL

    def bridge(a, z, surf=1):
        i = r.span(a, z)
        r.bridge[i] = True
        r.surf[i] = surf
        r.sl[i] = r.sr[i] = 0.6
        r.drop[i] = 0.0

    # the leap from roof to roof: the landing roof is lower, the kart glides
    g0 = r.at(10, -12)
    y0 = float(r.y[r.i(g0)])
    for i in range(r.n):
        q = (r.s[i] - g0 + r.length / 2) % r.length - r.length / 2
        if -45 <= q <= 0:
            r.y[i] = y0 + (r.y[i] - y0) * float(sm(15, 45, -q))
        elif 0 < q <= GAP:
            r.y[i] = y0 - 4.5 * q / GAP
        elif GAP < q <= GAP + 60:
            r.y[i] = (y0 - 4.5) * (1 - float(sm(GAP + 20, GAP + 60, q))) + r.y[i] * float(sm(GAP + 20, GAP + 60, q))
    r.tilt[r.span(g0 - 30, g0 + GAP + 30)] = 0
    # the high road over the harbour and the two roofs
    b.sky_road = (r.at(7, -12), g0)
    b.landing = (g0, g0 + GAP + 34)
    bridge(b.sky_road[0], g0, 0)
    bridge(g0 - 34, g0 + GAP + 34, 1)
    r.gap[r.span(g0 + 1, g0 + GAP - 1)] = True
    b.gap = (g0, g0 + GAP)
    b.ramp(g0 - 11.0, 11.0, 2.3, -r.w[r.i(g0)], r.w[r.i(g0)], c1=N.VIOLET, c2=N.CYAN, kind=2)
    b.tunnel = (r.at(13, 22), r.at(13, 22) + 84.0)


def relief(b, x, z, d, inside):
    n = b.nz(x, z, 40, 2)
    city = 3.0 + 0.6 * n
    # the sea: outside the loop to the south and the east, and a canal under the leap
    sea = np.where(inside, 0.0, np.maximum(sm(-35, -75, z), sm(150, 172, x) * sm(70, 30, z)))
    sea = np.maximum(sea, sm(34, 20, np.hypot(x - 14, z + 112)))
    sea = np.maximum(sea, sm(40, 26, np.hypot(x - 20, z + 45)) * sm(8, 14, d))  # a basin inside the loop
    return city * (1 - sea) - 4.5 * sea


def paint_land(b, a):
    p, nr = a["pos"], a["nrm"]
    n = b.nz(p[:, 0], p[:, 2], 19, 2)
    d, _ = b.land.edge(p[:, 0], p[:, 2])
    c = np.ones((len(p), 4))
    c[:, :3] = (1.0 - 0.18 * sm(-0.3, 0.8, n))[:, None]
    c[:, 3] = np.maximum(sm(0.85, 0.6, nr[:, 1]), sm(3.5, 0.5, d))
    return c


def decorate(b):
    r, rnd = b.r, b.rnd
    g0, g1 = b.gap
    t0, t1 = b.tunnel
    in_tunnel = lambda s, pad=0.0: (s - t0 + pad) % r.length < t1 - t0 + 2 * pad
    on_road = lambda x, z, pad: bool((((r.x - x) ** 2 + (r.z - z) ** 2) < (r.w + pad) ** 2).any())

    # ---- paint and glowing edges: magenta on the left, cyan on the right
    for u in (-1, 1):
        b.line(r, 0, r.length, lambda i, u=u: u * (r.w[i] - 0.85), 0.24, (0.96, 0.97, 1.0))
    b.line(r, 0, r.length, 0.0, 0.3, (1.0, 0.86, 0.25), dash=(2, 3))
    for side, col in ((-1, N.MAGENTA), (1, N.CYAN)):
        M.road_strip(b, r, 0, r.length, lambda i, s=side: s * (r.w[i] - 0.05), 0.5, col, lift=0.08)
        M.road_strip(b, r, 0, r.length, lambda i, s=side: s * (r.w[i] + r.sl[i] - 0.25), 0.16, col, lift=0.09)
    b.start_line(r, 0.0)
    for side, col in ((-1, N.MAGENTA), (1, N.CYAN)):
        on = ~r.gap
        name = "rail%d" % side
        b._runs(r, on, lambda a, c, s=side, col=col, name=name: b.along(r, a, c, s, 8.0, name, lambda: N.rail(8.0, col), 0.2, sharp=40))

    # ---- the high road and the roofs: sides, pillars with lights
    a, z = b.sky_road
    b.deck(r, a, g0, None, None, depth=1.6, color=rgb("4a4496"))
    b.deck(r, g1, b.landing[1], None, None, depth=1.6, color=rgb("4a4496"))

    def pillar(s, col):
        x, y, zz, yaw = r.point(s % r.length, 0)
        g = rbox((0, -18, 0), (3.2, 32.8, 3.2), 0.0, rgb("39357a"))
        for k in range(5):
            g += rbox((0, -4.0 - k * 5.0, 0), (3.35, 0.45, 3.35), 0.0, col, GLOW)
        b.batch.add(arrays(g, 30, extra=lambda v: (-1.0, ((v.y * 0.05) % 1.0) * 0.9)), mat(x, y, zz, yaw))
    s, k = a + 8, 0
    while (g0 - s) % r.length > 8 and (s - a) % r.length < (g0 - a) % r.length:
        pillar(s, N.NEONS[k % 2])
        s += 22.0
        k += 1
    for s in (g0 - 3, g1 + 3, g1 + 24):
        pillar(s, N.YELLOW)
    # the faces of the two roofs: lit windows under the leap, warning lamps at the edge
    for s, sg in ((g0, 1), (g1, -1)):
        x, y, zz, yaw = r.point(s % r.length, 0)
        i = r.i(s)
        w = r.w[i] + 0.6
        b.put("face%d" % (sg > 0), lambda w=w, sg=sg: N.tower(w * 2, 1.0, 1.2, N.CYAN if sg > 0 else N.MAGENTA, 4), x - r.fx[i] * sg * 0.8, zz - r.fz[i] * sg * 0.8, y - 2.2, yaw)
        for side in (-1, 1):
            x, y, zz, yaw = r.point(s % r.length, side * (w + 0.5))
            M.add_geo(b, ellipsoid((x, y + 2.0, zz), (0.55, 0.55, 0.55), 8, 6, N.YELLOW, GLOW) + tube([(x, y - 0.5, zz), (x, y + 1.6, zz)], 0.18, 5, N.STEEL), 0.25 * side)
    for side in (-1, 1):  # light along the sides of the ramp
        for k in range(7):
            x, y, zz, yaw = r.point((g0 - 11.0 + k * 1.7) % r.length, side * (r.w[r.i(g0)] + 0.25))
            h = 2.3 * (k * 1.7 / 11.0) ** 1.15
            M.add_geo(b, ellipsoid((x, y + h + 0.35, zz), (0.4, 0.4, 0.4), 6, 4, N.YELLOW, GLOW), -k / 7.0)
    for ds in (8.0, 16.0, 24.0):  # arrows of light in the air show the way over the gap
        x, y, zz, yaw = r.point((g0 + ds) % r.length, 0)
        for side in (-1, 1):
            x2, y2, z2, _ = r.point((g0 + ds) % r.length, side * 12.0)
            b.put("hoop%d" % int(ds), lambda: torus((0, 0, 0), 1.6, 0.3, 14, 5, N.YELLOW, GLOW).rot(rx=90), x2, z2, y + 5.0 - ds * 0.1, yaw, extra=lambda v, ds=ds: (-1.0, (ds / 24.0) % 1.0 * 0.9))
    x, y, zz, yaw = r.point((g0 + 14) % r.length, 0)
    M.lamp(x, y + 6, zz, N.CYAN, 2500)

    # ---- the start: a gate and terraces with fans
    x, y, z, yaw = r.point(1.2, 0)
    b.put("gate", lambda: PR.start_gate(r.w[0] + 1.6, N.VIOLET, N.CYAN), x, z, y, yaw, r=4)
    k = 0
    for side in (-1, 1):
        for i in range(4):
            x, y, z, yaw = r.point((-21 + i * 14.2) % r.length, side * (r.w[0] + 7.6))
            b.put("stand%d" % side, lambda side=side: N.stand_block(N.MAGENTA if side < 0 else N.CYAN), x, z, y, yaw + (0 if side > 0 else 180), r=7)
        for row in range(2):
            for i in range(13):
                s = (-23 + i * 2.9 + rnd.uniform(-0.4, 0.4)) % r.length
                x, y, z, yaw = r.point(s, side * (r.w[0] + 5.6 + row * 2.2))
                k += 1
                c = PR.GAY[(k * 5 + row) % 8]
                b.put("fan%d" % (k % 8), lambda c=c, k=k: PR.fan(c, k), x, z, r.point(s, 0)[1] - 0.2 + row * 1.2, yaw - 90 * side + rnd.uniform(-15, 15), 1.15, extra=lambda v: (0.0, 1.0))
    for s, side in ((-18, 1), (6, -1), (24, 1)):
        x, y, z, yaw = r.point(s % r.length, side * (r.w[0] + 3.0))
        M.lamp(x, y + 8.0, z, rgb("fff0ff"), 1300)

    # ---- street lamps: pools of coloured light on the wet road
    s, k = 34.0, 0
    while s < r.length - 24:
        side = 1 if k % 2 else -1
        i = r.i(s)
        col = (N.CYAN, N.MAGENTA, rgb("ffd08a"), N.VIOLET)[k % 4]
        if not (r.gap[i] or in_tunnel(s, 4)):
            x, y, z, yaw = r.point(s, side * (r.w[i] + r.sl[i] + 0.7))
            b.put("lamp%d" % (k % 4), lambda col=col: N.lamp_post(col), x, z, y, yaw + (0 if side > 0 else 180))
            lx, ly, lz, _ = r.point(s, side * (r.w[i] - 2.5))
            M.lamp(lx, ly + 5.0, lz, col, 1700)
        s += 18.0
        k += 1

    # ---- the tunnel of running rings
    s, k = t0, 0
    while s <= t1 + 0.1:
        x, y, z, yaw = r.point(s % r.length, 0)
        i = r.i(s)
        half = r.w[i] + r.sl[i] + 0.5
        col, inner = ((N.MAGENTA, N.VIOLET), (N.CYAN, N.VIOLET), (N.YELLOW, N.MAGENTA))[k % 3]
        g = N.ring_arch(half, col, inner, 1.5)
        b.batch.add(arrays(g, 50, extra=lambda v, k=k: (-1.0, ((-k * 0.17) % 1.0) * 0.9)), mat(x, y, z, yaw))
        if k % 2 == 0:
            M.lamp(x, y + 8.0, z, col, 900)
        k += 1
        s += 6.0
    # dark panels of the tube between the rings
    steps = int((t1 - t0) / 3.0)
    for a0, a1 in ((0.55, 0.95), (1.25, 1.87), (2.19, 2.59)):
        g = Geo()
        for j in range(steps + 1):
            sa = t0 + (t1 - t0) * j / steps
            x, y, z, _ = r.point(sa % r.length, 0)
            i = r.i(sa)
            R = math.hypot(r.w[i] + r.sl[i] + 0.5, 1.5) + 1.6
            for ang in (a0, a1):
                u = -math.cos(ang) * R
                g.v.append(V(x + r.rx[i] * u, y + 1.5 + math.sin(ang) * R, z + r.rz[i] * u))
        for j in range(steps):
            g.f.append(((j * 2, j * 2 + 1, j * 2 + 3, j * 2 + 2), rgb("2a2866") if (j // 2) % 2 else rgb("37307a"), MATTE))
        idx = g.f[0][0]
        nrm = (g.v[idx[1]] - g.v[idx[0]]).cross(g.v[idx[2]] - g.v[idx[0]])
        x, y, z, _ = r.point(t0 % r.length, 0)
        if (V(x, y + 2, z) - g.v[idx[0]]).dot(nrm) < 0:
            g.f = [(tuple(reversed(i)), c, q) for i, c, q in g.f]
        M.add_geo(b, g)

    # ---- glowing loops over the road
    def arch(s, col, inner, cy=3.0, extra=1.4):
        x, y, z, yaw = r.point(s % r.length, 0)
        i = r.i(s)
        half = r.w[i] + r.sl[i] + extra
        g = N.ring_arch(half, col, inner, cy)
        b.batch.add(arrays(g, 50, extra=lambda v: (-1.0, ((math.atan2(v.x, v.y - cy) * 0.6) % 1.0) * 0.9)), mat(x, y, z, yaw))
    for k, s in enumerate((r.at(2, -10), r.at(2, 4), r.at(2, 18))):
        arch(s, N.NEONS[k % 3], N.NEONS[(k + 1) % 3])
    arch(r.at(8, -4), N.YELLOW, N.MAGENTA, 4.0)
    arch(r.at(17, 4), N.CYAN, N.MAGENTA, 3.0)

    # ---- landmarks: the wheel of lights, holograms, signs
    def beside(s, off, side):
        i = r.i(s)
        x, y, z, yaw = r.point(s % r.length, side * (r.w[i] + r.sl[i] + off))
        return x, y, z, yaw

    def look_at(x, z, s):
        px, _, pz, _ = r.point(s % r.length, 0)
        return math.degrees(math.atan2(px - x, pz - z))

    def outer(s):
        return 1 if r.curv[r.i(s)] > 0 else -1

    # the wheel stands behind the first bend, seen along the whole start straight
    wx, wz = r.point(r.at(3, 0), 0)[0] + 62, r.point(r.at(3, 0), 0)[2] + 8
    b.put("wheel", lambda: N.wheel(31.0, 16), wx, wz, 46.0, -90, extra=N.around(), far=False)
    b.spots.append((wx, wz, 32))
    # a second, smaller one in the harbour
    b.put("wheel2", lambda: N.wheel(19.0, 12), 30, -235, 25.0, 8, extra=N.around(), far=True)

    for s, off, side, kind in ((r.at(1, 10), 15, -1, "star"), (r.at(4, 6), 11, None, "heart"), (r.at(6, -10), 12, 1, "palm"), (r.at(9, 4), 10, -1, "banana"),
                               (r.at(12, 4), 12, -1, "bolt"), (r.at(14, 8), 11, None, "paw"), (r.at(16, 6), 10, None, "star"), (r.at(19, 0), 11, None, "heart"),
                               (r.at(17, -16), 10, 1, "banana"), (r.at(5, 0), 12, None, "bolt"), (r.at(20, -6), 14, -1, "paw"), (r.at(11, 40), 12, 1, "palm")):
        side = side or outer(s)
        x, y, z, yaw = beside(s, off, side)
        if on_road(x, z, 5):
            continue
        face = look_at(x, z, s - 30)
        b.put("sign_" + kind, lambda kind=kind: N.sign(kind, N.CYAN if kind in ("heart", "paw", "star") else N.MAGENTA), x, z, y - 3.0, face, extra=N.M.running(0.09))
        b.spots.append((x, z, 6))
        M.lamp(x + math.sin(math.radians(face)) * 4, y + 5, z + math.cos(math.radians(face)) * 4, N.NEONS[len(kind) % 4], 700)
    for s, off, side, kind in ((r.at(7, 4), 14, None, "star"), (r.at(15, 0), 16, None, "heart"), (r.at(0, 30), 22, -1, "paw"), (r.at(11, 14), 16, -1, "bolt")):
        side = side or outer(s)
        x, y, z, yaw = beside(s, off, side)
        if not on_road(x, z, 5):
            b.put("holo_" + kind, lambda kind=kind: N.hologram(kind), x, z, max(y - 4.0, 4.0), look_at(x, z, s - 30), extra=N.M.running(0.16))
            b.spots.append((x, z, 6))
    # chevrons of light on the sharp bends
    for s in (r.at(3, -8), r.at(3, 8), r.at(4, 8), r.at(5, 8), r.at(7, 2), r.at(8, 6), r.at(14, -6), r.at(14, 10), r.at(16, 0), r.at(18, -4), r.at(19, 6)):
        i = r.i(s)
        side = 1 if r.curv[i] > 0 else -1
        x, y, z, yaw = r.point(s, side * (r.w[i] + r.sr[i] + 0.9))
        if not in_tunnel(s, 3):
            g = PR.chevron(N.MAGENTA, PR.WHITE_)
            g.f = [(idx, c, GLOW) for idx, c, _ in g.f]
            g = g.mirror_x() if side > 0 else g
            b.put("chev%d" % side, lambda g=g: g.copy(), x, z, y + 0.2, yaw + 180 - side * 24, extra=N.M.running(0.3), r=1.6)

    # ---- the harbour: ships, cranes, buoys
    for x, z, yaw, sc in ((70, -185, 70, 1.3), (-90, -180, 110, 1.1), (205, -90, 10, 1.2), (-20, -215, 90, 1.5), (150, -175, 40, 1.0), (14, -68, 30, 0.6)):
        b.put("ship", N.ship, x, z, 0.0, yaw, sc)
        M.lamp(x, 10, z, N.YELLOW if yaw % 20 else N.CYAN, 1500)
    for x, z, yaw in ((190, -40, 200), (118, -52, 160), (-55, -168, 40), (192, 40, 180)):
        if not on_road(x, z, 8):
            b.put("crane", N.crane, x, z, 1.0, yaw)
            M.lamp(x, 14, z, rgb("ffb060"), 1500)
    for k in range(18):
        x, z = -150 + k * 19 + rnd.uniform(-6, 6), -158 - rnd.uniform(0, 30) - 14 * math.sin(k)
        b.put("buoy%d" % (k % 3), lambda k=k: lathe([(0.9, -0.4), (0.7, 0.8), (0.15, 1.8)], 8, N.STEEL_D) + ellipsoid((0, 2.1, 0), (0.45, 0.45, 0.45), 6, 4, N.NEONS[k % 3], GLOW), x, z, 0.0)

    # ---- towers of the city, street level things
    kinds = [(11, 26, 11, N.MAGENTA, 1, N.CYAN), (13, 36, 12, N.CYAN, 2, N.MAGENTA), (10, 20, 12, N.YELLOW, 3, N.VIOLET), (12, 44, 12, N.MAGENTA, 6, N.YELLOW), (16, 15, 11, N.CYAN, 5, N.MAGENTA)]
    bodies = [rgb("3d3588"), rgb("2f3a86"), rgb("4a3282"), rgb("333078"), rgb("3a2e70")]
    def tower(x, z, y, d):
        i = int(((r.x - x) ** 2 + (r.z - z) ** 2).argmin())
        k = rnd.randrange(5)
        if d < 14 and r.y[i] - y < 9:  # low roofs right beside the road
            k = 4 if rnd.random() < 0.6 else 2
        w, h, dp, lit, seed, crown = kinds[k]
        yaw = math.degrees(math.atan2(r.fx[i], r.fz[i])) + 90 * rnd.randrange(4)
        b.put("tw%d" % k, lambda: N.tower(w, h, dp, lit, seed, bodies[k], crown), x, z, y - 0.2, yaw, rnd.uniform(0.85, 1.12))
    b.scatter(54, 9.0, tower, 2.5, 46, 2.0, 12, tries=60)
    b.scatter(22, 7.5, tower, 40, 75, 2.0, 12)
    b.scatter(22, 2.6, lambda x, z, y, d: b.put("npalm%d" % rnd.randrange(3), lambda q=rnd.randrange(3): N.neon_palm(7.0 + q, (N.LIME, N.MAGENTA, N.CYAN)[q], (N.VIOLET, N.CYAN, N.MAGENTA)[q], q + 1), x, z, y, rnd.uniform(0, 360), rnd.uniform(0.8, 1.3)), 0.5, 20, 2.0, 12)
    b.scatter(16, 1.5, lambda x, z, y, d: b.put("light", N.searchlight, x, z, y, rnd.uniform(0, 360), 1.4), 1, 30, 2.0, 12)
    b.scatter(60, 1.4, lambda x, z, y, d: b.put("kerb%d" % rnd.randrange(3), lambda q=rnd.randrange(3): rbox((0, 0.3, 0), (2.4, 0.9, 1.2), 0.0, rgb("39357c")) + rbox((0, 0.8, 0), (2.0, 0.12, 0.8), 0.0, N.NEONS[q], GLOW), x, z, y, rnd.uniform(0, 360)), 0.6, 30, 2.0, 12)

    # ---- the skyline all around (lower and thinner over the sea), an island with lights
    for ring_r, n, hlo, hhi in ((255, 36, 26, 70), (335, 40, 45, 110)):
        for k in range(n):
            a = k * 2 * math.pi / n + rnd.uniform(-0.04, 0.04)
            x, z = math.sin(a) * ring_r, math.cos(a) * ring_r - 5
            south = z < -150
            if south and k % 3 == 1:
                continue
            h = rnd.uniform(hlo, hhi) * (0.7 if south else 1.0)
            q = k % 4
            b.put("far%d" % q, lambda q=q: N.far_tower(22, 60, q + 1), x, z, -1.0, math.degrees(a) + 180 + rnd.uniform(-30, 30), (rnd.uniform(0.7, 1.2), h / 60.0, 1.0), far=True)
            if south:
                b.put("isle", lambda: PR.island(30, 8, 2, (rgb("2c2860"), rgb("3a2e78"))), x, z, -1.0, k * 40, far=True, sharp=180)

    # ---- simulation
    b.pad(r.at(1, 30), -3.0)
    b.pad(r.at(6, 0), 2.5)
    b.pad(r.at(9, -10), 0.0)
    b.pad(r.at(13, 34), 0.0)
    b.pad(r.at(18, 0), -2.5)
    b.box_row(r.at(3, -20))
    b.box_row(r.at(8, -20))
    b.box_row(r.at(15, 10), (-4.5, -1.5, 1.5, 4.5))
    b.coin_row(r.at(0, 40), 3, 5)
    b.coin_row(r.at(4, -6), -3, 6, du=0.7)
    b.coin_row(r.at(7, -6), 3, 5)
    b.coin_row(g0 + 2, 0, 6, 4.0)
    b.coin_row(r.at(12, -4), -4, 5)
    b.coin_row(r.at(13, 46), 0, 6)
    b.coin_row(r.at(16, -8), 3, 6, du=-0.8)
    b.coin_row(r.at(20, -6), -4, 5)

    # ---- moving things: robot taxis that come towards the racers, cleaning robots
    b.movers.append(dict(s=r.at(2, 26), u0=-3.8, u1=-3.8, period=9.0, phase=0.0, r=1.5, model="robotaxi", style="drive", hit="spin", roll=92.0, size=1.0))
    b.movers.append(dict(s=r.at(13, -6), u0=3.6, u1=3.6, period=8.0, phase=0.45, r=1.5, model="robotaxi", style="drive", hit="spin", roll=62.0, size=1.0))
    b.movers.append(dict(s=r.at(6, 10), u0=-5.5, u1=5.5, period=7.0, phase=0.1, r=1.2, model="cleaner", style="walk", hit="spin", size=1.0))
    b.movers.append(dict(s=r.at(19, -4), u0=-5.5, u1=5.5, period=6.0, phase=0.6, r=1.2, model="cleaner", style="walk", hit="spin", size=1.0))
