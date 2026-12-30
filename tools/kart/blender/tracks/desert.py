"""Desert of the pharaoh cats: an avenue of sphinxes, an oasis, red canyons with a rock arch, a pyramid with the road through it, a leap over a gorge."""
import math

import numpy as np

import props as PR
import props_desert as D
from geo import *  # noqa: F403
from tracklib import sm
from trackkit import Kit, around_wind, leap, pulse

POINTS = [  # x, z, y, half width
    (-62, 112, 3.0, 9.5), (0, 113, 3.0, 9.5), (66, 110, 3.0, 9.0), (118, 92, 4.0, 8.5), (138, 52, 6.0, 8.0), (104, 18, 8.0, 8.0),
    (62, -4, 9.0, 8.0), (62, -46, 11.0, 8.0), (98, -64, 13.0, 8.0), (134, -90, 15.0, 8.0), (120, -130, 16.0, 8.5), (60, -141, 16.0, 8.5),
    (-34, -136, 16.0, 9.0), (-92, -124, 10.0, 9.0), (-134, -90, 8.0, 8.5), (-132, -40, 6.0, 8.0), (-98, -8, 4.5, 8.0), (-92, 32, 3.5, 8.0),
    (-124, 62, 3.0, 8.0), (-112, 102, 3.0, 8.5),
]
THEME = dict(
    seed=31, scale=0.95, rmin=25, shoulder=3.6, blend=16, margin=66,
    tex=dict(below="desert", land="dune", side="mesa"), surfaces=["sandroad", "slabs"], tile_road=6.0, tile_land=6.0,
    road_tint=(1.0, 0.98, 0.94),
    water=dict(y=0.0, color=(0.10, 0.70, 0.66)),
    light=dict(sun=(-0.58, 0.46, 0.42), sun_power=6.4, sun_color=(1.0, 0.80, 0.52), sun_size=1.2, sky_top=(0.18, 0.44, 0.86), sky_low=(1.0, 0.82, 0.60), sky_power=0.95,
               ground=(0.62, 0.42, 0.20)),
    exposure=0.86, sat=1.14, glow=6.0,
)
S = THEME["scale"]
OASIS = (52 * S, 58 * S, 27.0)


def shape(b):
    r = b.r
    r.surf[r.span(r.length - 64, r.at(2, 10))] = 1       # the avenue is paved
    b.pyr = (r.at(11, -6), r.at(11, 58))                 # the passage of the pyramid
    i = r.span(b.pyr[0] - 14, b.pyr[1] + 14)
    r.sl[i] = r.sr[i] = 2.4
    r.surf[i] = 1
    leap(b, r.at(12, -2), 32.0, 5.0, 2.4, c1=D.BLUE, c2=D.GOLD)


def relief(b, x, z, d, inside):
    n = b.nz(x, z, 46, 2)
    m = b.nz(x + 70, z + 30, 21, 2)
    high = sm(40, -90, z)
    dunes = 2.6 + 9.0 * high + 4.0 * np.abs(np.sin((x + z * 0.35 + 14 * m) / 17.0)) * sm(3, 16, d) + 2.0 * n
    red = sm(0.05, 0.30, b.nz(x + 11, z - 60, 60, 2) + 0.25 * sm(60, -20, z)) * sm(10, 22, d)   # tables of red rock
    h = dunes + red * (10.0 + 7.0 * sm(-0.2, 0.5, n))
    h = np.where(inside, h, h + 12.0 * sm(30, 78, d) * (0.4 + np.clip(n, 0, 1)))
    k = sm(26, 12, np.abs(z - 112 * S)) * sm(110, 84, np.abs(x))        # the place of the start is flat
    h = h * (1 - k) + 3.0 * k
    q = np.hypot(x - OASIS[0], (z - OASIS[1]) * 1.25) + 6 * m
    o = sm(OASIS[2] + 18, OASIS[2], q)
    h = h * (1 - o) + 1.2 * o
    lake = sm(OASIS[2] * 0.78, OASIS[2] * 0.45, q)
    return h * (1 - lake) - 3.0 * lake


def paint_land(b, a):
    p, nr = a["pos"], a["nrm"]
    y = p[:, 1]
    n = b.nz(p[:, 0], p[:, 2], 15, 2)
    d, _ = b.land.edge(p[:, 0], p[:, 2])
    rock = sm(0.80, 0.62, nr[:, 1])
    c = np.ones((len(p), 4))
    c[:, :3] = np.array((1.0, 0.98, 0.94)) * (1.0 - 0.13 * sm(-0.2, 0.7, n))[:, None]
    q = np.hypot(p[:, 0] - OASIS[0], (p[:, 2] - OASIS[1]) * 1.25)
    green = sm(OASIS[2] + 9, OASIS[2] - 4, q + n * 9) * sm(0.2, 0.9, y)
    c[:, :3] = c[:, :3] * (1 - green[:, None]) + np.array((0.52, 0.86, 0.36)) * green[:, None]
    c[:, 3] = np.maximum(rock, sm(8.0, 13.0, y - 9.0 * sm(40, -90, p[:, 2]) + n * 2) * sm(8, 16, d))
    return b.kit.glow_on(c, p, 0.5)


def decorate(b):
    r, rnd = b.r, b.rnd
    k = b.kit = Kit(b, low=0.4)
    g0, g1 = b.gap
    k.carve(g0 + 2, g1 - 2, -5.0, 60.0, 2.6)
    k.bare[r.span(b.pyr[0] - 13, b.pyr[1] + 13)] = True
    b.auto_curbs(r, D.RUBY, D.LINEN)
    k.edge_lines((0.98, 0.90, 0.68), 0.2, 0.7, middle=(1.0, 0.78, 0.25))
    k.start(D.BLUE, D.GOLD, D.STONE[0])

    # ---- the pyramid
    s = (b.pyr[0] + b.pyr[1]) / 2
    x, y, z, yaw = r.point(s, 0)
    b.spots += [(x, z, 36), (x - 26, z, 24), (x + 26, z, 24)]
    b.put("pyramid", D.pyramid, x, z, y - 0.1, yaw, extra=pulse(0.16))
    for q in np.linspace(b.pyr[0] - 2, b.pyr[1] + 2, 6):
        for side in (-1, 1):
            x, y, z, yaw = r.point(q, side * 11.2)
            b.put("sarc", D.sarcophagus, x, z, y - 0.1, yaw + 90 * side, 1.25)
        for side in (-1, 1):
            x, y, z, yaw = r.point(q + 4.5, side * 11.0)
            b.put("brazier", D.brazier, x, z, y - 0.1, 0, 1.25)
    for side in (-1, 1):
        for q in (b.pyr[0] - 14, b.pyr[1] + 14):
            k.beside(q, side, 3.5, "sphinx", D.cat_sphinx, 3, scale=1.5, force=True, y=r.y[r.i(q)] - 0.2)

    # ---- the gorge
    k.banks(g0, g1, D.cliff_bank)
    for s, side in ((g0 - 14, 1), (g0 - 14, -1), (g1 + 5, 1), (g1 + 5, -1)):
        k.beside(s, side, 1.6, "obelisk", lambda: D.obelisk(11.0, 2), 1.5, y=r.y[r.i(s)] - 0.4, force=True, extra=pulse(0.12))
    x, y, z, yaw = r.point((g0 + g1) / 2, 0)
    for q, (u, v, h, w) in enumerate(((26, 4, 26, 6), (-28, -5, 30, 7), (48, -8, 22, 8), (-52, 6, 24, 8))):
        a = math.radians(yaw)
        b.put("needle%d" % q, lambda h=h, w=w, q=q: D.mesa(w, h, q + 3), x + math.sin(a) * v + math.cos(a) * u, z + math.cos(a) * v - math.sin(a) * u, -6.0, 0, r=w)

    # ---- the avenue: cats and obelisks, a temple behind the start
    for s in (-50, -36, 24, 38, 52, 66):
        for side in (-1, 1):
            k.beside(s, side, 4.0, "sphinx", D.cat_sphinx, 3.0)
    for s in (-43, 31, 59):
        for side in (-1, 1):
            k.beside(s, side, 4.0, "obelisk", lambda: D.obelisk(11.0, 2), 1.5, extra=pulse(0.12))
    k.beside(-6, -1, 24, "temple", D.temple, 12, extra=pulse(0.05))
    k.beside(r.at(2, 24), 1, 14, "bighead", D.big_head, 9, 0, 1.25)
    k.beside(r.at(15, 8), -1, 12, "bighead", D.big_head, 9, -10, 1.0)
    # ---- the arch and the red rocks
    for q, s in enumerate((r.at(6, 4), r.at(8, -8))):
        k.over(s, "rarch%d" % q, lambda half, q=q: D.rock_arch(half, 10.0 + q, q + 1), y=-0.2)
        k.bare[r.span(s - 5, s + 5)] = True
    for s, side, off, w, h in ((r.at(5, -6), 1, 9, 7, 15), (r.at(5, 18), -1, 9, 6, 11), (r.at(6, -12), 1, 10, 8, 18), (r.at(7, 0), -1, 9, 7, 14), (r.at(7, 22), 1, 9, 8, 20), (r.at(8, 14), 1, 10, 6, 12),
                               (r.at(9, -10), -1, 10, 7, 16), (r.at(9, 14), 1, 12, 9, 22), (r.at(13, 6), 1, 11, 8, 17), (r.at(14, -8), -1, 11, 7, 13), (r.at(14, 16), -1, 12, 8, 19), (r.at(16, -10), 1, 10, 6, 12)):
        k.beside(s, side, off, "mesa%d" % h, lambda w=w, h=h: D.mesa(w, h, h), w, rnd.choice((0, 90, 180, 270)), face=False, dy=-1.0)
    # ---- a ruined hall by the west bend
    for q, s in enumerate(np.arange(r.at(16, 6), r.at(17, 20), 7.0)):
        for side in (-1, 1):
            br = (q + (side > 0)) % 3 == 1
            k.beside(s, side, 2.6, "col%d" % (br * (1 + q % 2)), lambda br=br, q=q: D.lotus_column(8.0, q % 2, br), 1.4)
    for s, side in ((r.at(16, 16), 1), (r.at(17, 8), -1), (r.at(12, -30), 1)):
        k.beside(s, side, 7.0, "fallen", D.fallen_column, 3, 30)
    # ---- the oasis and the camp
    tents = (D.RUBY, D.BLUE, D.TURQ)
    for q, (a, rad) in enumerate(((0.4, 33), (1.3, 34), (2.4, 34), (4.2, 33), (5.2, 35))):
        x, z = OASIS[0] + math.sin(a) * rad, OASIS[1] + math.cos(a) * rad
        if k.clear(x, z, 4) and b.free(x, z, 3):
            b.put("tent%d" % (q % 3), lambda q=q: D.tent(tents[q % 3], q), x, z, k.ground(x, z) - 0.2, math.degrees(a) + 180, r=4)
    for q, (a, rad) in enumerate(((0.8, 28), (1.0, 31), (3.3, 29), (4.7, 28), (5.7, 30))):
        x, z = OASIS[0] + math.sin(a) * rad, OASIS[1] + math.cos(a) * rad
        if k.clear(x, z, 2) and b.free(x, z, 1.5):
            b.put("camel", D.camel, x, z, k.ground(x, z) - 0.1, rnd.uniform(0, 360), 1.25, r=2)

    def palm(x, z, y, d):
        v = rnd.randrange(3)
        b.put("palm%d" % v, lambda: PR.palm(6.5 + v * 1.2, 1.4, v + 1), x, z, y - 0.3, rnd.uniform(0, 360), extra=around_wind(0.05))
    b.scatter(26, 2.0, palm, 1.5, 60, 0.4, 5, where=lambda x, z, y, d: 17 < math.hypot(x - OASIS[0], (z - OASIS[1]) * 1.25) < OASIS[2] + 9, tries=80)
    b.scatter(22, 1.0, lambda x, z, y, d: b.put("bush%d" % rnd.randrange(2), lambda v=rnd.randrange(2): PR.bush(1.0, v + 1), x, z, y - 0.1, 0, rnd.uniform(0.8, 1.6)), 1.0, 60, 0.3, 5,
              where=lambda x, z, y, d: math.hypot(x - OASIS[0], (z - OASIS[1]) * 1.25) < OASIS[2] + 8, tries=80)
    # ---- along the road
    k.barrier(4.0, "rail", lambda s: D.rail(4.0))
    k.lamps(24.0, "brazier", D.brazier, 1.7, color=(1.0, 0.72, 0.36), rad=6.5, first=80)
    k.chevrons([r.at(*q) for q in ((3, -10), (3, 8), (4, 2), (5, -4), (6, 2), (6, 16), (7, 4), (8, 10), (9, -4), (9, 10), (13, 14), (14, 4), (15, 4), (16, 0), (17, 12), (18, 0), (19, -8))], D.RUBY, D.LINEN)
    b.scatter(40, 1.4, lambda x, z, y, d: b.put("cactus%d" % rnd.randrange(3), lambda v=rnd.randrange(3): D.cactus(2.5 + v, v + 1), x, z, y - 0.2, rnd.uniform(0, 360)), 1.2, 34, 2.4, 40)
    b.scatter(44, 1.6, lambda x, z, y, d: b.put("rock%d" % rnd.randrange(4), lambda v=rnd.randrange(4): PR.rock(1.0, v + 1, (D.RED[2], D.RED[3])), x, z, y - 0.3, rnd.uniform(0, 360), rnd.uniform(0.8, 2.6)), 1.6, 40, 0.2, 40)
    b.scatter(26, 0.8, lambda x, z, y, d: b.put("jar%d" % rnd.randrange(3), lambda v=rnd.randrange(3): D.jar(v), x, z, y - 0.05, rnd.uniform(0, 360), rnd.uniform(0.9, 1.6)), 0.7, 8, 1.0, 40)
    b.scatter(16, 6.0, lambda x, z, y, d: b.put("dmesa%d" % rnd.randrange(3), lambda v=rnd.randrange(3): D.mesa(7.0 + v, 11 + v * 5, v + 11), x, z, y - 1.0), 14, 66, 2.0, 40)
    b.scatter(16, 3.0, lambda x, z, y, d: b.put("sphinx", D.cat_sphinx, x, z, y - 0.5, rnd.uniform(0, 360)), 6, 30, 2.4, 14)

    # ---- far away
    for q, (a, dist, w) in enumerate(((3.05, 340, 150), (2.62, 400, 114), (3.5, 420, 96), (0.5, 380, 120), (5.0, 400, 108), (4.5, 380, 138))):
        b.put("fpyr%d" % w, lambda w=w: D.far_pyramid(w), math.sin(a) * dist, math.cos(a) * dist, -4, 45 if q % 2 else 0, far=True)
    for q in range(14):
        a = q * 0.449 + 0.1
        dist = 250 + 40 * math.sin(q * 2.1)
        b.put("dune%d" % (q % 3), lambda q=q: D.dune(84, 22, q % 3 + 1), math.sin(a) * dist, math.cos(a) * dist, -1, math.degrees(a), 1.25, far=True)
    for q in range(10):
        a = q * 0.63 + 0.3
        dist = 430 + 30 * math.sin(q * 1.7)
        b.put("fmesa%d" % (q % 3), lambda q=q: PR.massif(95, 74 + 22 * (q % 3), q % 3 + 7, D.RED[2], D.RED[0]), math.sin(a) * dist, math.cos(a) * dist, -4, 0, far=True)
    cols = ((D.RUBY, D.GOLD, PR.WHITE_), (D.TURQ, PR.WHITE_, D.BLUE), (PR.PINK, D.GOLD, PR.VIOLET))
    for q, (x, z, y) in enumerate(((20, 10, 52), (-70, -70, 60), (150, 0, 46), (-20, 190, 56))):
        b.put("bal%d" % (q % 3), lambda q=q: PR.balloon(*cols[q % 3]), x, z, y, 0, 1.5, far=True)

    # ---- simulation
    for s, u in ((r.at(1, 10), -3.0), (r.at(4, 14), 2.5), (r.at(9, 18), 0.0), (g1 + 22, 0.0), (r.at(15, -10), -3.0), (r.at(18, 4), 3.0)):
        b.pad(s, u)
    b.box_row(r.at(2, -16))
    b.box_row(r.at(7, -12), (-4.5, -1.5, 1.5, 4.5))
    b.box_row(r.at(14, -4))
    b.coin_row(r.at(0, 26), 4, 5)
    b.coin_row(r.at(3, 4), -4, 6, du=0.5)
    b.coin_row(r.at(5, 6), 3, 5)
    b.coin_row(r.at(8, -2), -3, 6, du=0.9)
    b.coin_row(b.pyr[0] + 6, 0, 8, 4.0)
    b.coin_row(g0 + 6, 0, 5, 4.5)
    b.coin_row(r.at(16, 0), -3, 6)
    b.coin_row(r.at(17, 12), 3, 5)
    for s, u0, u1, period, phase, model, rad in ((r.at(4, -8), -5.5, 1.0, 6.0, 0.0, "scarab", 1.1), (r.at(10, 40), -5.0, 5.0, 8.0, 0.3, "mummy", 1.0), (r.at(15, 20), 5.5, -1.0, 6.4, 0.5, "scarab", 1.1)):
        b.movers.append(dict(s=s, u0=u0, u1=u1, period=period, phase=phase, r=rad, model=model, style="walk", hit="spin", size=1.0))
