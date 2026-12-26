"""Scenery of the night city by the sea: towers, neon signs (shapes only), holograms, the wheel of lights, ring arches."""
import math
import random

import numpy as np
from mathutils import Vector

import props as PR
import props_mine as M
from geo import *  # noqa: F403

MAGENTA, CYAN, YELLOW = rgb("ff2fa8"), rgb("1fe8ff"), rgb("ffd92e")
VIOLET, LIME, ORANGE = rgb("8a4bff"), rgb("7dff5a"), rgb("ff7a2a")
NEONS = (MAGENTA, CYAN, YELLOW, VIOLET)
STEEL, STEEL_D = rgb("6d73b8"), rgb("2d2f5e")


def quad(g, pts, color, code=GLOW):
    b = len(g.v)
    g.v += [Vector(p) for p in pts]
    g.f.append(((b, b + 1, b + 2, b + 3), color, code))


def box(c, size, color, code=MATTE):
    return rbox(c, size, 0.0, color, code)


def tower(w=12.0, h=34.0, d=12.0, lit=MAGENTA, seed=1, body=rgb("3a3478"), crown=CYAN, floor_h=3.4):
    """A block with rows of lit windows on all sides and a neon edge on the roof; reaches far below its foot."""
    rnd = random.Random(seed)
    g = box((0, (h - 16) / 2, 0), (w, h + 16, d), body)
    alt = [CYAN, YELLOW, MAGENTA][seed % 3]
    nf = int((h - 2) / floor_h)
    for side in range(4):
        wide, off = (w, d / 2) if side % 2 == 0 else (d, w / 2)
        f = Geo()
        cols = max(2, int(wide / 3.2))
        for j in range(nf):
            y = 1.6 + j * floor_h
            for i in range(cols):
                x = -wide / 2 + (i + 0.5) * wide / cols
                q = rnd.random()
                if q < 0.36:
                    continue
                c = lit if q < 0.82 else alt if q < 0.93 else rgb("fff2d8")
                hw, hh = wide / cols * 0.32, floor_h * 0.27
                quad(f, [(x - hw, y - hh, off + 0.06), (x + hw, y - hh, off + 0.06), (x + hw, y + hh, off + 0.06), (x - hw, y + hh, off + 0.06)], c)
        g += f.rot(ry=90 * side)
    for x in (-1, 1):
        g += box((x * w / 2, h + 0.15, 0), (0.45, 0.45, d + 0.45), crown, GLOW)
        g += box((0, h + 0.15, x * d / 2), (w + 0.45, 0.45, 0.45), crown, GLOW)
        g += box((x * w / 2, h / 2, d / 2), (0.3, h, 0.3), crown if seed % 2 else lit, GLOW)
    top = seed % 3
    if top == 0:
        g += box((0, h + 2.0, 0), (w * 0.55, 3.8, d * 0.55), body)
        g += box((0, h + 4.0, 0), (w * 0.6, 0.35, d * 0.6), lit, GLOW)
        g += tube([(0, h + 4, 0), (0, h + 10, 0)], 0.18, 4, STEEL)
        g += ellipsoid((0, h + 10.2, 0), (0.55, 0.55, 0.55), 6, 4, rgb("ff5a4a"), GLOW)
    elif top == 1:
        g += lathe([(w * 0.36, h), (w * 0.3, h + 1.6), (w * 0.14, h + 3.0), (0.05, h + 3.5)], 8, rgb("6a5ad8"))
        g += torus((0, h + 1.7, 0), w * 0.31, 0.2, 12, 4, alt, GLOW)
    else:
        for x, z in ((-w * 0.22, -d * 0.2), (w * 0.24, d * 0.15)):
            g += lathe([(1.4, h + 0.2), (1.4, h + 2.4), (0.1, h + 3.2)], 8, STEEL_D).move(x, 0, z)
            g += torus((x, h + 2.4, z), 1.4, 0.16, 10, 4, crown, GLOW)
    return g


def far_tower(w=20.0, h=60.0, seed=1):
    """A cheap tower for the skyline: bands of light instead of windows."""
    rnd = random.Random(seed)
    body = (rgb("2b2566"), rgb("352a72"), rgb("24265c"))[seed % 3]
    g = box((0, h / 2 - 8, 0), (w, h + 16, w * 0.8), body)
    col = NEONS[seed % 4]
    y = 6.0
    while y < h - 3:
        if rnd.random() < 0.75:
            for side in range(4):
                wide, off = (w, w * 0.4) if side % 2 == 0 else (w * 0.8, w / 2)
                a = rnd.uniform(-0.45, -0.1) * wide
                b = rnd.uniform(0.1, 0.45) * wide
                f = Geo()
                quad(f, [(a, y, off + 0.2), (b, y, off + 0.2), (b, y + 1.3, off + 0.2), (a, y + 1.3, off + 0.2)], col if rnd.random() < 0.8 else rgb("ffeec0"))
                g += f.rot(ry=90 * side)
        y += 5.5
    g += box((0, h + 0.4, 0), (w * 1.04, 0.9, w * 0.84), NEONS[(seed + 1) % 4], GLOW)
    if seed % 2:
        g += box((0, h + 8, 0), (0.9, 16, 0.9), STEEL_D)
        g += ellipsoid((0, h + 16.5, 0), (1.1, 1.1, 1.1), 6, 4, rgb("ff5a4a"), GLOW)
    return g


# ------------------------------------------------------------------ neon signs: shapes, no letters
def _line(pts, color, r=0.22, closed=False, z=0.3):
    p = [(x, y, z) for x, y in pts]
    if closed:
        p.append(p[0])
    return tube(p, r, 6, color, GLOW, caps=not closed)


def shape(kind):
    """A figure about 6 x 6 around the origin, in the XY plane, facing +Z."""
    g = Geo()
    if kind == "star":
        pts = [((3.1 if i % 2 == 0 else 1.35) * math.sin(i * math.pi / 5), (3.1 if i % 2 == 0 else 1.35) * math.cos(i * math.pi / 5)) for i in range(10)]
        g += _line(pts, YELLOW, 0.26, True)
        g += _line([(x * 0.52, y * 0.52) for x, y in pts], ORANGE, 0.16, True)
    elif kind == "heart":
        pts = []
        for i in range(20):
            a = 2 * math.pi * i / 20
            pts.append((0.19 * 16 * math.sin(a) ** 3, 0.19 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) + 0.4))
        g += _line(pts, MAGENTA, 0.27, True)
        g += _line([(x * 0.6, y * 0.6 + 0.1) for x, y in pts], rgb("ff8ad0"), 0.16, True)
    elif kind == "palm":
        g += _line([(-0.5, -3.0), (-0.1, -1.4), (0.1, 0.2), (0.0, 1.4)], ORANGE, 0.3)
        for ex, ey, mx, my in ((-2.9, 0.6, -1.7, 2.6), (2.9, 0.5, 1.7, 2.5), (-2.2, 2.7, -0.9, 3.0), (2.3, 2.6, 1.0, 3.1), (0.1, 3.4, -0.4, 2.6)):
            g += _line([(0, 1.4), (mx, my), (ex, ey)], LIME, 0.22)
        g += _line([(-2.4, -3.0), (2.0, -3.0)], CYAN, 0.2)
    elif kind == "banana":
        out = [(-2.9, 1.6), (-2.3, -0.4), (-0.9, -1.8), (1.0, -2.2), (2.9, -1.2)]
        inn = [(2.7, -0.4), (1.2, -0.7), (-0.2, -0.3), (-1.4, 0.7), (-2.2, 2.0)]
        g += _line(out + inn, YELLOW, 0.27, True)
        g += _line([(-2.9, 1.6), (-3.2, 2.6), (-2.6, 2.8), (-2.2, 2.0)], LIME, 0.22)
        g += _line([(-2.2, 0.3), (-0.6, -1.0), (1.3, -1.45), (2.6, -0.9)], ORANGE, 0.12)
    elif kind == "bolt":
        g += _line([(0.6, 3.2), (-1.9, -0.3), (-0.1, -0.3), (-0.9, -3.2), (2.0, 0.6), (0.2, 0.6), (1.7, 3.2)], CYAN, 0.28, True)
        g += _line([(0.7, 2.3), (-0.8, 0.2), (0.6, 0.2), (0.1, -1.4)], YELLOW, 0.16)
    elif kind == "paw":
        g += _line([(1.7 * math.sin(a), -1.0 + 1.3 * math.cos(a) - 0.35 * max(0, math.cos(a)) * abs(math.sin(a))) for a in [2 * math.pi * i / 14 for i in range(14)]], MAGENTA, 0.26, True)
        for x, y in ((-2.3, 0.7), (-0.85, 2.1), (0.85, 2.1), (2.3, 0.7)):
            g += _line([(x + 0.66 * math.sin(2 * math.pi * i / 9), y + 0.82 * math.cos(2 * math.pi * i / 9)) for i in range(9)], CYAN, 0.2, True)
    return g


KINDS = ("star", "heart", "palm", "banana", "bolt", "paw")


def sign(kind, frame=CYAN, leg=9.0):
    """A board with a neon figure on two legs, facing +Z; the middle of the figure is at y = leg."""
    g = box((0, leg, 0), (7.8, 7.8, 0.35), rgb("1d1a48"))
    for x in (-1, 1):
        g += box((x * 3.9, leg, 0.1), (0.28, 8.0, 0.3), frame, GLOW)
        g += box((0, leg + x * 3.9, 0.1), (8.0, 0.28, 0.3), frame, GLOW)
        g += tube([(x * 2.6, -14.0, -0.2), (x * 2.6, leg - 3.8, -0.2)], 0.3, 5, STEEL_D)
    g += shape(kind).move(0, leg, 0.2)
    return g


def hologram(kind, s=1.6):
    """A projector with a floating figure above it."""
    g = lathe([(2.4, -6), (2.3, 0.6), (1.4, 1.2), (1.2, 1.5)], 12, STEEL_D, cap1=True)
    g += torus((0, 0.7, 0), 2.35, 0.16, 14, 4, CYAN, GLOW)
    for i in range(3):
        g += torus((0, 2.4 + i * 1.1, 0), 1.1 + i * 0.5, 0.06, 14, 3, CYAN, GLOW)
    f = shape(kind).scale(s).move(0, 6.8 + 3.0 * s, -0.3 * s)
    g += f
    return g


def wheel(R=26.0, n=16):
    """The giant wheel of lights standing in the XY plane, the axle at y = 0."""
    g = Geo()
    for z in (-1.4, 1.4):
        for k, (rr, col) in enumerate(((R, MAGENTA), (R * 0.86, CYAN), (R * 0.28, YELLOW))):
            pts = [(rr * math.sin(2 * math.pi * i / 40), rr * math.cos(2 * math.pi * i / 40), z) for i in range(41)]
            g += tube(pts, 0.42 if k < 2 else 0.3, 4, col, GLOW, caps=False)
        for i in range(n):
            a = 2 * math.pi * i / n
            g += tube([(0, 0, z), (R * math.sin(a), R * math.cos(a), z)], 0.2, 3, (YELLOW, CYAN, MAGENTA, VIOLET)[i % 4], GLOW, caps=False)
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        x, y = R * math.sin(a), R * math.cos(a)
        g += rbox((x, y - 2.0, 0), (3.0, 2.4, 2.4), 0.6, PR.GAY[i % 8], GLOW)
        g += box((x, y - 1.6, 0), (3.1, 0.8, 2.5), rgb("fff2d8"), GLOW)
        g += tube([(x, y, 0), (x, y - 0.9, 0)], 0.14, 3, STEEL)
    g += ellipsoid((0, 0, 0), (2.6, 2.6, 2.4), 12, 8, YELLOW, GLOW)
    for x in (-1, 1):
        for z in (-2.6, 2.6):
            g += tube([(x * R * 0.55, -R - 10, z * 1.8), (0, 0, z)], 0.7, 6, STEEL)
    return g


def around(c=(0.0, 0.0)):
    """extra= of put: the light runs around the middle (wheels and rings in the XY plane)."""
    return lambda v: (-1.0, ((math.atan2(v.x - c[0], v.y - c[1]) / (2 * math.pi) * 3) % 1.0) * 0.9)


def ring_arch(half=11.0, color=MAGENTA, inner=CYAN, cy=3.0, R=None):
    """A glowing loop around the road (the road runs along Z), open below the ground."""
    R = R or math.hypot(half, cy) + 0.6
    g = Geo()
    a0 = math.acos(max(-1.0, min(1.0, -cy / R))) + 0.12
    for rr, col, r, z in ((R, color, 0.5, 0.0), (R + 1.1, inner, 0.24, -0.5)):
        pts = [(rr * math.sin(-a0 + 2 * a0 * i / 30), cy + rr * math.cos(-a0 + 2 * a0 * i / 30), z) for i in range(31)]
        g += tube(pts, r, 6, col, GLOW)
    for i in range(7):
        a = -a0 * 0.85 + 1.7 * a0 * i / 6
        g += ellipsoid(((R + 0.55) * math.sin(a), cy + (R + 0.55) * math.cos(a), -0.25), (0.7, 0.7, 0.55), 6, 4, STEEL_D)
    for x in (-1, 1):
        g += box((x * R * math.sin(a0), -2.0, -0.2), (1.8, 6.0, 1.8), STEEL_D)
    return g


def rail(L=6.0, color=CYAN):
    """Guard rail along Z: a dark panel with two glowing bars."""
    g = box((0, 0.1, 0), (0.3, 1.2, L), STEEL_D)
    g += box((0, 1.02, 0), (0.42, 0.26, L), color, GLOW)
    g += box((0, 0.5, -L / 2), (0.55, 1.6, 0.4), STEEL)
    return g


def lamp_post(color=CYAN, h=7.6):
    """Street lamp, the arm points to -X."""
    g = tube([(0, -1, 0), (0, h - 1, 0), (-0.5, h, 0), (-2.0, h + 0.1, 0)], 0.17, 5, STEEL)
    g += box((-2.4, h, 0), (1.6, 0.3, 0.6), STEEL_D)
    g += box((-2.4, h - 0.2, 0), (1.3, 0.14, 0.45), color, GLOW)
    g += box((0, 2.2, 0), (0.42, 2.6, 0.42), color, GLOW)
    return g


def neon_palm(h=7.0, leaf=LIME, trunk=VIOLET, seed=1):
    g = tube([(0, -1, 0), (0.3, h * 0.5, 0), (0.9, h, 0)], [0.34, 0.26, 0.2], 6, trunk, GLOW)
    for k in range(1, 7):
        t = k / 7
        g += torus((0.9 * t * t, h * t, 0), 0.34 - 0.12 * t, 0.07, 8, 3, YELLOW, GLOW)
    rnd = random.Random(seed)
    for j in range(7):
        a = j * 2 * math.pi / 7 + rnd.random() * 0.3
        dx, dz = math.sin(a), math.cos(a)
        g += tube([(0.9, h, 0), (0.9 + dx * 1.6, h + 0.9, dz * 1.6), (0.9 + dx * 3.2, h - 0.4, dz * 3.2)], [0.2, 0.17, 0.03], 4, leaf if j % 2 else CYAN, GLOW)
    return g


def moon_stars():
    return Geo()


def searchlight():
    g = lathe([(1.0, -0.5), (0.9, 0.6), (0.5, 0.9)], 8, STEEL_D, cap1=True)
    g += tube([(0, 0.9, 0), (0.5, 2.3, 0)], [0.55, 0.9], 8, STEEL)
    g += ellipsoid((0.55, 2.45, 0), (0.75, 0.3, 0.75), 8, 4, rgb("eafcff"), GLOW)
    return g


def ship(c=rgb("e8f0ff")):
    """A party ship of the harbour, along Z."""
    rings = []
    for y, k in ((-0.6, 0.6), (1.6, 1.0), (2.2, 1.05)):
        rings.append([V(math.sin(a) * 3.6 * k * (1 - 0.4 * max(math.cos(a), 0) ** 2), y, math.cos(a) * 12 * k) for a in [2 * math.pi * i / 14 for i in range(14)]])
    g = loft(rings, rgb("3a3c80"), cap1=True)
    g += rbox((0, 3.4, -1), (5.0, 2.4, 12), 0.6, c)
    g += rbox((0, 5.4, -2), (3.8, 1.8, 7), 0.5, c)
    for y, w, L, z, col in ((3.5, 5.15, 11, -1, YELLOW), (5.5, 3.95, 6, -2, CYAN), (1.7, 7.3, 14, 0, MAGENTA)):
        g += box((0, y, z), (w, 0.35, L), col, GLOW)
    g += tube([(0, 6, -2), (0, 11, -2)], 0.15, 4, STEEL)
    for z in (-11.0, 9.0):
        g += tube([(0, 11, -2), (0, 2.3, z)], 0.06, 3, YELLOW, GLOW)
    return g


def crane():
    """A harbour crane with lamps."""
    g = Geo()
    for x in (-4, 4):
        g += tube([(x, -6, 0), (x * 0.45, 20, 0)], 0.6, 4, rgb("ff7a3a"))
    g += box((0, 20.5, 0), (6, 2.2, 4), rgb("ffb02e"))
    g += tube([(0, 21, 0), (0, 29, 0), (19, 24, 0)], 0.35, 4, rgb("ff7a3a"))
    g += tube([(0, 29, 0), (-8, 22, 0)], 0.3, 4, rgb("ff7a3a"))
    g += tube([(18.4, 24, 0), (18.4, 12, 0)], 0.08, 3, STEEL)
    g += box((18.4, 10.8, 0), (4.0, 2.4, 2.4), CYAN, GLOW)
    for p in ((0, 29.4, 0), (19, 24.4, 0), (-8, 22.4, 0)):
        g += ellipsoid(p, (0.7, 0.7, 0.7), 6, 4, rgb("ff5a4a"), GLOW)
    return g


def stand_block(c=VIOLET, w=14.0):
    """A roof terrace with a row of lights for the spectators."""
    g = box((0, -5.2, 0), (6.4, 10.0, w), rgb("332e6e"))
    g += box((-3.2, -0.3, 0), (0.25, 0.4, w), c, GLOW)
    g += box((1.0, 0.4, 0), (2.6, 1.2, w), rgb("453f88"))
    g += box((-0.3, 0.95, 0), (0.12, 0.14, w), CYAN, GLOW)
    return g
