"""Crystal mine in the crater of a volcano: lava below, a cave, two jumps, planks across the lake as a side road."""
import math

import numpy as np

import props as PR
import props_mine as M
from geo import *  # noqa: F403
from tracklib import OPEN, WALL, Ribbon, sm

POINTS = [  # x, z, y, half width
    (-20, 122, 14, 9.0), (48, 122, 14, 9.0), (108, 110, 14, 8.5), (142, 70, 15, 8.0), (132, 18, 17, 8.0), (152, -34, 20, 8.0),
    (142, -92, 21, 8.5), (98, -126, 19, 8.5), (42, -116, 15, 8.0), (12, -78, 13, 8.0), (10, -28, 12, 8.0), (-23, 6, 12, 8.0),
    (-56, -3, 13, 8.0), (-76, -46, 16, 8.0), (-107, -91, 17, 8.0), (-149, -88, 16, 8.0), (-168, -34, 14, 8.0), (-148, 24, 12, 8.0),
    (-128, 80, 13, 8.5), (-82, 116, 14, 9.0),
]
LAVA = 6.5  # level of the lake, the road is 12..21
THEME = dict(
    cells=dict(ffall=2.0, fall=1.0, pillar=1.0, small=0.5, ccl=0.5, rail=0.5, wall=2.0),
    seed=11, scale=0.93, shoulder=2.6, blend=7, margin=60, bank=1.0, fine=4.5,
    tex=dict(below="mine", land="lavarock", side="basalt"), surfaces=["mineroad", "wood"], tile_road=8.0, tile_land=9.0,
    road_tint=(1.0, 0.96, 0.93),
    water=dict(y=LAVA, color=(1.0, 0.42, 0.06), material="lava", glow=True),
    light=dict(sun=(0.35, 0.78, 0.42), sun_power=2.6, sun_color=(1.0, 0.66, 0.62), sun_size=8.0, sky_top=(0.42, 0.30, 0.85), sky_low=(0.95, 0.45, 0.45), sky_power=1.45,
               ground=(0.9, 0.35, 0.08)),
    exposure=0.95, sat=1.16, glow=2.4,
)


def shape(b):
    r = b.r
    r.el[:] = r.er[:] = WALL

    def smooth_y():
        k = np.hanning(15)[1:-1]
        r.y[:] = np.convolve(np.r_[r.y[-6:], r.y, r.y[:6]], k / k.sum(), "same")[6:-6]

    def bridge(a, z, y=None, wood=True):
        i = r.span(a, z)
        r.bridge[i] = True
        r.surf[i] = 1 if wood else 0
        r.sl[i] = r.sr[i] = 0.5
        r.drop[i] = 0.0
        r.tilt[i] = 0
        if y:
            r.y[i] = y

    # jump 1: a stone causeway breaks over the lava river, jump 2: the broken trestle
    b.decks = []
    for k0, off0, k1, off1, y, gk, goff, gl in ((8, -16, 9, 26, 14.0, 8, 16, 11.0), (16, -8, 18, -6, 12.6, 17, -6, 12.0)):
        a, z = r.at(k0, off0), r.at(k1, off1)
        bridge(a, z, y)
        g0 = r.at(gk, goff)
        r.gap[r.span(g0 + 1, g0 + gl - 1)] = True
        b.decks.append((a, z, g0, g0 + gl))
    smooth_y()
    for a, z, g0, g1 in b.decks:
        b.ramp(g0 - 9.0, 9.0, 1.5, -r.w[r.i(g0)], r.w[r.i(g0)])

    # the side road: narrow planks on rails straight across the lake
    k = r.s
    s0 = r.at(10, 16)
    s1 = r.at(13, -4)
    p0 = r.point(s0 + 8, 9.0)
    p1 = r.point(s1, 4.0)
    qa = r.point(s0, 4.0)
    qb = r.point(s1 + 14, 3.0)
    pts = [(qa[0], qa[2], qa[1], 3.6), (p0[0], p0[2], p0[1], 3.6), (-15, -12, 12.3, 3.4), (-31, -20, 13.0, 3.4), (p1[0], p1[2], p1[1], 3.6), (qb[0], qb[2], qb[1], 3.6)]
    q = Ribbon(pts, False, 1.0, 0.5)
    q.tilt[:] = 0
    q.bridge[:] = True
    q.surf[:] = 1
    q.drop[:] = 0
    q.sl[:] = q.sr[:] = 0.35
    q.el[:] = q.er[:] = OPEN
    q.el[: int(52 / q.step)] = WALL  # a rail on the outside of the first turn
    on = np.zeros(q.n, bool)
    for i in range(q.n):  # the planks lie on the main road where they meet
        j = int(((r.x - q.x[i]) ** 2 + (r.z - q.z[i]) ** 2).argmin())
        u = (q.x[i] - r.x[j]) * r.rx[j] + (q.z[i] - r.z[j]) * r.rz[j]
        if -r.w[j] - 2.0 < u < r.w[j] + 2.0:
            q.y[i] = float(r.height(np.array([j]), np.array([u]))[0]) - 0.03
            on[i] = True
    y = q.y.copy()
    for _ in range(40):
        y[1:-1] = np.where(on[1:-1], y[1:-1], (y[:-2] + y[2:]) / 2)
    q.y = y

    def near_s(x, z):
        j = int(((r.x - x) ** 2 + (r.z - z) ** 2).argmin())
        return j * r.step
    b.all.append(q)
    frm, to = near_s(q.x[0], q.z[0]), near_s(q.x[-1], q.z[-1])
    mid = r.i(s0 + 8)
    d = (q.x[q.n // 3] - r.x[mid]) * r.rx[mid] + (q.z[q.n // 3] - r.z[mid]) * r.rz[mid]
    b.branches.append((q, frm, to, 1 if d > 0 else -1, 0.35))
    b.cave = (r.at(5, -20), r.at(7, 14))


def relief(b, x, z, d, inside):
    n = b.nz(x, z, 34, 3)
    n2 = b.nz(x + 300, z - 100, 58, 3)
    basin = LAVA - 3.5 + 1.0 * n
    # islands and shelves of rock in the lake, walls of the crater further out
    shelf = sm(0.30, 0.52, n2) * (6.0 + 6.0 * sm(-0.3, 0.8, n) + 12.0 * sm(30, 55, d)) * sm(14, 30, d)
    nat = basin + shelf
    rim = sm(46, 74, d) * np.where(inside, 0.0, 1.0)
    nat = nat * (1 - rim) + (27.0 + 15.0 * n + 8.0 * n2) * rim
    # the hill of the cave: rock as high as the road and more
    cave = sm(72, 30, np.hypot(x - 128, z + 100))
    hill = (25.0 + 6.0 * n) * sm(7, 15, d) * sm(48, 30, d)
    nat = np.where(cave * hill > 0, np.maximum(nat, nat * (1 - cave) + hill * cave), nat)
    # lava river under the first jump
    river = sm(17, 8, np.abs(z - x * 0.35 + 110)) * sm(70, 40, np.hypot(x - 30, z + 100))
    nat = nat * (1 - river) + basin * river
    return nat


def paint_land(b, a):
    p, nr = a["pos"], a["nrm"]
    y = p[:, 1]
    n = b.nz(p[:, 0], p[:, 2], 11, 3)
    d, _ = b.land.edge(p[:, 0], p[:, 2])
    c = np.ones((len(p), 4))
    c[:, :3] = (1.0 - 0.16 * sm(-0.3, 0.8, n))[:, None]
    hot = sm(5.0, 0.3, y - LAVA + n * 1.5)
    c[:, 0] *= 1.0 + 0.0 * hot
    c[:, 1] *= 1 - 0.35 * hot
    c[:, 2] *= 1 - 0.55 * hot
    c[:, 3] = np.maximum(sm(0.82, 0.55, nr[:, 1] + n * 0.1), sm(4.5, 1.0, d + n * 2.5))
    return c


def decorate(b):
    r, rnd = b.r, b.rnd
    q = b.branches[0][0]
    s_from, s_to = b.branches[0][1], b.branches[0][2]
    cave0, cave1 = b.cave
    in_cave = lambda s, pad=0.0: (s - cave0 + pad) % r.length < (cave1 - cave0 + 2 * pad) % r.length

    def on_branch(x, z, pad=1.0):
        return bool((((q.x - x) ** 2 + (q.z - z) ** 2) < (q.w + pad) ** 2).any())

    def on_main(x, z, pad=1.0):
        return bool((((r.x - x) ** 2 + (r.z - z) ** 2) < (r.w + pad) ** 2).any())

    # ---- paint and glowing edges
    for u in (-1, 1):
        b.line(r, 0, r.length, lambda i, u=u: u * (r.w[i] - 0.55), 0.3, (1.0, 0.86, 0.45))
    b.line(r, 0, r.length, 0.0, 0.26, (0.55, 0.95, 1.0), dash=(2, 3))
    for side in (-1, 1):
        edge = lambda i, s=side: s * (r.w[i] - 0.05)
        M.road_strip(b, r, 0, r.length, edge, 0.34, rgb("ffb52e") if side < 0 else rgb("39e6ff"), lift=0.07)
    for side in (-1, 1):
        M.road_strip(b, q, 0, q.length - 0.1, lambda i, s=side: s * (q.w[i] - 0.1), 0.36, rgb("ff4fc3"), lift=0.09)
    b.start_line(r, 0.0)

    # ---- barriers: beams along the whole road, not across the mouths of the side road
    for side in (-1, 1):
        u = np.where(side < 0, -(r.wl + r.sl + 0.3), r.wr + r.sr + 0.3)
        x, z = r.x + r.rx * u, r.z + r.rz * u
        on = ~r.bridge & ~np.array([on_branch(a, c, 1.8) for a, c in zip(x, z)])
        knob = rgb("ffb52e") if side < 0 else rgb("39e6ff")
        b._runs(r, on, lambda a, c, s=side, k=knob: b.along(r, a, c, s, 6.0, "fence%d" % s, lambda: M.fence(6.0, k), 0.3, sharp=60))

    # ---- bridges with trestles; the broken trestle has hanging planks
    for a, z, g0, g1 in b.decks:
        for s0, s1 in ((a, g0), (g1, z)):
            b.deck(r, s0, s1, None, lambda: M.fence(4.0, rgb("ff5a3a")), depth=0.8, color=M.WOOD[0])
            M.trestle(b, r, s0 + 1.0, s1 - 0.5, LAVA - 4.0, 7.0)
        for k, s in enumerate((g0 + 0.3, g1 - 0.3)):
            sg = 1 if k == 0 else -1
            for j in range(9):
                u = (j / 8 - 0.5) * 2 * r.w[r.i(s)] * 0.95
                x, y, zz, yaw = r.point(s % r.length, u)
                i = r.i(s)
                e = V(x + r.fx[i] * sg * rnd.uniform(0.6, 2.4), y - rnd.uniform(1.0, 3.4), zz + r.fz[i] * sg * rnd.uniform(0.6, 2.4))
                g = M.beam((x, y - 0.35, zz), tuple(e), 0.26, M.WOOD[j % 2])
                M.add_geo(b, g)
            for side in (-1, 1):  # warning lamps at the break
                x, y, zz, yaw = r.point(s % r.length, side * (r.w[r.i(s)] + 0.7))
                M.add_geo(b, ellipsoid((x, y + 1.7, zz), (0.42, 0.42, 0.42), 8, 6, rgb("ff4a2a"), GLOW), 0.25 * k)
                M.add_geo(b, tube([(x, y - 0.5, zz), (x, y + 1.4, zz)], 0.14, 5, M.IRON_D))
                M.lamp(x, y + 2.4, zz, rgb("ff6a3a"), 500)
    # the side road: planks, rails and posts, open edges
    b.deck(q, 8.0, q.length - 8.0, None, None, depth=0.4, color=M.WOOD[0])
    M.trestle(b, q, 14.0, q.length - 14.0, LAVA - 4.0, 8.0)
    s = 16.0
    while s < 50:
        b.along(q, s, s + 4.0, -1, 4.0, "qrail", lambda: M.fence(4.0, rgb("ff4fc3")), 0.2, sharp=60)
        s += 4.0
    for off in (-1.1, 1.1):
        M.road_strip(b, q, 9.0, q.length - 9.0, off, 0.2, (0.78, 0.83, 0.95), lift=0.05, code=METAL)
    s = 12.0
    while s < q.length - 10:
        for side in (-1, 1):
            x, y, z, _ = q.point(s, side * 3.9)
            if not on_main(x, z, 3.0):
                M.add_geo(b, M.beam((x, y - 1.0, z), (x, y + 0.7, z), 0.16, M.WOOD[1]) + ellipsoid((x, y + 0.85, z), (0.22, 0.22, 0.22), 6, 4, rgb("ff4fc3"), GLOW))
        s += 7.0
    for s in (q.length * 0.3, q.length * 0.7):
        x, y, z, _ = q.point(s, 0)
        M.lamp(x, y + 6.0, z, M.PINK, 900)
    for s, side in ((10.0, 1), (q.length - 12, -1), (q.length - 12, 1)):
        x, y, z, yaw = q.point(s, side * 4.4)
        if not on_main(x, z, 0.5):
            b.put("cbar", lambda: PR.chevron(rgb("ff2f8a"), PR.WHITE_), x, z, y, yaw + 180, 0.8)

    # ---- start: gate, miners on stands
    x, y, z, yaw = r.point(1.2, 0)
    b.put("gate", lambda: PR.start_gate(r.w[0] + 1.6, rgb("8a4ae0"), rgb("ffc22e")), x, z, y, yaw, r=4)
    k = 0
    for side in (-1, 1):
        for row in range(2):
            y_deck = r.point(0, 0)[1]
            for i in range(13):
                s = (-23 + i * 2.9 + rnd.uniform(-0.4, 0.4)) % r.length
                u = side * (r.w[0] + 4.6 + row * 1.5)
                x, y, z, yaw = r.point(s, u)
                k += 1
                c = PR.GAY[(k * 5 + row) % 8]
                b.put("fan%d" % (k % 8), lambda c=c, k=k: M.miner(c, k), x, z, y_deck + row * 0.6 - 0.1, yaw - 90 * side + rnd.uniform(-15, 15), 1.15, extra=lambda v: (0.0, 1.0), r=0.8)
        for row in range(2):  # wooden steps under them
            for i in range(8):
                x, y, z, yaw = r.point((-22 + i * 5.0) % r.length, side * (r.w[0] + 4.6 + row * 1.5))
                b.put("step%d" % row, lambda row=row: rbox((0, -2.0 + row * 0.3, 0), (1.5, 4.0 + row * 0.6 - 0.1, 5.0), 0.06, M.WOOD[row % 2]), x, z, y, yaw)
        for s in (-18, 0, 18):
            x, y, z, yaw = r.point(s % r.length, side * (r.w[0] + 9.6))
            b.put("banner%d" % side, lambda: PR.pennants(8, 9, 5.2), x, z, y - 0.4, yaw + 90, r=1)
    for s, side in ((-14, 1), (10, -1), (26, 1)):
        x, y, z, yaw = r.point(s % r.length, side * (r.w[0] + 3.4))
        M.lamp(x, y + 8.0, z, rgb("ffd59a"), 1500)

    # ---- lanterns with warm and cyan light
    s, k = 30.0, 0
    while s < r.length - 20:
        side = 1 if k % 2 else -1
        i = r.i(s)
        col = M.AMBER if k % 4 < 2 else M.CYAN
        if not (r.bridge[i] or r.gap[i] or in_cave(s, 4)):
            x, y, z, yaw = r.point(s, side * (r.w[i] + r.sl[i] + 1.0))
            if not on_branch(x, z, 3.0):
                b.put("lant%d" % (k % 4 < 2), lambda c=col: M.lantern_post(c), x, z, y - 0.3, yaw + (0 if side > 0 else 180), 1.15, r=1.0)
                lx, ly, lz, _ = r.point(s, side * (r.w[i] - 1.5))
                M.lamp(lx, ly + 5.2, lz, col, 950)
        elif not in_cave(s, 4):
            x, y, z, _ = r.point(s, side * (r.w[i] - 1.0))
            M.lamp(x, y + 6.0, z, col, 900)
        s += 19.0
        k += 1

    # ---- the cave
    M.cave_shell(b, r, cave0, cave1, clear=2.2, h=14.0)
    s = 7.0
    k = 0
    span = (cave1 - cave0) % r.length
    while s < span - 4:
        sa = (cave0 + s) % r.length
        i = r.i(sa)
        ex = r.w[i] + r.sl[i]
        side = 1 if k % 2 else -1
        col = (M.CYAN, M.AMBER, M.VIOLET, M.AMBER)[k % 4]
        x, y, z, yaw = r.point(sa, side * (ex + 0.8))
        b.put("ccl%d" % (k % 4), lambda col=col, k=k: M.cluster(col, k % 4 + 2, 5, 4.2), x, z, y - 0.6, rnd.uniform(0, 360), 1.0)
        lx, ly, lz, _ = r.point(sa, side * (ex - 2.5))
        M.lamp(lx, ly + 4.0, lz, col, 900)
        x, y, z, yaw = r.point(sa, -side * (ex + 0.4))
        b.put("lant1", lambda: M.lantern_post(M.AMBER), x, z, y - 0.3, yaw + (0 if side < 0 else 180), 1.0)
        if k % 2 == 0:
            x, y, z, _ = r.point(sa, 0)
            M.lamp(x, y + 10.0, z, rgb("ffd0a0"), 1200)
        for j in range(3):  # stalactites and crystals under the roof
            u = rnd.uniform(-0.75, 0.75) * ex
            x, y, z, _ = r.point((sa + rnd.uniform(-4, 4)) % r.length, u)
            top = 14.0 * math.sqrt(max(0.05, 1 - (u / (ex + 2.2)) ** 2)) ** 0.62 * 0.92
            if j == 0:
                cc = (M.CYAN, M.VIOLET, M.PINK)[(k + j) % 3]
                b.put("hang%d" % ((k + j) % 3), lambda cc=cc: M.cluster(cc, 5, 4, 2.6), x, z, y + top, rnd.uniform(0, 360), 1.0, roll=180)
            else:
                b.put("tite", lambda: M.stalagmite(3.4, 4), x, z, y + top + 0.4, rnd.uniform(0, 360), rnd.uniform(0.7, 1.3), roll=180)
        s += 10.0
        k += 1

    s = 9.0
    while s < span - 6:
        x, y, z, yaw = r.point((cave0 + s) % r.length, 0)
        i = r.i(cave0 + s)
        half = r.w[i] + r.sl[i] + 1.0
        b.put("frame%d" % int(half * 2), lambda half=half: M.frame(half), x, z, y, yaw, sharp=50)
        s += 20.0

    # ---- the landmarks of the bends
    def over(s):
        x, y, z, yaw = r.point(s % r.length, 0)
        i = r.i(s)
        return x, y, z, yaw, r.w[i] + r.sl[i]

    s = r.at(3, -4)
    x, y, z, yaw, half = over(s)
    b.put("skull", lambda: M.skull(10.6), x, z, y, yaw + 180, sharp=60, r=13)
    for k, ds in enumerate((13, 22, 31)):
        x, y, z, yaw, half = over(s + ds)
        b.put("ribs", lambda: M.ribs(10.8, 11.0), x, z, y, yaw, 1.0 - 0.04 * k, sharp=60)
    for sd in (-1, 1):
        x, y, z, _ = r.point((s - 7) % r.length, sd * 6.5)
        M.lamp(x, y + 6.0, z, rgb("ff9a40"), 800)

    def beside(s, off, side):
        i = r.i(s)
        x, y, z, yaw = r.point(s % r.length, side * (r.w[i] + r.sl[i] + off))
        return x, y, z, yaw

    def outer(s):
        return 1 if r.curv[r.i(s)] > 0 else -1

    # giant gears on towers of timber, turned to the driver
    for s, off, side, R in ((r.at(2, -6), 9, -1, 7.0), (r.at(8, 0), 12, 1, 6.0), (r.at(14, 6), 11, None, 7.5), (r.at(19, 4), 10, -1, 5.5)):
        side = side or outer(s)
        x, y, z, yaw = beside(s, off, side)
        if not (b.free(x, z, 4) and not on_main(x, z, 5) and not on_branch(x, z, 5)):
            continue
        face = yaw + 180 - side * 35
        b.put("gear%d" % int(R * 2), lambda R=R: M.gear(R, 1.4, 12), x, z, y + R * 0.55, face, r=R)
        b.put("gearb", lambda: M.gear(3.0, 1.0, 9, rgb("7d8aa3"), rgb("47506a")), x + 5.5 * math.cos(math.radians(face)), z - 5.5 * math.sin(math.radians(face)), y + R * 1.15, face)
        a = math.radians(face)
        for sd in (-1, 1):
            g = M.beam((x + math.cos(a) * sd * R * 0.7 - math.sin(a) * 1.4, LAVA - 4, z - math.sin(a) * sd * R * 0.7 - math.cos(a) * 1.4),
                       (x - math.sin(a) * 1.1, y + R * 0.55, z - math.cos(a) * 1.1), 0.55)
            M.add_geo(b, g)
        M.lamp(x + math.sin(a) * 5, y + R, z + math.cos(a) * 5, rgb("ffb060"), 1600)
    # drills, head frames
    for s, off, side in ((r.at(1, 10), 9, -1), (r.at(9, 30), 10, 1), (r.at(16, 0), 10, None)):
        side = side or outer(s)
        x, y, z, yaw = beside(s, off, side)
        if b.free(x, z, 4) and not on_main(x, z, 5) and not on_branch(x, z, 5):
            a = math.radians(yaw + 180 - side * 40)
            b.put("drill", lambda: M.drill(1.0), x, z, y - 0.3, yaw + 180 - side * 40, 1.15, r=5)
            b.put("pad", lambda: rbox((0, -3.6, 0), (8.0, 7.0, 9.0), 0.3, M.WOOD[0]), x, z, y - 0.3, yaw + 180 - side * 40, 1.15)
            M.lamp(x + math.sin(a) * 6, y + 6, z + math.cos(a) * 6, rgb("ffd070"), 900)
    for s, off, side in ((r.at(0, 40), 16, 1), (r.at(4, 20), 12, 1), (r.at(18, 0), 14, 1)):
        side = side or outer(s)
        x, y, z, yaw = beside(s, off, side)
        if b.free(x, z, 4) and not on_main(x, z, 4) and not on_branch(x, z, 4):
            b.put("head", lambda: M.headframe(15.0), x, z, y - 0.5, yaw, r=5)
            M.lamp(x, y + 9, z, M.AMBER, 1200)

    # big crystals that colour the rocks around them
    spots = [(r.at(1, -20), 1, 5.0, M.CYAN, 9), (r.at(2, 14), 1, 4.0, M.PINK, 8), (r.at(4, 0), -1, 3.0, M.VIOLET, 10), (r.at(4, 34), 1, 6.0, M.CYAN, 8),
             (r.at(8, -20), -1, 5.0, M.PINK, 10), (r.at(9, 10), -1, 6.0, M.CYAN, 9), (r.at(10, 8), -1, 5.0, M.VIOLET, 11), (r.at(11, 10), -1, 4.0, M.PINK, 10),
             (r.at(12, 8), -1, 7.0, M.VIOLET, 9), (r.at(13, 20), 1, 4.0, M.CYAN, 11), (r.at(14, -6), -1, 5.0, M.PINK, 9), (r.at(15, 10), None, 4.0, M.VIOLET, 13),
             (r.at(15, 30), None, 5.0, M.CYAN, 9), (r.at(18, 16), -1, 5.0, M.PINK, 8), (r.at(19, 30), 1, 5.0, M.VIOLET, 10), (r.at(6, -34), 1, 4.0, M.CYAN, 7)]
    for k, (s, side, off, col, h) in enumerate(spots):
        side = side or outer(s)
        x, y, z, yaw = beside(s, off, side)
        if on_main(x, z, 3) or on_branch(x, z, 3):
            continue
        b.spots.append((x, z, 3.0))
        gy = max(float(b.land.height(x, z)[0]), LAVA - 0.5)
        base = max(gy, y - 3.5)
        b.put("big%d" % (k % 8), lambda col=col, k=k, h=h: M.cluster(col, k % 8 + 1, 6, h), x, z, base, rnd.uniform(0, 360))
        if base - gy > 1.0:
            b.put("pillar", lambda: M.stalagmite(10.0, 9), x, z, base - 9.0, rnd.uniform(0, 360), 1.3)
        lx, ly, lz, _ = beside(s, max(0.0, off - 3.5), side)
        M.lamp(lx, max(base + 3.0, ly + 3.0), lz, col, 1300)

    # carts with gems on short rails beside the road, barrels, crates, picks
    for s, side in ((r.at(1, 30), 1), (r.at(5, -40), -1), (r.at(9, 40), -1), (r.at(13, 8), -1), (r.at(16, -30), None), (r.at(19, -6), -1), (r.at(2, 30), -1), (r.at(11, 24), -1)):
        side = side or outer(s)
        x, y, z, yaw = beside(s, 4.2, side)
        if not (on_main(x, z, 3) or on_branch(x, z, 3)) and b.free(x, z, 2.5):
            b.spots.append((x, z, 3.0))
            b.put("sdeck", lambda: rbox((0, -3.2, 0), (4.0, 6.3, 9.0), 0.2, M.WOOD[0]), x, z, y - 0.3, yaw)
            b.put("srail", lambda: M.rails(9.0), x, z, y - 0.25, yaw)
            b.put("scart", lambda: M.cart(), x, z, y - 0.1, yaw, 1.15)
            a = math.radians(yaw)
            b.put("tnt", M.tnt, x + math.sin(a) * 3.3, z + math.cos(a) * 3.3, y - 0.2, rnd.uniform(0, 360))
            b.put("crate", PR.crate, x - math.sin(a) * 3.4, z - math.cos(a) * 3.4, y - 0.2, rnd.uniform(0, 360), 1.2)
    # chevrons on the outside of the sharp bends
    for s in (r.at(2, 0), r.at(3, -2), r.at(7, -6), r.at(8, 6), r.at(11, -8), r.at(12, 4), r.at(15, -4), r.at(16, -6), r.at(14, -18)):
        i = r.i(s)
        side = 1 if r.curv[i] > 0 else -1
        x, y, z, yaw = r.point(s, side * (r.w[i] + r.sr[i] + 1.3))
        if not on_branch(x, z, 2) and not r.bridge[i]:
            b.put("chev%d" % side, lambda q=side: (PR.chevron(rgb("ff5a1e"), PR.WHITE_) if q < 0 else PR.chevron(rgb("ff5a1e"), PR.WHITE_).mirror_x()), x, z, y, yaw + 180 - side * 24, r=1.6)

    # rails across the road where the carts cross
    cross = [r.at(1, 26), r.at(16, -2)]
    b.cross = cross
    for s in cross:
        i = r.i(s)
        half = r.w[i] + r.sl[i]
        for off in (-0.9, 0.9):
            g = Geo()
            n = 12
            for k in range(n + 1):
                u = (k / n * 2 - 1) * (half - 0.2)
                for d in (-0.1, 0.1):
                    x, y, z, _ = r.point((s + off + d) % r.length, u)
                    g.v.append(V(x, y + 0.09, z))
            for k in range(n):
                g.f.append(((k * 2, k * 2 + 1, k * 2 + 3, k * 2 + 2), rgb("dbe4ff"), METAL))
            M.add_geo(b, g)
        for side in (-1, 1):  # warning lamp and a tunnel mouth for the cart
            x, y, z, yaw = r.point(s % r.length, side * (half + 1.6))
            b.put("warn", lambda: tube([(0, -1, 0), (0, 3.2, 0)], 0.16, 6, M.IRON_D) + rbox((0, 2.5, 0), (1.3, 0.3, 0.3), 0.06, M.GOLD) + rbox((0, 1.9, 0), (1.3, 0.3, 0.3), 0.06, M.IRON_D), x, z, y, yaw + 90)
            M.add_geo(b, ellipsoid((x, y + 3.55, z), (0.45, 0.45, 0.45), 8, 6, rgb("ff3a2a"), GLOW), 0.0 if side < 0 else 0.5)
            x, y, z, yaw = r.point(s % r.length, side * (half + 0.6))
            M.lamp(x, y + 3.6, z, rgb("ff5a3a"), 300)

    # ---- lava falls on towers of rock, then rocks and small crystals everywhere
    falls = 0
    for x, z, h, w, yaw in ((95, 45, 30, 9, -60), (60, -55, 26, 7, -70), (-30, -70, 30, 9, 30), (-118, -30, 28, 8, 90), (-60, 62, 24, 8, 20),
                            (195, -20, 42, 12, -90), (-210, 10, 40, 12, 95), (20, 190, 44, 14, 180), (60, -190, 40, 12, 0), (-90, 180, 36, 10, 170), (190, 110, 38, 10, -120),
                            (-170, -160, 40, 12, 45)):
        if on_main(x, z, w + 4) or on_branch(x, z, w + 4):
            continue
        falls += 1
        gy = min(LAVA, max(float(b.land.height(x, z)[0]), LAVA - 2.0))
        b.spots.append((x, z, w))
        b.put("fall%d" % (falls % 3), lambda k=falls % 3: M.lava_fall(9.0, 30.0, k + 1), x, z, gy - 0.5, yaw, (w / 9.0, h / 30.0, w / 9.0), extra=M.running(0.11))
        a = math.radians(yaw)
        M.lamp(x + math.sin(a) * 7, gy + 8, z + math.cos(a) * 7, rgb("ff8020"), 2500)
    rk = (rgb("33222e"), rgb("7a5260"))
    b.scatter(28, 1.6, lambda x, z, y, d: b.put("rock%d" % rnd.randrange(4), lambda q=rnd.randrange(4): PR.rock(1.0, q + 1, rk, sub=1), x, z, y - 0.3, rnd.uniform(0, 360), rnd.uniform(0.8, 2.6)), 1.5, 30, LAVA - 1.5, 45)
    b.scatter(28, 1.4, lambda x, z, y, d: b.put("small%d" % rnd.randrange(3), lambda q=rnd.randrange(3): M.cluster((M.CYAN, M.VIOLET, M.PINK)[q], q + 3, 3, 1.8), x, z, y - 0.2, rnd.uniform(0, 360), rnd.uniform(0.7, 1.7)), 0.6, 22, LAVA + 0.6, 45)
    b.scatter(26, 2.6, lambda x, z, y, d: b.put("stal%d" % rnd.randrange(3), lambda q=rnd.randrange(3): M.stalagmite(6.0, q + 1), x, z, y - 0.4, rnd.uniform(0, 360), rnd.uniform(0.8, 1.8)), 3, 40, LAVA - 2.0, 45)
    b.scatter(13, 6.0, lambda x, z, y, d: b.put("wall%d" % rnd.randrange(3), lambda q=rnd.randrange(3): M.rockwall(14, 12, q + 1), x, z, y - 2.0, rnd.uniform(0, 360), rnd.uniform(0.7, 1.4)), 14, 60, LAVA, 50)
    b.scatter(14, 1.0, lambda x, z, y, d: b.put("pick", M.pickaxe, x, z, y - 0.2, rnd.uniform(0, 360), 1.3), 0.3, 6, 9.0, 40)
    # rock pillars with crystals standing in the lake
    b.scatter(14, 5.0, lambda x, z, y, d: (b.put("isle%d" % rnd.randrange(3), lambda q=rnd.randrange(3): M.stalagmite(11.0, q + 5), x, z, LAVA - 2.0, rnd.uniform(0, 360), rnd.uniform(0.6, 1.3)),
                                           b.put("small%d" % rnd.randrange(3), lambda q=rnd.randrange(3): M.cluster((M.CYAN, M.VIOLET, M.PINK)[q], q + 3, 3, 1.8), x + 2.6, z + 1.0, LAVA - 0.4, 0, 2.2)), 10, 55, 0.0, LAVA - 0.8)

    # ---- the horizon: walls of the crater, a smoking cone, clouds of ash
    for k in range(34):
        a = k * 2 * math.pi / 34
        q_ = 262 + 34 * math.sin(k * 2.7)
        b.put("rim%d" % (k % 4), lambda k=k: M.rockwall(62, 46, k % 4 + 11, (rgb("3a2442"), rgb("a0586a"))), math.sin(a) * q_ - 10, math.cos(a) * q_ - 5, 1, k * 47, rnd.uniform(0.8, 1.35), far=True, sharp=40)
        if k % 4 == 1:
            b.put("ffall", lambda: M.lava_fall(9.0, 30.0, 2), math.sin(a) * (q_ - 30) - 10, math.cos(a) * (q_ - 30) - 5, LAVA - 1, math.degrees(a) + 180, 1.6, far=True, extra=M.running(0.07))
    b.put("volc", lambda: PR.volcano(130, 120, (rgb("41264a"), rgb("8a4458"))), 250, -360, 3, 0, far=True)
    for k in range(9):
        b.put("smk%d" % (k % 3), lambda k=k: M.smoke(k % 3 + 1, 34), 250 - k * 13, -360 + k * 6, 118 + k * 15, k * 40, 0.8 + k * 0.17, far=True)
    for k in range(8):
        a = k * 0.8 + 0.4
        b.put("smk%d" % (k % 3), lambda k=k: M.smoke(k % 3 + 1, 34), math.sin(a) * 390, math.cos(a) * 390, rnd.uniform(95, 150), math.degrees(a), rnd.uniform(1.0, 1.8), far=True)

    # ---- simulation
    L = r.length
    b.pad(r.at(3, 30), 2.5)
    b.pad(r.at(7, 4), -2.5)
    b.pad(r.at(12, 30), 0.0)
    b.pad(r.at(15, 20), 2.5)
    b.pad(q.length * 0.55, 0.0, 2.6, 4.0, rb=1)
    b.box_row(r.at(2, -20))
    b.box_row(r.at(7, -24))
    b.box_row(r.at(14, -10), (-4.5, -1.5, 1.5, 4.5))
    b.coin_row(r.at(1, -12), -4, 5)
    b.coin_row(r.at(4, -6), 3, 6, du=-0.8)
    b.coin_row(r.at(6, -6), -3, 5)
    b.coin_row(b.decks[0][2] - 2, 0, 5, 3.4)
    b.coin_row(q.length * 0.25, 0, 7, 3.6, rb=1)
    b.coin_row(r.at(13, 0), 3, 5)
    b.coin_row(b.decks[1][2] - 2, 0, 5, 3.4)
    b.coin_row(r.at(19, -20), -4, 6, du=0.7)

    # ---- moving things: carts that cross on their rails, a ball of fire that rolls down the road
    for k, s in enumerate(b.cross):
        i = r.i(s)
        half = r.w[i] - 0.4
        b.movers.append(dict(s=s, u0=-half, u1=half, period=6.5 + k, phase=0.45 * k, r=1.4, model="gemcart", style="slide", hit="spin", size=1.0))
    b.movers.append(dict(s=r.at(19, 40) if r.at(19, 40) > 0 else r.at(18, 30), u0=-4.0, u1=4.0, period=5.0, phase=0.2, r=1.25, model="fireball", style="roll", hit="flip", roll=55.0, size=1.0))
