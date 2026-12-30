"""Haunted castle on a hill: a graveyard, crooked houses, a gate with a grating, the great hall with stained glass, a leap from the broken drawbridge over a green moat."""
import math

import numpy as np

import props as PR
import props_castle as C
from geo import *  # noqa: F403
from props_mine import lamp
from tracklib import sm
from trackkit import Kit, around_wind, leap, pulse

POINTS = [  # x, z, y, half width
    (-60, 112, 4.0, 9.5), (4, 114, 4.0, 9.5), (66, 108, 4.0, 9.0), (114, 84, 5.0, 8.5), (134, 38, 7.0, 8.0), (118, -8, 10.0, 8.0),
    (78, -30, 13.0, 8.0), (62, -68, 16.0, 8.0), (86, -106, 18.5, 8.0), (64, -140, 20.0, 8.5), (6, -146, 20.0, 9.0), (-58, -146, 20.0, 9.0),
    (-112, -134, 20.0, 8.5), (-138, -92, 20.0, 8.5), (-136, -34, 14.0, 8.5), (-108, 6, 9.0, 8.0), (-92, 46, 6.0, 8.0), (-116, 84, 4.0, 8.5),
]
THEME = dict(
    seed=66, scale=1.0, rmin=26, shoulder=3.0, blend=15, margin=64,
    tex=dict(below="castle", land="gloom", side="darkrock"), surfaces=["cobbles", "carpet"], tile_road=6.0, tile_land=6.0,
    road_tint=(0.96, 0.96, 1.0),
    water=dict(y=0.0, color=(0.10, 0.62, 0.42)),
    light=dict(sun=(-0.50, 0.50, 0.60), sun_power=3.4, sun_color=(0.66, 0.78, 1.0), sun_size=2.0, sky_top=(0.26, 0.24, 0.80), sky_low=(0.36, 0.56, 0.72), sky_power=1.0,
               ground=(0.22, 0.14, 0.40)),
    exposure=1.10, sat=1.18, glow=3.2,
)
S = THEME["scale"]
MOAT = [(-190, -52), (-136, -58), (-96, -44), (-62, -10), (-20, 14), (24, 26), (56, 42)]  # the middle of the moat


def shape(b):
    r = b.r
    b.hall = (r.at(10, -26), r.at(10, 42))
    i = r.span(b.hall[0] - 10, b.hall[1] + 10)
    r.sl[i] = r.sr[i] = 1.8
    r.surf[r.span(b.hall[0] - 4, b.hall[1] + 4)] = 1
    leap(b, r.at(13, 6), 34.0, 6.0, 2.4, c1=C.ROOF[1], c2=C.GOLD, flat=60)


def moat(x, z):
    d = np.full(len(x), 1e9)
    for (ax, az), (bx, bz) in zip(MOAT[:-1], MOAT[1:]):
        ax, az, bx, bz = ax * S, az * S, bx * S, bz * S
        t = np.clip(((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * (bx - ax), z - az - t * (bz - az)))
    return d


def relief(b, x, z, d, inside):
    n = b.nz(x, z, 48, 2)
    m = b.nz(x + 70, z + 30, 19, 2)
    hill = sm(20, -78, z)
    h = 4.2 + 14.5 * hill + 3.4 * n * (1 - 0.5 * hill) + 1.4 * m
    h = np.where(inside, h, h + 16.0 * sm(24, 78, d) * (0.35 + np.clip(n, 0, 1)))
    k = sm(26, 12, np.abs(z - 112 * S)) * sm(112, 86, np.abs(x))
    h = h * (1 - k) + 4.0 * k
    q = sm(44, 30, np.hypot(x + 34 * S, (z + 88 * S) * 1.15))      # the yard of the castle is flat
    h = h * (1 - q) + 19.0 * q
    w = moat(x, z) + 3.0 * m
    cut = sm(30, 9, w)
    return h * (1 - cut) - 3.2 * cut


def paint_land(b, a):
    p, nr = a["pos"], a["nrm"]
    y = p[:, 1]
    n = b.nz(p[:, 0], p[:, 2], 15, 2)
    c = np.ones((len(p), 4))
    c[:, :3] = np.array((1.0, 1.0, 1.0)) * (1.0 - 0.16 * sm(-0.2, 0.7, n))[:, None]
    violet = sm(0.0, 0.6, b.nz(p[:, 0] + 40, p[:, 2] - 90, 34, 2))[:, None]
    c[:, :3] = c[:, :3] * (1 - violet * 0.7) + np.array((1.0, 0.78, 1.0)) * violet * 0.7
    shore = sm(1.6, 0.2, y)[:, None]
    c[:, :3] = c[:, :3] * (1 - shore * 0.6) + np.array((0.50, 0.95, 0.70)) * shore * 0.6
    c[:, 3] = np.maximum(sm(0.80, 0.62, nr[:, 1]), sm(0.2, -0.6, y))
    return b.kit.glow_on(c, p, 0.55)


def decorate(b):
    r, rnd = b.r, b.rnd
    k = b.kit = Kit(b, low=0.8)
    g0, g1 = b.gap
    h0, h1 = b.hall
    k.carve(g0 + 2, g1 - 2, -4.0, 60.0, 2.6)
    k.bare[r.span(h0 - 3, h1 + 3)] = True
    b.auto_curbs(r, C.ROOF[1], C.GHOST)
    k.edge_lines((0.80, 0.84, 1.0), 0.2, 0.7, middle=(1.0, 0.74, 0.30))
    k.start(C.ROOF[1], C.GOLD, C.STONE[1], crowd=C.crowd)

    # ---- the great hall
    x, y, z, yaw = r.point((h0 + h1) / 2, 0)
    i = r.i((h0 + h1) / 2)
    b.spots += [(x + q, z, 18) for q in (-26, 0, 26)]
    b.put("hall", lambda: C.great_hall(h1 - h0, r.w[i] + 2.0), x, z, y - 0.1, yaw)
    cols = (C.PINK, C.CYAN, C.AMBER, C.GREEN)
    for q in range(8):
        s = h0 + 4 + q * 8.0
        for side in (-1, 1):
            x, y, z, yaw = r.point(s, side * (r.w[i] + 0.6))
            if q % 2 == 0:
                b.put("armour", C.armour, x, z, y - 0.1, yaw + 90 * side, 1.2)
            x, y, z, _ = r.point(s, side * 6.0)
            lamp(x, y + 4.0, z, cols[(q + (side > 0)) % 4], 420)
        x, y, z, _ = r.point(s, 0)
        lamp(x, y + 8.4, z, C.AMBER, 520)
    # ---- the castle in the yard, walls and towers
    x, z = -34 * S, -88 * S
    b.spots += [(x, z, 26)]
    b.put("keep", C.keep, x, z, k.ground(x, z) - 0.5, 0, 1.0, r=26, extra=pulse(0.02))
    for q, (dx, dz) in enumerate(((0, 22), (-26, 6), (26, 6))):
        lamp(x + dx, k.ground(x, z) + 5, z + dz, C.AMBER if q else C.GREEN, 2600)
    for s, side, off, h, w in ((h0 - 16, -1, 6, 17, 4), (h1 + 16, -1, 6, 20, 4), (h0 - 14, 1, 6, 22, 4), (h1 + 14, 1, 6, 17, 4), (r.at(12, 0), 1, 8, 24, 5), (r.at(12, 22), 1, 8, 17, 4), (r.at(13, -14), 1, 6, 20, 4),
                               (r.at(8, 14), 1, 8, 18, 4), (r.at(9, 4), 1, 8, 23, 5), (r.at(13, -8), -1, 7, 18, 4), (r.at(7, 6), -1, 8, 20, 4), (r.at(7, 26), -1, 12, 25, 5)):
        k.beside(s, side, off, "tower%d_%d" % (h, w), lambda h=h, w=w: C.tower(h, w, h, C.AMBER if h % 2 else C.GREEN), w + 1, face=False, dy=-0.6)
    for s0, s1, side in ((r.at(9, 12), h0 - 22, 1), (h1 + 22, r.at(12, -6), 1), (r.at(12, 6), r.at(12, 18), 1), (r.at(12, 28), r.at(13, -20), 1)):
        for s in np.arange(s0, s1, 12.0):
            k.beside(s, side, 6.5, "wall", C.wall, 5.0, face=False, dy=-0.6)
    # ---- gates over the road
    for q, s in enumerate((r.at(7, -6), r.at(12, 10))):
        k.over(s, "gate%d" % q, lambda half: C.gate_house(half), y=-0.1)
        k.bare[r.span(s - 5, s + 5)] = True
        x, y, z, _ = r.point(s, 0)
        b.spots.append((x, z, 18))
        lamp(x, y + 6.0, z, C.AMBER, 900)
    # ---- the broken bridge over the moat
    k.banks(g0, g1, C.bridge_bank)
    for s, side in ((g0 - 13, 1), (g0 - 13, -1), (g1 + 6, 1), (g1 + 6, -1)):
        k.beside(s, side, 2.4, "tower14_3", lambda: C.tower(14.0, 3, 5, C.GREEN), 3, face=False, y=r.y[r.i(s)] - 5, force=True)
        x, y, z, _ = r.point(s, side * 7)
        lamp(x, y + 5, z, C.GREEN, 700)

    # ---- the graveyard inside the loop by the start, crooked houses on the other side
    for q, s in enumerate((-40, -22, 22, 40, 60, r.at(3, -6), r.at(3, 22), r.at(4, 6), r.at(5, -16), r.at(16, 0), r.at(16, 24), r.at(17, 2))):
        side = 1 if q < 9 else -1
        t = k.beside(s, side, 10 + (q % 3) * 1.5, "house%d" % (q % 4), lambda q=q: C.house(q % 4), 5, rnd.uniform(-12, 12))
        if t:
            k.pools.append((t[0], t[2], 9.0, (1.0, 0.72, 0.34)))
    k.beside(-4, -1, 22, "crypt", C.crypt, 5)
    k.beside(r.at(2, 10), -1, 16, "crypt", C.crypt, 5)
    k.beside(r.at(17, 10), 1, 14, "crypt", C.crypt, 5)

    def yard(x, z, y, d):
        v = rnd.randrange(3)
        b.put("grave%d" % v, lambda: C.grave(v), x, z, y - 0.05, rnd.choice((0, 180)) + rnd.uniform(-14, 14), rnd.uniform(1.2, 1.7))
    b.scatter(64, 1.3, yard, 2.5, 44, 1.6, 9, where=lambda x, z, y, d: 48 * S < z < 98 * S and abs(x) < 96 * S, tries=60)
    b.scatter(22, 1.3, yard, 1.0, 20, 1.6, 30)
    # ---- crooked trees, pumpkins, mushrooms that glow
    b.scatter(60, 2.4, lambda x, z, y, d: b.put("dtree%d" % rnd.randrange(4), lambda v=rnd.randrange(4): C.dead_tree(v + 1, 7.0 + v), x, z, y - 0.3, rnd.uniform(0, 360), rnd.uniform(0.9, 1.35)), 2.0, 60, 1.2, 40)

    def patch(x, z, y, d):
        b.put("jack", lambda: C.pumpkin(0.6, True), x, z, y - 0.05, rnd.uniform(-60, 60) + (0 if z < 0 else 180), rnd.choice((1.0, 1.5, 2.2)), r=0.8)
        k.pools.append((x, z, 3.2, (1.0, 0.66, 0.25)))
    b.scatter(46, 1.2, patch, 0.9, 9, 1.0, 40)
    b.scatter(30, 1.2, patch, 1.0, 40, 1.0, 12, where=lambda x, z, y, d: x > 60 * S)

    def glow_shroom(x, z, y, d):
        v = rnd.randrange(3)
        b.put("shroom%d" % v, lambda: C.shroom(v), x, z, y - 0.05, 0, rnd.uniform(0.8, 1.7))
        k.pools.append((x, z, 3.4, ((0.40, 0.95, 1.0), (1.0, 0.45, 0.85), (0.50, 1.0, 0.45))[v]))
    b.scatter(54, 0.9, glow_shroom, 0.9, 40, 0.5, 40)
    b.scatter(26, 0.8, lambda x, z, y, d: b.put("ghost%d" % rnd.randrange(3), lambda v=rnd.randrange(3): C.ghost(v), x, z, y + 0.2, rnd.uniform(0, 360), rnd.uniform(1.0, 1.5), extra=lambda v: (0.0, 1.0)), 1.0, 20, 1.0, 40)
    for s, side in ((-30, -1), (30, -1), (r.at(4, -10), 1), (r.at(15, 0), -1), (r.at(8, -4), -1), (r.at(14, 8), 1)):
        t = k.beside(s, side, 4.5, "cauldron", C.cauldron, 1.4, 0, 1.3)
        if t:
            k.pools.append((t[0], t[2], 5.0, (0.45, 1.0, 0.40)))
            lamp(t[0], t[1] + 3, t[2], C.GREEN, 260)
    b.scatter(24, 1.4, lambda x, z, y, d: b.put("rock%d" % rnd.randrange(3), lambda v=rnd.randrange(3): PR.rock(1.0, v + 1, (C.STONE[3], C.STONE[1])), x, z, y - 0.3, rnd.uniform(0, 360), rnd.uniform(0.9, 2.2)), 1.6, 60, -1.0, 40)
    # ---- along the road
    k.barrier(4.0, "fence", lambda s: C.fence(4.0))
    s, q = 34.0, 0
    while s < r.length - 16:
        i = r.i(s)
        if not (r.gap[i] or k.bare[i]):
            for side in (1 if q % 2 else -1,):
                x, y, z, yaw = r.point(s, k.out(s, side, 1.5))
                if k.clear(x, z, 0.6) and b.free(x, z, 0.8):
                    col = (C.AMBER, C.GREEN, C.PINK)[q % 3] if q % 4 == 3 else C.AMBER
                    b.put("lamp%d" % ((C.AMBER, C.GREEN, C.PINK).index(col)), lambda col=col: C.lamp_post(col), x, z, y - 0.3, 0, r=1.0)
                    x, y, z, _ = r.point(s, side * (r.w[i] - 1.0))
                    lamp(x, y + 4.6, z, col, 620)
        s += 19.0
        q += 1
    k.chevrons([r.at(*q) for q in ((3, -8), (3, 12), (4, 4), (5, -4), (5, 14), (6, 0), (7, 16), (8, -4), (8, 12), (9, -6), (9, 10), (12, -10), (13, -18), (14, 22), (15, 6), (15, 24), (16, 8), (16, 26), (17, 8))], C.PINK, C.GHOST)
    for q in range(16):
        a = q * 2.4
        b.put("bat", C.bat, math.sin(a) * (30 + q * 8), math.cos(a) * (30 + q * 8) - 10, 30 + (q * 7) % 22, q * 50, 1.3 + (q % 3) * 0.4)

    # ---- far away
    for q in range(12):
        t = q * 0.524 + 0.2
        dist = 345 + 45 * math.sin(q * 2.1)
        h = 50 + 26 * (q % 3)
        b.put("spire%d" % (q % 6), lambda h=h, q=q: C.far_spire(h, q % 6), math.sin(t) * dist, math.cos(t) * dist, -4, q * 30, far=True)
    for q in range(10):
        t = q * 0.63 + 0.3
        dist = 440 + 30 * math.sin(q * 1.7)
        b.put("fmount%d" % (q % 3), lambda q=q: PR.massif(110, 84 + 22 * (q % 3), q % 3 + 7, rgb("39346a"), rgb("2e3a5e")), math.sin(t) * dist, math.cos(t) * dist, -4, 0, far=True)

    # ---- simulation
    for s, u in ((r.at(1, 16), -3.0), (r.at(4, 20), 2.5), (h0 - 12, 0.0), (g1 + 20, 0.0), (r.at(16, 14), 3.0)):
        b.pad(s, u)
    b.box_row(r.at(2, -14))
    b.box_row(r.at(6, 12), (-4.5, -1.5, 1.5, 4.5))
    b.box_row(h1 + 8)
    b.box_row(r.at(15, 14), (-4.5, -1.5, 1.5, 4.5))
    b.coin_row(r.at(0, 24), 4, 5)
    b.coin_row(r.at(3, 0), -4, 6, du=0.5)
    b.coin_row(r.at(5, 2), 3, 5)
    b.coin_row(r.at(7, 14), -3, 6, du=0.9)
    b.coin_row(h0 + 6, 0, 10, 5.0)
    b.coin_row(g0 + 6, 0, 5, 5.0)
    b.coin_row(r.at(15, -14), -3, 5)
    b.coin_row(r.at(17, 4), 3, 5)
    for s, u0, u1, period, phase in ((r.at(3, 26), -5.5, 0.5, 6.4, 0.0), (h0 + 30, 4.5, -4.5, 8.4, 0.4), (r.at(16, 34), 5.5, -0.5, 6.6, 0.7)):
        b.movers.append(dict(s=s, u0=u0, u1=u1, period=period, phase=phase, r=1.1, model="spook", style="walk", hit="spin", size=1.0))
    b.movers.append(dict(s=r.at(8, 2), u0=-5.2, u1=-2.6, period=5.2, phase=0.0, r=1.6, model="jack", style="roll", hit="flip", roll=36.0, size=1.0))
    b.movers.append(dict(s=r.at(5, -26), u0=5.2, u1=2.6, period=5.6, phase=0.45, r=1.6, model="jack", style="roll", hit="flip", roll=36.0, size=1.0))
