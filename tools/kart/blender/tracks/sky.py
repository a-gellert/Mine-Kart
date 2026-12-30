"""Islands in the clouds: rainbow roads without a fence, a long glide over a sea of clouds, a white castle, waterfalls that never land."""
import math

import numpy as np

import props as PR
import props_sky as K
from geo import *  # noqa: F403
from tracklib import OPEN, sm
from trackkit import Kit, around_wind, leap, pulse

POINTS = [  # x, z, y, half width
    (-54, 118, 18.0, 9.5), (10, 121, 18.0, 9.5), (70, 114, 18.0, 9.0), (118, 86, 19.0, 9.0), (128, 38, 21.0, 9.0), (98, -2, 23.0, 8.5),
    (94, -44, 25.0, 8.0), (128, -82, 27.0, 8.0), (112, -128, 29.0, 8.5), (58, -144, 30.0, 8.5), (0, -138, 30.0, 8.5), (-62, -132, 21.0, 9.0),
    (-114, -124, 20.0, 9.0), (-142, -82, 20.0, 9.0), (-124, -34, 20.5, 9.0), (-88, -4, 20.5, 8.0), (-86, 40, 19.0, 8.0), (-120, 74, 18.0, 8.5), (-104, 108, 18.0, 9.0),
]
DOWN = 6.0
THEME = dict(
    seed=77, scale=0.94, rmin=27, shoulder=3.0, blend=5, margin=62,
    tex=dict(below="sky", land="meadow", side="marble"), surfaces=["skyroad", "rainbow"], tile_road=8.0, tile_land=6.0,
    road_tint=(0.92, 0.93, 0.98),
    water=dict(y=DOWN, color=(0.97, 0.93, 0.99), material="clouds"),
    light=dict(sun=(-0.60, 0.40, 0.50), sun_power=5.4, sun_color=(1.0, 0.84, 0.68), sun_size=1.8, sky_top=(0.34, 0.56, 1.0), sky_low=(1.0, 0.86, 0.90), sky_power=1.05,
               ground=(0.80, 0.70, 0.86)),
    exposure=0.80, sat=1.14, glow=3.2,
)
S = THEME["scale"]
# islands beside the road: x, z, radius, height
ISLES = [(18, 26, 40, 17.5), (-34, -72, 26, 23.0), (44, -88, 24, 26.0), (-28, 76, 22, 17.0), (150, -20, 18, 22.0), (-170, -30, 20, 19.0), (30, 160, 26, 17.0), (-60, 158, 20, 17.0), (160, 110, 20, 18.0), (-24, -178, 22, 22.0)]
ISLES = [(a * S, b * S, c, h) for a, b, c, h in ISLES]


def shape(b):
    r = b.r
    b.bows = [(r.at(3, 6), r.at(4, 34)), (r.at(12, 26), r.at(14, -8)), (r.at(16, 6), r.at(17, -8))]
    for q, (a, z) in enumerate(b.bows):
        i = r.span(a, z)
        r.bridge[i] = True
        r.surf[i] = 1
        r.sl[i] = r.sr[i] = 0.7
        r.drop[i] = 0.0
        if q < 2:
            i = r.span(a + 8, z - 8)
            r.el[i] = r.er[i] = OPEN
    leap(b, r.at(10, 0), 44.0, 8.0, 2.6, c1=K.PINK, c2=K.GOLD, flat=60)


def relief(b, x, z, d, inside):
    m = b.nz(x + 70, z + 30, 13, 2)
    n = b.nz(x, z, 30, 2)
    _, h = b.land.edge(x, z)
    rim = 9.0 + 7.0 * n + 4.0 * m
    y = np.where(d < rim, h + 0.8 * m + 1.6 * np.clip(n, 0, 1) * sm(4, 9, d), -12.0)
    for ax, az, rad, top in ISLES:
        q = np.hypot(x - ax, z - az) + 7 * n + 3 * m
        y = np.where(q < rad, np.maximum(y, top + 1.0 * m + 1.5 * sm(rad, 0, q)), y)
    return y


def paint_land(b, a):
    p, nr = a["pos"], a["nrm"]
    n = b.nz(p[:, 0], p[:, 2], 15, 2)
    c = np.ones((len(p), 4))
    warm = sm(-0.3, 0.6, n)[:, None]
    c[:, :3] = np.array((0.86, 1.0, 0.92)) * (1 - warm) + np.array((1.0, 1.0, 0.80)) * warm
    pink = sm(0.25, 0.6, b.nz(p[:, 0] + 40, p[:, 2] - 90, 22, 2))[:, None]
    c[:, :3] = c[:, :3] * (1 - pink * 0.35) + np.array((1.0, 0.72, 0.94)) * pink * 0.35
    c[:, 3] = sm(0.80, 0.62, nr[:, 1])
    return b.kit.glow_on(c, p, 0.4)


def decorate(b):
    r, rnd = b.r, b.rnd
    k = b.kit = Kit(b, low=DOWN + 4)
    g0, g1 = b.gap
    k.carve(g0 + 2, g1 - 2, -12.0, 40.0, 14.0, 0.0)
    b.auto_curbs(r, K.CORAL, K.WHITE[2])
    k.edge_lines((1.0, 0.80, 0.34), 0.26, 0.7, middle=(0.55, 0.72, 1.0))
    k.start(K.PINK, K.GOLD, K.WHITE[1], crowd=K.puff)
    k.banks(g0, g1, K.cliff)

    # ---- the rainbow roads
    for q, (a, z) in enumerate(b.bows):
        b.deck(r, a, z, None, None, depth=0.9, color=K.LILAC)
        for side in (-1, 1):
            b.along(r, a, z, side, 4.0, "bow%d" % (side + 1), lambda: K.bow_rail(4.0), -0.25, sharp=60)
        n = int((z - a) % r.length / 9)
        for t in range(n):
            for side in (-1, 1):
                x, y, zz, yaw = r.point((a + 6 + t * 9) % r.length, side * (r.w[r.i(a)] + 2.6 + 1.5 * (t % 2)))
                b.put("puffc%d" % ((t + side) % 3), lambda v=(t + side) % 3: K.cloud(4.0 + v, v + 3), x, zz, y - 3.4 - (t % 3) * 0.6, yaw + 90 * (t % 2), 1.0)
        for s in (a, z):
            for side in (-1, 1):
                x, y, zz, yaw = r.point(s % r.length, k.out(s % r.length, side, 1.6))
                b.put("column", K.column, x, zz, y - 0.4, yaw, 1.25)
        x, y, zz, yaw = r.point(((a + (z - a) % r.length * 0.5)) % r.length, 0)
        if q < 2:
            b.put("bowarch", lambda: K.rainbow(17.0, 0.9, 1.0), x, zz, y - 3.0, yaw, extra=pulse(0.03))
    # ---- the castle and the inner islands
    x, z = ISLES[0][:2]
    b.spots.append((x, z, 26))
    b.put("scastle", K.sky_castle, x, z, k.ground(x, z) - 0.6, 160, 1.0, r=24, extra=pulse(0.02))
    for q, (ax, az, rad, top) in enumerate(ISLES[1:]):
        if b.free(ax, az, 6) and k.clear(ax, az, 7):
            if q % 3 == 0:
                b.put("mill", K.mill, ax, az, k.ground(ax, az) - 0.4, rnd.uniform(0, 360), 1.2, r=6)
            elif q % 3 == 1:
                b.put("gazebo", K.gazebo, ax, az, k.ground(ax, az) - 0.3, rnd.uniform(0, 360), 1.2, r=6)
            else:
                b.put("cryst2", lambda: K.crystal(2, 9.0), ax, az, k.ground(ax, az) - 0.4, 0, 1.6, r=5, extra=pulse(0.06))
    for s, side, off in ((24, 1, 7), (r.at(2, 20), -1, 7), (r.at(6, 0), 1, 7), (r.at(9, 0), 1, 7), (r.at(11, 26), -1, 7), (r.at(15, 8), 1, 7), (r.at(18, 0), 1, 7)):
        k.beside(s, side, off, "gazebo", K.gazebo, 4)
    for s, side, off in ((-34, 1, 8), (r.at(5, 18), 1, 7), (r.at(8, 10), 1, 7), (r.at(15, 30), -1, 7)):
        k.beside(s, side, off, "mill", K.mill, 4)
    # ---- water that falls from the edges
    for q, (s, side) in enumerate(((44, -1), (r.at(2, 0), 1), (r.at(5, 8), -1), (r.at(6, 20), 1), (r.at(7, 10), -1), (r.at(9, 24), -1), (r.at(11, 40), 1), (r.at(15, 0), 1), (r.at(15, 22), 1), (r.at(18, 6), -1))):
        i = r.i(s % r.length)
        if r.bridge[i] or r.gap[i]:
            continue
        x0, y0, z0, yaw = r.point(s % r.length, 0)
        for off in np.arange(3.0, 26.0, 0.5):
            x, _, z, _ = r.point(s % r.length, k.out(s % r.length, side, off))
            if k.ground(x, z) < DOWN:
                x, _, z, _ = r.point(s % r.length, k.out(s % r.length, side, off - 0.6))
                y = k.ground(x, z)
                if y > DOWN + 5 and b.free(x, z, 2):
                    b.put("wfall", K.waterfall, x, z, y + 0.1, yaw - 90 * side, 1.0, extra=lambda v: (-1.0, ((v.y * 0.05) % 1.0) * 0.9), r=3)
                break
    # ---- trees, flowers, crystals
    b.scatter(110, 2.0, lambda x, z, y, d: b.put("blos%d" % rnd.randrange(4), lambda v=rnd.choices(range(4), (4, 3, 1, 2))[0]: K.blossom(v, 5.4 + v * 0.7, v + 1), x, z, y - 0.3, 90 * rnd.randrange(4), rnd.choice((0.9, 1.1, 1.3)), extra=around_wind(0.03)), 1.8, 60, DOWN + 5, 60, tries=90)
    b.scatter(90, 0.8, lambda x, z, y, d: b.put("flow%d" % rnd.randrange(3), lambda v=rnd.randrange(3): K.flowers(v), x, z, y - 0.05, rnd.uniform(0, 360), rnd.uniform(1.0, 1.7), extra=around_wind(0.2)), 0.7, 40, DOWN + 5, 60, tries=60)
    b.scatter(44, 1.0, lambda x, z, y, d: b.put("cryst%d" % rnd.randrange(3), lambda v=rnd.randrange(3): K.crystal(v, 3.0 + v), x, z, y - 0.3, rnd.uniform(0, 360), rnd.uniform(0.7, 1.3), extra=pulse(0.1)), 0.9, 40, DOWN + 5, 60, tries=60)
    b.scatter(26, 0.9, lambda x, z, y, d: b.put("fan%d" % rnd.randrange(8), lambda v=rnd.randrange(8): K.puff(v), x, z, y, rnd.uniform(0, 360), rnd.uniform(1.1, 1.7), extra=lambda v: (0.0, 1.0)), 0.9, 8, DOWN + 5, 60)
    b.scatter(34, 1.2, lambda x, z, y, d: b.put("rock%d" % rnd.randrange(3), lambda v=rnd.randrange(3): PR.rock(1.0, v + 1, (K.ROCK[1], K.ROCK[2])), x, z, y - 0.3, rnd.uniform(0, 360), rnd.uniform(0.8, 2.0)), 1.6, 40, DOWN + 5, 60)
    # ---- along the road
    k.barrier(4.0, "rail", lambda s: K.rail(4.0))
    k.lamps(24.0, "spost", K.star_post, 1.5, color=(1.0, 0.92, 0.60), rad=5.0, first=60)
    k.chevrons([r.at(*q) for q in ((2, 24), (5, 0), (5, 24), (6, 10), (7, -6), (7, 14), (8, -6), (8, 12), (11, 30), (14, 12), (15, -4), (17, 10), (18, -4))], K.CORAL, K.WHITE[2])

    # ---- in the air: islands, clouds, ships
    P = np.stack([r.x, r.z], 1)
    for q in range(26):
        a = q * 2.399
        dist = (34 + 9.0 * q) * S
        x, z = math.sin(a) * dist, math.cos(a) * dist
        near = float(np.hypot(P[:, 0] - x, P[:, 1] - z).min())
        y = 26 + (q * 7) % 26
        if near < 24:
            y += 26
        v = q % 4
        b.put("isle%d" % v, lambda v=v: K.island(6.0 + v * 2.2, 9.0 + v * 3, v + 1, v != 1), x, z, y, q * 77, 1.0, far=near > 60)
        if q % 2 == 0:
            b.put("blos%d" % (q % 4), lambda v=q % 4: K.blossom(v, 5.4 + v * 0.7, v + 1), x + 1.5, z - 1.5, y + 0.8, 0, 0.9)
    for q in range(46):       # lumps on the sea of clouds
        a = q * 2.399 + 1.0
        dist = (16 + 5.4 * q) * S
        x, z = math.sin(a) * dist, math.cos(a) * dist
        v = q % 4
        if k.ground(x, z) < DOWN:
            b.put("cloud%d" % v, lambda v=v: K.cloud(11.0 + v * 3, v + 1), x, z, DOWN - 0.6, q * 90, 1.0, far=dist > 190)
    for q, (x, z, y) in enumerate(((0, 84, 44), (-60, -30, 52), (84, 60, 46), (60, -60, 60), (-150, 60, 44), (150, -120, 56))):
        b.put("ship%d" % (q % 3), lambda q=q: K.airship(q % 3), x, z, y, 40 + q * 67, 1.0)
    cols = ((K.PINK, PR.WHITE_, K.GOLD), (K.SKY, PR.WHITE_, K.LILAC), (K.MINT, K.GOLD, K.CORAL))
    for q, (x, z, y) in enumerate(((-20, 40, 48), (110, -30, 58), (-110, -90, 46), (40, 170, 50), (-150, 120, 60))):
        b.put("bal%d" % (q % 3), lambda q=q: PR.balloon(*cols[q % 3]), x, z, y, 0, 1.5, far=True)
    # ---- far away
    for q in range(11):
        t = q * 0.571 + 0.2
        dist = 335 + 60 * math.sin(q * 2.1)
        b.put("fisle%d" % (q % 4), lambda q=q: K.far_island(40 + 9 * (q % 4), q % 4), math.sin(t) * dist, math.cos(t) * dist, 20 + 24 * (q % 3), q * 40, far=True)
    for q in range(12):
        t = q * 0.524 + 0.1
        dist = 430 + 30 * math.sin(q * 1.7)
        b.put("fcloud%d" % (q % 3), lambda q=q: PR.massif(120, 60 + 22 * (q % 3), q % 3 + 7, K.CLOUD[1], K.CLOUD[2]), math.sin(t) * dist, math.cos(t) * dist, -4, 0, far=True)
    for t, dist in ((0.4, 330), (3.4, 360)):
        b.put("fbow", lambda: K.rainbow(130.0, 1.1, 6.0), math.sin(t) * dist, math.cos(t) * dist, 0, math.degrees(t), far=True)

    # ---- simulation
    for s, u in ((b.bows[0][0] + 6, 0.0), (r.at(6, 14), 2.5), (r.at(8, 14), -2.5), (g1 + 20, 0.0), (b.bows[1][0] + 6, 0.0), (r.at(17, 14), 3.0)):
        b.pad(s, u)
    b.box_row(r.at(2, -14))
    b.box_row(r.at(7, -10), (-4.5, -1.5, 1.5, 4.5))
    b.box_row(r.at(11, 24))
    b.box_row(r.at(15, 12), (-4.5, -1.5, 1.5, 4.5))
    b.coin_row(r.at(0, 28), -4, 5)
    b.coin_row(b.bows[0][0] + 16, 3, 8, 5.0, du=-0.8)
    b.coin_row(r.at(6, -6), -3, 6, du=0.9)
    b.coin_row(r.at(9, 4), 3, 5)
    b.coin_row(g0 + 6, 0, 7, 5.0)
    b.coin_row(b.bows[1][0] + 18, -3, 8, 5.0, du=0.8)
    b.coin_row(b.bows[2][0] + 6, 0, 6, 4.0)
    for s, u0, u1, period, phase in ((r.at(5, 10), -5.5, 0.5, 6.4, 0.0), (r.at(12, 6), 5.5, -0.5, 6.6, 0.2), (r.at(15, 26), 4.5, -4.5, 8.4, 0.7)):
        b.movers.append(dict(s=s, u0=u0, u1=u1, period=period, phase=phase, r=1.2, model="thundy", style="walk", hit="spin", size=1.0))
    b.movers.append(dict(s=r.at(6, 24), u0=-5.2, u1=-2.6, period=5.2, phase=0.0, r=1.65, model="skyball", style="roll", hit="flip", roll=40.0, size=1.0))
    b.movers.append(dict(s=r.at(8, 4), u0=5.2, u1=2.6, period=5.6, phase=0.45, r=1.65, model="skyball", style="roll", hit="flip", roll=40.0, size=1.0))
