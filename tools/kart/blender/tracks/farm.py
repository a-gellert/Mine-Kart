"""Autumn farm: a harvest fair at the start, a covered bridge, maples, a maze of corn, the road through a barn and a leap over the river."""
import math

import numpy as np

import props as PR
import props_farm as F
from geo import *  # noqa: F403
from tracklib import sm
from trackkit import Kit, around_wind, leap, pulse

POINTS = [  # x, z, y, half width
    (-70, 102, 3.0, 9.5), (0, 105, 3.0, 9.5), (70, 101, 3.0, 9.0), (122, 80, 4.5, 8.5), (144, 34, 6.0, 8.0), (138, -10, 7.0, 8.0),
    (98, -32, 9.0, 8.0), (50, -20, 8.0, 8.0), (8, -4, 7.0, 8.0), (-32, -22, 7.0, 8.0), (-32, -70, 9.0, 8.0), (-50, -116, 10.0, 8.5),
    (-94, -136, 10.0, 8.5), (-134, -110, 9.0, 8.5), (-142, -60, 8.0, 8.5), (-142, -6, 8.0, 8.5), (-144, 44, 3.0, 8.5), (-122, 88, 3.0, 9.0),
]
THEME = dict(
    seed=47, scale=1.02, rmin=27, shoulder=3.4, blend=16, margin=66,
    tex=dict(below="farm", land="straw", side="soil"), surfaces=["farmroad", "wood"], tile_road=5.5, tile_land=5.5,
    road_tint=(1.0, 0.98, 0.95),
    water=dict(y=0.0, color=(0.12, 0.46, 0.70)),
    light=dict(sun=(-0.52, 0.52, 0.50), sun_power=5.8, sun_color=(1.0, 0.86, 0.62), sun_size=1.4, sky_top=(0.22, 0.48, 0.95), sky_low=(0.90, 0.90, 0.86), sky_power=1.0,
               ground=(0.48, 0.36, 0.16)),
    exposure=0.88, sat=1.14, glow=5.0,
)
S = THEME["scale"]


def river_z(x):
    return (27 + 9 * np.sin(np.asarray(x) / 27.0)) * S


# x0, x1, z0, z1, what grows
FIELDS = [(-108, -62, 44, 82, "corn"), (-52, -8, 44, 86, "pumpkin"), (4, 50, 42, 84, "wheat"), (58, 98, 34, 70, "sun"), (22, 84, -92, -50, "corn"), (92, 140, -96, -52, "wheat"), (-112, -62, -92, -46, "wheat"),
          (-116, -68, -34, 4, "pumpkin"), (-22, 14, -80, -34, "sun"), (24, 80, -140, -102, "pumpkin")]
FIELDS = [(a * S, b * S, c * S, d * S, k) for a, b, c, d, k in FIELDS]


def shape(b):
    r = b.r
    b.bridge = (r.at(4, -6), r.at(4, 26))
    i = r.span(*b.bridge)
    r.bridge[i] = True
    r.surf[i] = 1
    r.sl[i] = r.sr[i] = 1.8
    b.barn = (r.at(14, -10), r.at(14, 38))
    i = r.span(b.barn[0] - 6, b.barn[1] + 6)
    r.sl[i] = r.sr[i] = 2.2
    r.surf[r.span(b.barn[0], r.at(15, 22))] = 1
    leap(b, r.at(15, 18), 30.0, 4.6, 2.4, c1=F.RED[0], c2=F.CREAM, flat=50)


def fields(x, z):
    """How much of a field is here, and its number."""
    k, n = np.zeros(len(x)), np.full(len(x), -1)
    for q, (a, b, c, d, _) in enumerate(FIELDS):
        e = np.minimum(np.minimum(x - a, b - x), np.minimum(z - c, d - z))
        m = sm(-3, 1, e)
        n = np.where(m > k, q, n)
        k = np.maximum(k, m)
    return k, n


def relief(b, x, z, d, inside):
    n = b.nz(x, z, 52, 2)
    m = b.nz(x + 70, z + 30, 20, 2)
    south = sm(20, -80, z)
    h = 3.0 + 5.5 * south + 2.6 * n + 0.8 * m
    h = np.where(inside, h, h + 14.0 * sm(26, 80, d) * (0.35 + np.clip(n, 0, 1)))
    k, _ = fields(x, z)
    base = 3.0 + 5.0 * south
    h = h * (1 - k) + base * k
    q = sm(26, 12, np.abs(z - 102 * S)) * sm(116, 90, np.abs(x))
    h = h * (1 - q) + 3.0 * q
    w = np.abs(z - river_z(x)) + 2.0 * m
    r = sm(17, 6.5, w)
    return h * (1 - r) - 3.0 * r


def paint_land(b, a):
    p, nr = a["pos"], a["nrm"]
    y = p[:, 1]
    n = b.nz(p[:, 0], p[:, 2], 17, 2)
    k, q = fields(p[:, 0], p[:, 2])
    kinds = np.array([dict(corn=0, pumpkin=1, wheat=2, sun=3)[f[4]] for f in FIELDS] + [9])[q]
    c = np.ones((len(p), 4))
    grass = np.array((0.60, 0.96, 0.52))
    dry = np.array((1.0, 0.96, 0.86))
    t = sm(-0.35, 0.45, n)[:, None]
    c[:, :3] = grass * t + dry * (1 - t)
    soil = (k > 0.5) & ((np.floor(p[:, 0] / 2.0) % 2 == 0) | (kinds != 1))
    c[:, 3] = np.where(soil, 1.0, 0.0)
    c[:, :3] = np.where((k > 0.5)[:, None], np.array((1.0, 0.95, 0.9)), c[:, :3])
    c[:, 3] = np.maximum(c[:, 3], np.maximum(sm(0.80, 0.62, nr[:, 1]), sm(1.0, 0.3, y)))
    return b.kit.glow_on(c, p, 0.4)


def decorate(b):
    r, rnd = b.r, b.rnd
    k = b.kit = Kit(b, low=0.6)
    g0, g1 = b.gap
    a, z_ = b.bridge
    k.bare[r.span(b.barn[0] - 3, g0)] = True
    k.carve(a + 2, z_ - 2, -3.0, 60.0, 1.2)
    k.carve(g0 + 1, g1 - 1, -3.0, 60.0, 2.0)
    b.auto_curbs(r, F.RED[0], F.CREAM)
    k.edge_lines((1.0, 0.92, 0.72), 0.2, 0.7, middle=(1.0, 0.84, 0.34))
    k.start(F.RED[0], F.CREAM, F.STRAW[0])

    # ---- the bridge with a roof
    b.deck(r, a, z_, None, None, depth=1.0, color=F.WOOD[0])
    x, y, z, yaw = r.point((a + z_) / 2, 0)
    i = r.i((a + z_) / 2)
    b.spots.append((x, z, 14))
    b.put("cbridge", lambda: F.covered_bridge(z_ - a, r.w[i] + 1.9), x, z, y - 0.1, yaw)
    # ---- the barn over the road
    s = (b.barn[0] + b.barn[1]) / 2
    x, y, z, yaw = r.point(s, 0)
    i = r.i(s)
    b.spots += [(x, z + q, 18) for q in (-18, 0, 18)]
    b.put("bigbarn", lambda: F.big_barn(b.barn[1] - b.barn[0], r.w[i] + 2.4), x, z, y - 0.1, yaw)
    for q in range(4):
        for side in (-1, 1):
            x, y, z, yaw = r.point(b.barn[0] + 7 + q * 12, side * 12.6)
            b.put("cow%d" % (q % 2), lambda q=q: F.cow(q), x, z, y + 0.6, yaw + 90 * side, 1.3)
    k.banks(g0, g1, F.wall_bank)
    for s, side in ((b.barn[1] + 6, 1), (b.barn[1] + 6, -1)):
        k.beside(s, side, 0.6, "stack", F.hay_stack, 2, y=r.y[r.i(s)] - 0.3, force=True)
    k.beside(b.barn[0] - 12, 1, 8, "silo", F.silo, 4)
    k.beside(b.barn[0] - 4, 1, 12, "silo", F.silo, 4)
    k.beside(b.barn[0] - 10, -1, 9, "bpump", F.big_pumpkin, 5, extra=pulse(0.0))

    # ---- the fair at the start
    k.beside(20, 1, 12, "barn", F.barn, 8)
    k.beside(44, 1, 14, "house0", lambda: F.house(), 7)
    k.beside(-36, 1, 13, "house1", lambda: F.house(rgb("cfe6ff")), 7)
    k.beside(70, 1, 13, "bpump", F.big_pumpkin, 5)
    k.beside(-14, 1, 14, "wmill", F.windmill, 6, 0, 1.15)
    k.beside(r.at(6, 8), 1, 14, "wmill", F.windmill, 6, 20, 1.15)
    k.beside(r.at(9, 10), -1, 16, "wmill", F.windmill, 6, -20, 1.15)
    k.beside(r.at(5, 4), 1, 12, "barn", F.barn, 8)
    k.beside(r.at(5, 24), 1, 10, "silo", F.silo, 4)
    k.beside(r.at(7, 20), 1, 12, "house2", lambda: F.house(rgb("ffc9a8")), 7)
    k.beside(r.at(8, 6), -1, 11, "bpump", F.big_pumpkin, 5)
    k.beside(r.at(11, 10), 1, 12, "barn", F.barn, 8)
    k.beside(r.at(12, 20), 1, 12, "house0", lambda: F.house(), 7)
    k.beside(r.at(13, 4), 1, 11, "silo", F.silo, 4)
    k.beside(r.at(17, 4), 1, 12, "bpump", F.big_pumpkin, 5)
    k.beside(r.at(3, 10), 1, 12, "house2", lambda: F.house(rgb("ffc9a8")), 7)
    # ---- the fields
    for f, (x0, x1, z0, z1, kind) in enumerate(FIELDS):
        L = dict(corn=6.6, wheat=6.4, sun=5.2, pumpkin=5.6)[kind]
        nx, nz = int((x1 - x0) / L), int((z1 - z0) / L)
        for i in range(nx):
            for j in range(nz):
                x, z = x0 + (i + 0.5) * (x1 - x0) / nx, z0 + (j + 0.5) * (z1 - z0) / nz
                edge = i in (0, nx - 1) or j in (0, nz - 1)
                if not (k.clear(x, z, 3.4) and b.free(x, z, 2.0)):
                    continue
                y = k.ground(x, z)
                if kind == "corn":
                    if edge or (i % 2 == 0) or (j % 3 == 1 and rnd.random() < 0.6):
                        q = (i + j) % 2
                        b.put("corn%d" % q, lambda q=q: F.corn(q + 1), x, z, y - 0.1, 0, 1.1, r=0.5)
                elif kind == "wheat":
                    if (i + j) % 7 == 3:
                        b.put("stack", F.hay_stack, x, z, y - 0.1, rnd.choice((0, 90)), 0.9, r=1.5)
                    else:
                        b.put("wheat%d" % ((i * 3 + j) % 2), lambda q=(i * 3 + j) % 2: F.wheat(q + 1), x, z, y - 0.1, 90 * rnd.randrange(4), 1.05, extra=around_wind(0.12), r=0.5)
                elif kind == "sun":
                    q = (i + j) % 2
                    b.put("sunf%d" % q, lambda q=q: F.sunflowers(q + 1), x, z, y - 0.05, 0 if rnd.random() < 0.8 else 180, 1.2, extra=around_wind(0.08), r=0.5)
                elif rnd.random() < 0.72:
                    b.put("pump%d" % (rnd.random() < 0.25), lambda: F.pumpkin(0.6), x + rnd.uniform(-1, 1), z + rnd.uniform(-1, 1), y - 0.05, rnd.uniform(0, 360), rnd.choice((1.0, 1.5, 2.2)), r=0.8)
        b.put("scare%d" % (f % 2), lambda f=f: F.scarecrow(f), (x0 + x1) / 2, (z0 + z1) / 2, k.ground((x0 + x1) / 2, (z0 + z1) / 2) + (1.0 if kind == "corn" else 0), rnd.uniform(-40, 40), 1.5, r=1)
    # ---- maples: rows along the road and groves
    def maple(x, z, y, d):
        v = rnd.choices(range(5), (3, 3, 2, 1, 2))[0]
        b.put("tree%d" % v, lambda: F.tree(v, 7.0 + (v * 3) % 4, v + 1), x, z, y - 0.3, 90 * rnd.randrange(4), rnd.uniform(0.9, 1.2), extra=around_wind(0.02))
    for s0, s1, side in ((r.at(5, 30), r.at(7, -4), -1), (r.at(9, 14), r.at(10, 40), 1), (r.at(12, 6), r.at(13, 36), 1), (r.at(16, 14), r.at(17, 40), 1), (r.at(2, 10), r.at(3, 30), 1)):
        for q in np.arange(s0, s1, 11.0):
            v = rnd.randrange(3)
            k.beside(q, side, 3.4, "tree%d" % v, lambda v=v: F.tree(v, 7.0 + (v * 3) % 4, v + 1), 2.4, rnd.choice((0, 90, 180)), extra=around_wind(0.02))
    b.scatter(54, 2.6, maple, 3.0, 64, 1.2, 40)
    # ---- along the road
    k.barrier(4.0, "fence", lambda s: F.fence(4.0))
    k.lamps(26.0, "lantern", F.lantern, 1.3, color=(1.0, 0.82, 0.45), rad=5.5, first=60)
    k.chevrons([r.at(*q) for q in ((3, -8), (3, 12), (4, -14), (5, 2), (6, -6), (6, 10), (8, -4), (8, 14), (9, 0), (9, 16), (11, -8), (11, 12), (12, 6), (13, 0), (13, 18), (16, 22), (17, 6))], F.RED[0], F.CREAM)
    b.scatter(36, 1.0, lambda x, z, y, d: b.put("bale", F.hay_bale, x, z, y - 0.05, rnd.uniform(0, 360), rnd.uniform(0.9, 1.3)), 1.0, 10, 1.0, 40)
    b.scatter(34, 1.0, lambda x, z, y, d: b.put("pump1", lambda: F.pumpkin(0.6), x, z, y - 0.05, rnd.uniform(0, 360), rnd.uniform(0.9, 2.0)), 0.8, 9, 1.0, 40)
    b.scatter(18, 1.0, lambda x, z, y, d: b.put("apples", F.apples, x, z, y - 0.05, rnd.uniform(0, 360), 1.2), 0.8, 7, 1.0, 40)
    b.scatter(24, 1.6, lambda x, z, y, d: b.put("cow%d" % rnd.randrange(2), lambda v=rnd.randrange(2): F.cow(v), x, z, y - 0.05, rnd.uniform(0, 360), 1.2), 3, 40, 1.4, 40)
    b.scatter(60, 1.2, lambda x, z, y, d: b.put("bush%d" % rnd.randrange(2), lambda v=rnd.randrange(2): PR.bush(1.0, v + 1), x, z, y - 0.1, 0, rnd.uniform(0.8, 1.5)), 1.0, 50, 0.6, 40)
    b.scatter(26, 1.4, lambda x, z, y, d: b.put("rock%d" % rnd.randrange(3), lambda v=rnd.randrange(3): PR.rock(1.0, v + 1, (rgb("978a82"), rgb("b8aaa0"))), x, z, y - 0.3, rnd.uniform(0, 360), rnd.uniform(0.8, 1.8)), 1.6, 60, -1.0, 2.0)
    b.scatter(16, 0.6, lambda x, z, y, d: b.put("crow", F.crow, x, z, y, rnd.uniform(0, 360), 1.3), 0.8, 8, 1.4, 40)

    # ---- far away
    for q in range(14):
        t = q * 0.449 + 0.1
        dist = 262 + 34 * math.sin(q * 2.1)
        b.put("fhill%d" % (q % 3), lambda q=q: F.far_hill(92, 26, q % 3 + 1), math.sin(t) * dist, math.cos(t) * dist, -1, math.degrees(t), 1.15, far=True)
    for q in range(9):
        t = q * 0.70 + 0.3
        dist = 430 + 30 * math.sin(q * 1.7)
        b.put("fmount%d" % (q % 3), lambda q=q: PR.massif(110, 74 + 18 * (q % 3), q % 3 + 7, rgb("7f86a8"), rgb("a88a78")), math.sin(t) * dist, math.cos(t) * dist, -4, 0, far=True)
    cols = ((F.RED[0], F.CREAM, F.PUMP[0]), (F.PUMP[0], F.STRAW[2], F.RED[0]), (rgb("3f9ae8"), F.CREAM, F.STRAW[2]))
    for q, (x, z, y) in enumerate(((10, 30, 50), (-90, -30, 58), (150, -60, 46), (-30, 190, 56), (90, 60, 66))):
        b.put("bal%d" % (q % 3), lambda q=q: PR.balloon(*cols[q % 3]), x, z, y, 0, 1.5, far=True)

    # ---- simulation
    for s, u in ((r.at(1, 20), 3.0), (r.at(5, 14), -2.5), (r.at(8, 4), 2.5), (r.at(10, 24), 0.0), (g1 + 16, 0.0), (r.at(12, 24), -3.0)):
        b.pad(s, u)
    b.box_row(r.at(2, -10))
    b.box_row(r.at(7, -2), (-4.5, -1.5, 1.5, 4.5))
    b.box_row(r.at(12, -6))
    b.coin_row(r.at(0, 30), -4, 5)
    b.coin_row(r.at(3, 8), 4, 6, du=-0.5)
    b.coin_row(a + 5, 0, 6, 4.0)
    b.coin_row(r.at(6, 8), 3, 5)
    b.coin_row(r.at(9, 2), -3, 6, du=0.9)
    b.coin_row(b.barn[0] + 6, 3.5, 6, 4.0)
    b.coin_row(b.barn[0] + 6, -3.5, 6, 4.0)
    b.coin_row(g0 + 6, 0, 5, 4.0)
    b.coin_row(r.at(17, 0), -3, 5)
    b.movers.append(dict(s=r.at(5, 22), u0=-5.2, u1=-2.8, period=5.0, phase=0.0, r=1.7, model="haybale", style="roll", hit="flip", roll=44.0, size=1.0))
    b.movers.append(dict(s=r.at(10, -20), u0=5.2, u1=2.8, period=5.4, phase=0.45, r=1.7, model="haybale", style="roll", hit="flip", roll=44.0, size=1.0))
    b.movers.append(dict(s=r.at(3, -20), u0=3.8, u1=3.8, period=10.0, phase=0.2, r=1.6, model="tractor", style="drive", hit="spin", roll=60.0, size=1.0))
    b.movers.append(dict(s=r.at(8, -18), u0=-5.5, u1=0.5, period=6.6, phase=0.3, r=1.0, model="sheep", style="walk", hit="spin", size=1.1))
    b.movers.append(dict(s=r.at(12, 36), u0=5.5, u1=-1.0, period=6.4, phase=0.6, r=1.0, model="sheep", style="walk", hit="spin", size=1.1))
