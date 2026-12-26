"""Scenery: every function returns a Geo in metres, standing on y = 0. Colours are sRGB, the light is baked later."""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector, noise as mnoise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import *  # noqa: E402,F403
import geo as _geo  # noqa: E402

_geo.SIMPLE = True

RED, BLUE, YEL, GREEN = rgb("ff3b45"), rgb("1f9bff"), rgb("ffc91f"), rgb("43c443")
PINK, TEAL, ORANGE, VIOLET, WHITE_ = rgb("ff6fae"), rgb("19cfc0"), rgb("ff8a1f"), rgb("9a5cf0"), rgb("fffaf0")
GAY = [RED, BLUE, YEL, GREEN, PINK, TEAL, ORANGE, VIOLET]
WOODC, WOODD = rgb("d08a4a"), rgb("9a5c2c")
RUBBER = rgb("33363f")


def grad(g, y0, c0, y1, c1, code=None):
    """Vertical gradient."""
    out = []
    for idx, c, k in g.f:
        cs = []
        for i in idx:
            t = clamp((g.v[i].y - y0) / (y1 - y0))
            t = t * t * (3 - 2 * t)
            cs.append(tuple(lerp(a, b, t) for a, b in zip(c0, c1)))
        out.append((idx, cs, k if code is None else code))
    g.f = out
    return g


def stripes(g, fn, cols):
    g.f = [(idx, cols[int(fn(g.fc(idx))) % len(cols)], k) for idx, _, k in g.f]
    return g


def blob(balls, res=0.35, color=WHITE_, thr=0.35):
    """Smooth union of balls (x, y, z, r)."""
    mb = bpy.data.metaballs.new("mb")
    mb.resolution = mb.render_resolution = res
    mb.threshold = thr
    for x, y, z, r in balls:
        e = mb.elements.new()
        e.co, e.radius = g2b((x, y, z)), r * 1.45
    ob = bpy.data.objects.new("mb", mb)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = ob.evaluated_get(dg).to_mesh()
    g = Geo()
    g.v = [V(v.co.x, v.co.z, -v.co.y) for v in me.vertices]
    g.f = [(tuple(p.vertices), color, MATTE) for p in me.polygons]
    ob.evaluated_get(dg).to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.metaballs.remove(mb)
    return g


def lumpy(g, amount, scale, seed=0):
    o = Vector((seed * 7.3, seed * 1.7, seed * 3.1))
    g.v = [v * (1 + amount * mnoise.noise(v * scale + o)) for v in g.v]
    return g


# ------------------------------------------------------------------ plants
def palm(h=7.5, lean=1.6, seed=1, leaf=(rgb("2f9e3c"), rgb("9be04a")), trunk=(rgb("8d5a30"), rgb("d6a468")), n=9, size=3.6):
    rnd = random.Random(seed)
    g = Geo()
    k = 9
    pts = [V(lean * (i / k) ** 1.7, h * i / k, 0) for i in range(k + 1)]
    rad = [0.36 - 0.17 * (i / k) + (0.12 if i == 0 else 0) for i in range(k + 1)]
    rings = []
    for i in range(k + 1):
        r = rad[i] * (1.12 if i % 2 else 0.92)
        rings.append(ring(pts[i].x, pts[i].y, pts[i].z, r, r, 6))
    g += grad(loft(rings, trunk[0]), 0, trunk[0], h, trunk[1])
    top = pts[-1]
    for j in range(n):
        a = 2 * math.pi * j / n + rnd.uniform(-0.2, 0.2)
        L = size * rnd.uniform(0.85, 1.12)
        up = rnd.uniform(0.25, 0.75)
        f = Geo()
        m = 6
        dx, dz = math.sin(a), math.cos(a)
        for i in range(m + 1):
            t = i / m
            r = L * (t * 0.98)
            y = up * L * (t - 1.55 * t * t) * 1.05
            w = 0.62 * math.sin(math.pi * min(1, (t * 0.86 + 0.13))) ** 0.75 * (1.0 if i % 2 else 0.86)
            c = top + V(dx * r, y + 0.1, dz * r)
            side = V(dz, 0, -dx)
            f.v += [c - side * w + V(0, -0.28 * w, 0), c + V(0, 0.06, 0), c + side * w + V(0, -0.28 * w, 0)]
            if i:
                b = (i - 1) * 3
                t0 = [tuple(lerp(x, y_, q) for x, y_ in zip(*leaf)) for q in ((i - 1) / m, i / m)]
                dark = [tuple(x * 0.82 for x in q) for q in t0]
                f.f.append(((b, b + 1, b + 4, b + 3), [dark[0], t0[0], t0[1], dark[1]], MATTE))
                f.f.append(((b + 1, b + 2, b + 5, b + 4), [t0[0], dark[0], dark[1], t0[1]], MATTE))
        g += f
    for j in range(3):
        a = j * 2.1 + seed
        g += ellipsoid((top.x + 0.26 * math.sin(a), top.y - 0.14, 0.26 * math.cos(a)), (0.2, 0.22, 0.2), 6, 4, rgb("7a4a26"))
    return g


def palm_sway(h):
    """Bend weight and phase of a palm vertex."""
    return lambda v: (clamp((v.y - h * 0.35) / h) ** 1.5 * 1.0 + clamp((Vector((v.x, v.z)).length - 1.5) / 3) * 0.55, 0.0)


def bush(r=1.0, seed=1, c=(rgb("2c8f38"), rgb("8fdc4b")), res=0.62, flowers=None):
    rnd = random.Random(seed)
    b = [(0, r * 0.45, 0, r * 0.72)]
    for i in range(5):
        a = i * 1.256 + rnd.random()
        b.append((math.sin(a) * r * 0.62, r * rnd.uniform(0.25, 0.5), math.cos(a) * r * 0.62, r * rnd.uniform(0.4, 0.6)))
    g = lumpy(blob(b, res * r), 0.12, 2.2 / r, seed)
    grad(g, 0, c[0], r * 1.1, c[1])
    if flowers:
        for i in range(7):
            a = rnd.random() * 6.28
            e = rnd.uniform(0.35, 1.2)
            p = V(math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)) * r * 1.02 + V(0, r * 0.12, 0)
            g += flower_head(p, 0.17 * r + 0.05, flowers[i % len(flowers)])
    return g


def flower_head(p, r, c):
    g = Geo()
    d = V(p.x, p.y * 0.6 + 0.4, p.z).normalized()
    q = V(0, 1, 0).rotation_difference(d)
    f = Geo()
    n = 5
    for i in range(n):
        a = 2 * math.pi * i / n
        x, z = math.sin(a), math.cos(a)
        b = len(f.v)
        f.v += [V(0, 0, 0), V(x * r - z * r * 0.45, r * 0.25, z * r + x * r * 0.45), V(x * r * 1.35, r * 0.2, z * r * 1.35), V(x * r + z * r * 0.45, r * 0.25, z * r - x * r * 0.45)]
        f.f.append(((b, b + 1, b + 2, b + 3), c, MATTE))
    f.v = [q @ v + p for v in f.v]
    g += f
    g += ellipsoid(tuple(p + d * r * 0.18), (r * 0.36,) * 3, 6, 3, YEL)
    return g


def tuft(h=0.9, seed=1, c=(rgb("3f9e33"), rgb("b6ea5a")), n=8):
    rnd = random.Random(seed)
    g = Geo()
    for i in range(n):
        a = rnd.random() * 6.28
        L = h * rnd.uniform(0.6, 1.1)
        dx, dz = math.sin(a), math.cos(a)
        w = 0.075 * h + 0.02
        o = V(dx * 0.12 * h, 0, dz * 0.12 * h)
        mid = o + V(dx * L * 0.22, L * 0.62, dz * L * 0.22)
        tip = o + V(dx * L * 0.62, L * 0.95, dz * L * 0.62)
        s = V(dz * w, 0, -dx * w)
        b = len(g.v)
        g.v += [o - s, o + s, mid + s * 0.8, mid - s * 0.8, tip]
        m = tuple((x + y) / 2 for x, y in zip(*c))
        g.f.append(((b, b + 1, b + 2, b + 3), [c[0], c[0], m, m], MATTE))
        g.f.append(((b + 3, b + 2, b + 4), [m, m, c[1]], MATTE))
    return g


def rock(r=1.0, seed=1, c=(rgb("8d7a68"), rgb("d8c3a2")), flat=0.75, sub=2, amount=0.34):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    g = Geo()
    o = Vector((seed * 3.3, seed * 9.1, seed * 5.7))
    for v in bm.verts:
        p = v.co.copy()
        k = 1 + amount * mnoise.noise(p * 1.1 + o) + amount * 0.5 * mnoise.noise(p * 2.7 + o)
        # planes: a few cuts make it look hewn
        p = p * k
        for i in range(5):
            d = Vector((math.sin(seed + i * 2.4), 0.3 + 0.5 * math.sin(i + seed), math.cos(seed * 1.3 + i * 2.4))).normalized()
            t = p.dot(d)
            if t > 0.80:
                p -= d * (t - 0.80)
        g.v.append(V(p.x * r, max(p.y * r * flat + r * flat * 0.45, -0.3), p.z * r))
    bm.faces.ensure_lookup_table()
    g.f = [(tuple(v.index for v in f.verts), c[0], MATTE) for f in bm.faces]
    bm.free()
    return grad(g, -0.1 * r, c[0], r * flat * 1.4, c[1])


def cliff(w=10, h=8, seed=1, c=(rgb("a5835c"), rgb("e8cb95")), d=5):
    """Wide stacked rock."""
    g = Geo()
    rnd = random.Random(seed)
    for i in range(4):
        r = w * (0.34 - i * 0.045)
        g += rock(r, seed * 5 + i, c, 0.9, 2, 0.3).move(rnd.uniform(-w * 0.2, w * 0.2), i * h * 0.20 - 0.6, rnd.uniform(-d * 0.2, d * 0.2))
    return grad(g, 0, c[0], h, c[1])


# ------------------------------------------------------------------ beach
def umbrella(c1=RED, c2=WHITE_, r=1.7, h=2.6, tilt=10):
    n = 16
    rings = [ring(0, h, 0, 0.03, 0.03, n), ring(0, h - 0.10, 0, r * 0.42, r * 0.42, n), ring(0, h - 0.34, 0, r * 0.8, r * 0.8, n)]
    e = []
    for i, p in enumerate(ring(0, h - 0.62, 0, r, r, n)):
        e.append(p + V(0, 0.07 if i % 2 else 0, 0))
    rings.append(e)
    g = loft(list(reversed(rings)), c1)
    g.f = [(idx, c1 if int((math.atan2(g.fc(idx).x, g.fc(idx).z) / (2 * math.pi) * 8) % 8) % 2 else c2, k) for idx, _, k in g.f]
    g += tube([(0, 0, 0), (0, h + 0.12, 0)], 0.05, 6, WHITE_)
    g += ellipsoid((0, h + 0.14, 0), (0.09, 0.09, 0.09), 6, 4, c1)
    return g.rot(rz=tilt)


def lounger(c=BLUE):
    g = rbox((0, 0.34, 0.25), (0.75, 0.1, 1.2), 0.04, c)
    g += rbox((0, 0.62, -0.62), (0.75, 0.1, 0.85), 0.04, c).rot(rx=38, pivot=(0, 0.4, -0.3))
    g += rbox((0, 0.42, 0.25), (0.22, 0.03, 1.15), 0.01, WHITE_)
    for x in (-0.32, 0.32):
        for z in (-0.3, 0.75):
            g += rbox((x, 0.15, z), (0.07, 0.32, 0.07), 0.02, WHITE_)
    return g


def ball(r=0.45):
    g = ellipsoid((0, r, 0), (r, r, r), 12, 8, WHITE_)
    cols = [RED, WHITE_, BLUE, WHITE_, YEL, WHITE_]
    return stripes(g, lambda c: (math.atan2(c.x, c.z) / (2 * math.pi) % 1) * 6, cols)


def surfboard(c=TEAL, c2=YEL, h=2.6):
    prof = [(0.05, 0.0), (0.26, 0.25), (0.34, 0.9), (0.33, 1.6), (0.22, 2.3), (0.03, 2.6)]
    g = lathe([(r, y * h / 2.6) for r, y in prof], 10, c, sz=0.16)
    g.f = [(idx, c2 if abs(g.fc(idx).x) < 0.09 or 0.42 < g.fc(idx).y / h < 0.55 else col, k) for idx, col, k in g.f]
    return g.rot(rx=-12)


def hut(c=rgb("ff7b54"), roof=(rgb("b9803a"), rgb("ffd98a")), w=4.2, d=3.6, seed=1):
    g = Geo()
    for x in (-w / 2 + 0.3, w / 2 - 0.3):
        for z in (-d / 2 + 0.3, d / 2 - 0.3):
            g += tube([(x, -1.2, z), (x, 0.9, z)], 0.13, 6, WOODD)
    g += rbox((0, 0.85, 0.2), (w + 0.5, 0.18, d + 1.3), 0.05, WOODC)
    n = 5
    for side in range(4):
        L = w if side % 2 == 0 else d
        for i in range(n):
            t = (i + 0.5) / n
            sh = 1.0 - 0.07 * (i % 2)
            col = tuple(x * sh for x in c)
            b = rbox(((t - 0.5) * L, 2.05, (d if side % 2 == 0 else w) / 2 - 0.1), (L / n - 0.02, 2.3, 0.14), 0.03, col)
            g += b.rot(ry=90 * side)
    g += rbox((0.7, 1.85, d / 2 + 0.02), (0.95, 1.8, 0.12), 0.03, WHITE_)
    g += rbox((0.7, 1.80, d / 2 + 0.07), (0.75, 1.62, 0.08), 0.02, TEAL)
    g += rbox((-0.95, 2.2, d / 2 + 0.02), (1.15, 0.95, 0.12), 0.03, WHITE_)
    g += rbox((-0.95, 2.2, d / 2 + 0.07), (0.93, 0.74, 0.08), 0.02, rgb("8fe3ff"))
    # straw roof in three layers
    for k in range(3):
        y = 3.05 + k * 0.62
        hw, hd = (w / 2 + 0.85) * (1 - k * 0.27), (d / 2 + 0.85) * (1 - k * 0.27)
        nw = 20
        lo = ring(0, y, 0, hw, hd, nw, power=5)
        lo = [p + V(0, (-0.14 if i % 2 else 0.05), 0) for i, p in enumerate(lo)]
        hi = ring(0, y + 0.85, 0, hw * 0.55, hd * 0.55, nw, power=4)
        g += grad(loft([lo, hi], roof[0], cap1=True), y - 0.15, roof[0], y + 0.8, roof[1])
    return g


def kiosk(c=PINK, c2=WHITE_):
    """Ice-cream stand with a giant cone."""
    g = lathe([(1.55, 0), (1.6, 0.1), (1.6, 1.15), (1.72, 1.2), (1.72, 1.32)], 16, c)
    stripes(g, lambda p: (math.atan2(p.x, p.z) / (2 * math.pi) % 1) * 16, [c, c2])
    g += lathe([(1.75, 1.30), (1.75, 1.42)], 16, WOODC, cap1=True, cap0=True)
    for i in range(6):
        a = i * math.pi / 3 + 0.2
        g += tube([(1.45 * math.sin(a), 1.4, 1.45 * math.cos(a)), (1.45 * math.sin(a), 2.7, 1.45 * math.cos(a))], 0.07, 6, c2)
    n = 16
    lo = [p + V(0, -0.16 if i % 2 else 0, 0) for i, p in enumerate(ring(0, 2.62, 0, 2.15, 2.15, n))]
    r = loft([lo, ring(0, 2.8, 0, 2.05, 2.05, n), ring(0, 3.3, 0, 0.9, 0.9, n)], c, cap1=True)
    g += stripes(r, lambda p: (math.atan2(p.x, p.z) / (2 * math.pi) % 1) * 8, [c, c2])
    g += grad(lathe([(0.12, 3.2), (0.72, 4.6), (0.78, 4.72)], 12, rgb("e2a04c")), 3.2, rgb("c9812e"), 4.7, rgb("ffcf80"))
    g += blob([(0, 5.05, 0, 0.78), (0, 5.75, 0, 0.58), (0, 6.25, 0, 0.35), (0.5, 4.8, 0.2, 0.3), (-0.4, 4.75, 0.35, 0.3)], 0.3, rgb("ffb3d4"))
    g += ellipsoid((0.05, 6.62, 0), (0.2, 0.2, 0.2), 8, 6, RED)
    return g


def lighthouse(h=17):
    g = lathe([(3.4, -1.5), (3.2, 0.2), (2.7, 0.4), (2.6, 1.0)], 16, rgb("bca68c"))
    prof = [(2.4 - 1.1 * i / 10, 1.0 + (h - 1) * i / 10) for i in range(11)]
    t = lathe(prof, 16, WHITE_)
    t = stripes(t, lambda c: (c.y - 1) / ((h - 1) / 5), [RED, WHITE_])
    g += t
    g += lathe([(1.35, h), (2.0, h + 0.15), (2.0, h + 0.4), (1.3, h + 0.45)], 16, WHITE_)
    for i in range(12):
        a = i * math.pi / 6
        g += tube([(1.9 * math.sin(a), h + 0.4, 1.9 * math.cos(a)), (1.9 * math.sin(a), h + 1.2, 1.9 * math.cos(a))], 0.05, 4, WHITE_)
    g += torus((0, h + 1.2, 0), 1.9, 0.06, 16, 4, WHITE_)
    g += lathe([(1.05, h + 0.45), (1.05, h + 2.1)], 12, rgb("ffe98a"), GLOW)
    g += lathe([(1.45, h + 2.1), (1.3, h + 2.3), (0.5, h + 3.2), (0.08, h + 3.5)], 14, RED, cap0=True)
    g += ellipsoid((0, h + 3.65, 0), (0.22, 0.22, 0.22), 7, 5, YEL)
    g += rbox((0, 1.9, 2.25), (1.1, 1.9, 0.3), 0.08, WOODD)
    for y in (6, 10, 13.5):
        g += rbox((0, y, 2.45 - y * 0.068), (0.6, 0.8, 0.25), 0.08, rgb("5bb8e8"))
    return g


def sailboat(c=RED, sail=(WHITE_, YEL)):
    L = 3.2
    rings = []
    for y, k, zz in ((-0.5, 0.35, 0.8), (0.0, 0.8, 0.95), (0.55, 1.0, 1.05)):
        rg = []
        for i in range(12):
            a = 2 * math.pi * i / 12
            z = math.cos(a)
            rg.append(V(math.sin(a) * 1.05 * k * (1 - 0.35 * max(z, 0) ** 2), y + 0.18 * z * z, z * L * zz))
        rings.append(rg)
    g = loft(rings, c, cap0=True)
    g.f = [(idx, WHITE_ if g.fc(idx).y > 0.32 else col, k) for idx, col, k in g.f]
    g += lathe([(0.98, 0.5), (0.95, 0.52)], 12, WOODC, sz=3.1, cap1=True)
    g += tube([(0, 0.4, 0.3), (0, 7.0, 0.3)], 0.09, 6, WHITE_)
    for sgn, col, z1, h in ((-1, sail[0], -2.9, 6.6), (1, sail[1], 2.5, 5.6)):
        f = Geo()
        m = 5
        for i in range(m + 1):
            t = i / m
            y = lerp(1.0, h, t)
            for j in range(4):
                q = j / 3
                z = 0.3 + (z1 - 0.3) * (1 - t) * q
                f.v.append(V(math.sin(q * math.pi) * 0.55 * (1 - t), y, z))
        for i in range(m):
            for j in range(3):
                b = i * 4 + j
                f.f.append(((b, b + 1, b + 5, b + 4), col if i % 2 or sgn > 0 else tuple(x * 0.94 for x in col), MATTE))
        g += f
    return g


def shark_arch(w=11.0, h=8.2):
    """The road goes through open shark jaws: upper head, teeth, fins. The road runs along Z."""
    skin, belly = (rgb("2f6fa8"), rgb("5fb4e6")), rgb("eef6fb")
    g = Geo()
    n = 13
    sections = [(4.6, 0.80, 0.55), (3.4, 0.98, 0.86), (1.4, 1.08, 1.02), (-1.6, 1.12, 1.10), (-5, 1.0, 1.02), (-9, 0.72, 0.80), (-12, 0.42, 0.52)]
    outer, inner = [], []
    for z, kw, kh in sections:
        o, q = [], []
        for i in range(n):
            a = math.pi * i / (n - 1)
            o.append(V(math.cos(a) * (w / 2 + 1.6) * kw, math.sin(a) ** 0.8 * (h + 1.8) * kh - 0.6, z + 1.8 * math.sin(a) * (1 if z > 2 else 0)))
            q.append(V(math.cos(a) * (w / 2) * max(kw, 0.96), math.sin(a) ** 0.8 * h * max(kh, 0.92) - 0.6, z + 1.2 * math.sin(a) * (1 if z > 2 else 0)))
        outer.append(o)
        inner.append(q)
    s = loft(outer[:5], skin[0], closed=False, flip=True)
    g += grad(s, 0.5, skin[1], h, skin[0])
    g += loft(inner[:5], rgb("d8485a"), closed=False)
    g += loft([outer[0], inner[0]], belly, closed=False)
    g += loft([inner[4], outer[4]], skin[0], closed=False)
    for i in range(1, n - 1):  # teeth
        a = math.pi * i / (n - 1)
        p = inner[0][i].lerp(outer[0][i], 0.35)
        d = V(-math.cos(a), -math.sin(a), 0.12).normalized()
        g += cone(p, p + d * (1.5 if i % 2 else 1.1), 0.5, 5, WHITE_, MATTE)
    for x in (-1, 1):  # eyes
        c = V(x * (w / 2 + 0.35), h * 0.86, 1.5)
        g += ellipsoid(tuple(c), (0.85, 0.95, 0.95), 10, 7, WHITE_)
        g += ellipsoid(tuple(c + V(x * 0.36, 0.02, 0.38)), (0.5, 0.55, 0.55), 8, 6, rgb("1b2333"))
        g += ellipsoid(tuple(c + V(x * 0.66, 0.26, 0.70)), (0.16, 0.16, 0.16), 6, 4, WHITE_)
        g += rbox(tuple(c + V(-x * 0.05, 0.92, 0.35)), (1.7, 0.35, 1.2), 0.12, skin[0]).rot(rz=-x * 24, pivot=tuple(c))
        f = loft([[V(x * (w / 2 + 1.2), 1.4, -0.8), V(x * (w / 2 + 1.2), 2.0, -2.0), V(x * (w / 2 + 1.2), 1.4, -3.4)],
                  [V(x * (w / 2 + 4.4), 0.2, -3.2), V(x * (w / 2 + 4.4), 0.42, -3.7), V(x * (w / 2 + 4.4), 0.2, -4.3)]], skin[0], cap0=True, cap1=True)
        g += f
    fin = Geo()
    fin.v = [V(-0.45, h + 0.6, 0.4), V(0.45, h + 0.6, 0.4), V(0.4, h + 0.7, -4.6), V(-0.4, h + 0.7, -4.6), V(0, h + 4.8, -4.4)]
    fin.f = [((0, 1, 4), skin[0], MATTE), ((1, 2, 4), skin[0], MATTE), ((2, 3, 4), skin[0], MATTE), ((3, 0, 4), skin[0], MATTE)]
    g += grad(fin, h + 0.4, skin[1], h + 4.6, skin[0])
    return g


def balloon(c1=RED, c2=YEL, c3=WHITE_):
    prof = [(0.7, 2.6), (1.5, 3.6), (2.9, 5.4), (3.5, 7.4), (3.2, 9.2), (2.1, 10.6), (0.6, 11.3), (0.0, 11.4)]
    g = lathe(prof, 16, c1)
    g.f = [(idx, [c1, c3, c2, c3][int((math.atan2(g.fc(idx).x, g.fc(idx).z) / (2 * math.pi) % 1) * 8 + 0.0) % 4] if not 6.9 < g.fc(idx).y < 7.0 else c2, k) for idx, _, k in g.f]
    g += lathe([(0.55, 0.0), (0.7, 0.15), (0.75, 0.95), (0.8, 1.0)], 10, rgb("b87436"), cap0=True)
    g += torus((0, 1.0, 0), 0.78, 0.08, 12, 5, rgb("8a4f22"))
    for i in range(4):
        a = i * math.pi / 2 + 0.78
        g += tube([(0.7 * math.sin(a), 1.0, 0.7 * math.cos(a)), (0.85 * math.sin(a), 2.8, 0.85 * math.cos(a))], 0.03, 4, rgb("6b4a30"))
    return g


def cloud(seed=1, w=16, c=(rgb("bcd8f5"), rgb("ffffff"))):
    rnd = random.Random(seed)
    b = []
    for i in range(9):
        x = (i / 8 - 0.5) * w * 0.8
        k = 1 - abs(x) / w * 1.3
        b.append((x, w * 0.10 * k * rnd.uniform(0.5, 1.5), rnd.uniform(-1, 1) * w * 0.08, w * (0.10 + 0.10 * k) * rnd.uniform(0.85, 1.15)))
    for i in range(4):
        b.append((rnd.uniform(-0.2, 0.2) * w, w * rnd.uniform(0.18, 0.28), rnd.uniform(-1, 1) * w * 0.05, w * rnd.uniform(0.10, 0.16)))
    g = blob(b, w * 0.085)
    g.v = [V(v.x, v.y if v.y > 0 else v.y * 0.35, v.z) for v in g.v]
    return grad(g, -w * 0.05, c[0], w * 0.28, c[1])


# ------------------------------------------------------------------ track furniture
def tyres(n=3, cols=(RED, WHITE_, RUBBER)):
    g = Geo()
    for i in range(n):
        t = torus((0, 0.19 + i * 0.36, 0), 0.40, 0.20, 12, 7, cols[i % len(cols)])
        g += t
    return g


def bumper(L=4.0, c1=RED, c2=WHITE_, h=0.85, n=4):
    """Inflatable striped barrier, along Z, the front side is -X."""
    r = h * 0.42
    rings = []
    m = n
    for i in range(m + 1):
        z = (i / m - 0.5) * L
        rings.append([V(math.cos(a) * r, h * 0.45 + math.sin(a) * r * 1.05, z) for a in [2 * math.pi * j / 7 + 0.45 for j in range(7)]])
    g = loft(rings, c1)
    g = stripes(g, lambda p: int((p.z / L + 0.5) * n), [c1, c2])
    return g


def rope_fence(L=4.0, c=WOODC, rope=rgb("ffe7b0")):
    g = lathe([(0.16, -0.6), (0.14, 1.12), (0.05, 1.24)], 6, c).move(0, 0, -L / 2)
    for y in (0.55, 0.98):
        pts = [(0, y - 0.16 * math.sin(math.pi * i / 4), -L / 2 + L * i / 4) for i in range(5)]
        g += tube(pts, 0.045, 3, rope, caps=False)
    return g


def chevron(c1=RED, c2=WHITE_, n=3, w=1.5):
    """Bend arrows, the board looks along +Z, the arrows point to -X (right for a driver looking at it from +Z)."""
    g = Geo()
    W = n * w
    g += rbox((0, 1.35, 0), (W + 0.24, 1.45, 0.16), 0.06, c2)
    g += rbox((0, 1.35, 0.05), (W, 1.22, 0.12), 0.04, c1)
    for i in range(n):
        x = W / 2 - (i + 0.5) * w
        f = Geo()
        a, t = 0.42, 0.34
        z = 0.125
        f.v = [V(x + a, 1.35 + a, z), V(x + a - t, 1.35 + a, z), V(x - a * 0.9, 1.35, z), V(x - a * 0.9 + t, 1.35, z), V(x + a - t, 1.35 - a, z), V(x + a, 1.35 - a, z)]
        f.f = [((0, 1, 2, 3), c2, MATTE), ((3, 2, 4, 5), c2, MATTE)]
        g += f
    for x in (-W * 0.36, W * 0.36):
        g += tube([(x, -0.6, -0.08), (x, 0.9, -0.08)], 0.09, 6, rgb("dfe6ee"))
    return g


def start_gate(half=9.0, c1=RED, c2=YEL, h=7.2):
    """Arch over the start line: the road runs along Z."""
    g = Geo()
    for x in (-1, 1):
        p = lathe([(1.05, 0), (1.1, 0.25), (0.75, 0.6), (0.68, h - 0.4), (0.8, h)], 14, c1)
        g += stripes(p, lambda c: c.y / 1.15 + math.atan2(c.x, c.z) / math.pi, [c1, WHITE_]).move(x * (half + 1.2))
        g += ellipsoid((x * (half + 1.2), h + 0.95, 0), (1.05, 1.05, 1.05), 12, 8, c2)
        g += lathe([(0.5, 0), (0.05, 0.9)], 8, WHITE_, cap0=True).move(x * (half + 1.2), h + 1.75)
    W = half * 2 + 1.4
    # chequered banner, slightly arched, both sides
    nx, ny = 24, 4
    for z, fl in ((0.35, 1), (-0.35, -1)):
        f = Geo()
        for j in range(ny + 1):
            for i in range(nx + 1):
                t = i / nx * 2 - 1
                f.v.append(V(t * W / 2, h - 2.05 + j * 0.62 + (1 - t * t) * 1.1, z))
        for j in range(ny):
            for i in range(nx):
                b = j * (nx + 1) + i
                q = (b, b + 1, b + nx + 2, b + nx + 1)
                f.f.append((q if fl > 0 else tuple(reversed(q)), rgb("20242f") if (i + j) % 2 else WHITE_, MATTE))
        g += f
    for y, r, c in ((h - 2.12, 0.2, c2), (h + 0.52, 0.26, c1)):
        pts = [(t * W / 2, y + (1 - t * t) * 1.1, 0) for t in [i / 12 * 2 - 1 for i in range(13)]]
        g += tube(pts, r, 8, c)
    for i in range(9):  # lamps
        t = i / 8 * 1.7 - 0.85
        g += ellipsoid((t * W / 2, h + 0.86 + (1 - t * t) * 1.1, 0), (0.2, 0.2, 0.2), 7, 5, rgb("fff3a0"), GLOW)
    return g


def pennants(L=8.0, n=9, y=4.2, sag=0.9):
    """String of flags along X between two poles."""
    g = tube([(-L / 2, 0, 0), (-L / 2, y + 0.3, 0)], 0.08, 6, WHITE_)
    pts = [V(-L / 2 + L * i / n, y - sag * math.sin(math.pi * i / n), 0) for i in range(n + 1)]
    g += tube(pts, 0.025, 3, WHITE_, caps=False)
    for i in range(n):
        a, b = pts[i].lerp(pts[i + 1], 0.12), pts[i].lerp(pts[i + 1], 0.88)
        m = (a + b) / 2 + V(0, -0.75, 0)
        f = Geo()
        f.v = [a, b, m]
        f.f = [((0, 2, 1), GAY[i % 7], MATTE)]
        g += f
    return g


def fan(c=RED, seed=1, up=True):
    """Spectator: a round little animal with raised hands."""
    rnd = random.Random(seed)
    skin = [rgb(x) for x in ("ffd39a", "f29a5a", "f6f1e6", "a9b4c6", "8ad06a", "c98a5a")][seed % 6]
    g = lathe([(0.30, 0), (0.36, 0.2), (0.32, 0.55), (0.18, 0.72)], 9, c, cap0=True)
    g += ellipsoid((0, 0.98, 0), (0.36, 0.33, 0.33), 10, 7, skin)
    k = seed % 3
    for x in (-1, 1):
        g += ellipsoid((x * 0.13, 1.03, 0.29), (0.055, 0.085, 0.05), 6, 4, rgb("1d2230"))
        if k == 0:
            g += cone((x * 0.21, 1.20, 0), (x * 0.30, 1.52, 0), 0.13, 5, skin, MATTE)
        elif k == 1:
            g += ellipsoid((x * 0.27, 1.26, 0), (0.13, 0.13, 0.08), 7, 5, skin)
        else:
            g += ellipsoid((x * 0.15, 1.46, 0), (0.08, 0.26, 0.07), 6, 5, skin)
        y = 1.15 if up else 0.55
        g += tube([(x * 0.27, 0.55, 0), (x * 0.47, (0.55 + y) / 2, 0.05), (x * 0.52, y, 0.08)], [0.09, 0.085, 0.10], 5, skin)
    g += ellipsoid((0, 0.92, 0.31), (0.12, 0.08, 0.08), 7, 4, tuple(min(1, x * 1.12) for x in skin))
    return g


def pier_post(h=5.0, r=0.32):
    g = lathe([(r * 1.1, -h), (r, 0.9), (r * 0.8, 1.0)], 8, WOODD, cap1=True)
    g = grad(g, -h, rgb("5e3a20"), 0.8, WOODC)
    g += torus((0, 0.45, 0), r * 1.05, 0.07, 8, 4, rgb("ffe7b0"))
    return g


def crate(s=1.0, c=WOODC):
    g = rbox((0, s / 2, 0), (s, s, s), 0.05, c)
    for sx in (-1, 1):
        for y in (0.08, 0.92):
            g += rbox((0, s * y, sx * s * 0.5), (s * 1.04, s * 0.17, 0.08), 0.02, rgb("eab173"))
            g += rbox((sx * s * 0.5, s * y, 0), (0.08, s * 0.17, s * 1.04), 0.02, rgb("eab173"))
    return g


def barrel(c=BLUE):
    g = lathe([(0.42, 0), (0.50, 0.28), (0.52, 0.55), (0.50, 0.82), (0.42, 1.1)], 12, c, cap1=True)
    for y in (0.24, 0.86):
        g += torus((0, y, 0), 0.50, 0.05, 12, 4, rgb("f2f5f9"))
    return g


def island(r=40, h=16, seed=1, c=(rgb("e9c982"), rgb("5fb648")), trees=True):
    """Far island: sand, green hill, a few dots of trees."""
    n = 22
    rings = []
    o = Vector((seed * 3.7, 0, seed))
    for k, (q, y) in enumerate(((1.0, -2), (0.86, 1.2), (0.70, 3), (0.52, h * 0.5), (0.30, h * 0.82), (0.10, h), (0, h * 1.02))):
        rg = []
        for i in range(n):
            a = 2 * math.pi * i / n
            f = 1 + 0.35 * mnoise.noise(Vector((math.sin(a) * 1.3, k * 0.35, math.cos(a) * 1.3)) + o)
            rg.append(V(math.sin(a) * r * q * f, y * (0.9 + 0.2 * f) if k > 1 else y, math.cos(a) * r * q * f))
        rings.append(rg)
    g = loft(rings, c[0])
    g.f = [(idx, c[0] if g.fc(idx).y < 3.2 else tuple(x * (0.85 + 0.3 * g.fc(idx).y / h) for x in c[1]), k) for idx, _, k in g.f]
    return g


def volcano(r=70, h=60, c=(rgb("4f9a4a"), rgb("8f6f74")), lava=True):
    n = 26
    rings = []
    for k, (q, y) in enumerate(((1.0, -3), (0.80, h * 0.12), (0.60, h * 0.30), (0.42, h * 0.55), (0.28, h * 0.82), (0.20, h), (0.15, h * 0.97), (0.10, h * 0.86))):
        rg = []
        for i in range(n):
            a = 2 * math.pi * i / n
            f = 1 + 0.22 * mnoise.noise(Vector((math.sin(a) * 2.2, k * 0.3, math.cos(a) * 2.2)))
            rg.append(V(math.sin(a) * r * q * f, y, math.cos(a) * r * q * f))
        rings.append(rg)
    g = grad(loft(rings, c[0]), 0, c[0], h * 0.75, c[1])
    if lava:
        g += lathe([(r * 0.13, h * 0.9), (0.0, h * 0.91)], 12, rgb("ff8a2a"), GLOW)
    return g


def massif(r=100, h=90, seed=1, low=rgb("5f8a5a"), rock=rgb("8d8a94"), snow=None, line=0.5, n=28, rings=8):
    """A far mountain with ridges and gorges. low: the foot, rock: the steep part, snow: what lies above the line."""
    o = Vector((seed * 7.3, seed * 2.1, seed * 4.7))

    def height(x, z):
        q = math.hypot(x, z) / r
        p = Vector((x / r * 1.9, 0.0, z / r * 1.9)) + o
        ridge = 1.0 - abs(mnoise.noise(p)) * 2.4
        fine = 1.0 - abs(mnoise.noise(p * 2.3)) * 2.0
        body = max(0.0, 1.0 - q) ** 1.2
        return h * body * (0.66 + 0.40 * ridge + 0.16 * fine * (1 - body * 0.5)) - 5.0 * q

    pts = []
    for k in range(rings):
        q = (1.0 - k / rings) ** 1.12
        row = []
        for i in range(n):
            a = 2 * math.pi * (i + 0.5 * (k % 2)) / n
            f = 1 + 0.22 * mnoise.noise(Vector((math.sin(a) * 1.4, 3.0, math.cos(a) * 1.4)) + o)
            x, z = math.sin(a) * r * q * f, math.cos(a) * r * q * f
            row.append(V(x, height(x / f, z / f), z))
        pts.append(row)
    top = height(0, 0)
    pts.append([V(0, top * 1.03, 0)] * n)
    g = loft(pts, rock)
    out = []
    for idx, _, k in g.f:
        c = g.fc(idx)
        a, b, d = (g.v[i] for i in idx[:3])
        nn = (b - a).cross(d - a)
        if nn.length < 1e-6:
            nn = (g.v[idx[2]] - a).cross(g.v[idx[3]] - a)
        flat = abs(nn.y) / max(nn.length, 1e-6)
        wave = mnoise.noise(c * (3.2 / r) + o)
        t = c.y / top
        if snow and t > line + 0.16 * wave - 0.22 * (flat - 0.6):
            col = snow
        else:
            m = clamp((t - 0.10 + 0.14 * wave) * 2.6 + (0.62 - flat) * 1.2)
            col = tuple(lerp(p_, q_, m) * (0.94 + 0.12 * wave) for p_, q_ in zip(low, rock))
        out.append((idx, col, k))
    g.f = out
    return g


def gull():
    g = ellipsoid((0, 0, 0), (0.16, 0.15, 0.36), 8, 6, WHITE_)
    for x in (-1, 1):
        f = Geo()
        f.v = [V(x * 0.1, 0.05, 0.16), V(x * 0.1, 0.05, -0.14), V(x * 0.62, 0.26, -0.06), V(x * 0.62, 0.26, 0.16), V(x * 1.15, 0.10, -0.16)]
        f.f = [((0, 1, 2, 3), WHITE_, MATTE), ((3, 2, 4), rgb("5a6472"), MATTE)]
        g += f
    g += cone((0, 0.02, 0.33), (0, -0.01, 0.52), 0.05, 5, ORANGE, MATTE)
    return g
