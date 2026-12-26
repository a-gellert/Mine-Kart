"""Mesh kit: solids with a colour and a surface code per face, ambient occlusion, own GLB writer.
Game space: Y up, a vehicle looks along +Z, its right side is -X.

Surface codes (vertex alpha * 7): 0 glow, 1 paint (takes the tint), 2 second paint, 3 dark paint, 4 glass,
5 metal, 6 rubber / skin with a soft sheen, 7 plain.
"""
import json
import math
import os
import struct

import numpy as np

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
GLOW, PAINT, LIGHT, DARK, GLASS, METAL, SKIN, MATTE = range(8)
WHITE = (1.0, 1.0, 1.0)
SIMPLE = False  # True while building scenery


def rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def V(x, y, z):
    return Vector((x, y, z))


def g2b(p):
    return Vector((p[0], -p[2], p[1]))


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


class Geo:
    def __init__(self):
        self.v = []   # Vector
        self.f = []   # (vertex indices, (r, g, b), surface code)

    def add(self, other):
        base = len(self.v)
        self.v.extend(v.copy() for v in other.v)
        self.f.extend((tuple(i + base for i in idx), c, k) for idx, c, k in other.f)
        return self

    def __iadd__(self, other):
        return self.add(other)

    def __add__(self, other):
        return Geo().add(self).add(other)

    def copy(self):
        return Geo().add(self)

    def oriented(self, name=""):
        """Closed pieces that came out inside out are turned over: light is baked on the front side only."""
        par = list(range(len(self.v)))

        def find(i):
            while par[i] != i:
                par[i] = par[par[i]]
                i = par[i]
            return i
        for idx, _, _ in self.f:
            a = find(idx[0])
            for j in idx[1:]:
                par[find(j)] = a
        groups = {}
        for k, (idx, _, _) in enumerate(self.f):
            groups.setdefault(find(idx[0]), []).append(k)
        turned = 0
        for ks in groups.values():
            edges, vol = {}, 0.0
            o = self.v[self.f[ks[0]][0][0]]
            for k in ks:
                idx = self.f[k][0]
                for i in range(len(idx)):
                    e = (min(idx[i], idx[i - 1]), max(idx[i], idx[i - 1]))
                    edges[e] = edges.get(e, 0) + 1
                a = self.v[idx[0]] - o
                for i in range(1, len(idx) - 1):
                    vol += a.dot((self.v[idx[i]] - o).cross(self.v[idx[i + 1]] - o))
            if vol < 0 and sum(1 for n in edges.values() if n != 2) <= len(edges) * 0.12:
                turned += 1
                for k in ks:
                    idx, c, q = self.f[k]
                    self.f[k] = (tuple(reversed(idx)), c, q)
        if turned and name:
            print("  turned over: %s x%d of %d" % (name, turned, len(groups)))
        return self

    def xform(self, m):
        self.v = [m @ v for v in self.v]
        if m.determinant() < 0:
            self.f = [(tuple(reversed(idx)), c, k) for idx, c, k in self.f]
        return self

    def move(self, x=0.0, y=0.0, z=0.0):
        return self.xform(Matrix.Translation((x, y, z)))

    def rot(self, rx=0.0, ry=0.0, rz=0.0, pivot=(0, 0, 0)):
        m = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix().to_4x4()
        p = Matrix.Translation(pivot)
        return self.xform(p @ m @ p.inverted())

    def scale(self, sx, sy=None, sz=None, pivot=(0, 0, 0)):
        sy = sx if sy is None else sy
        sz = sx if sz is None else sz
        p = Matrix.Translation(pivot)
        return self.xform(p @ Matrix.Diagonal((sx, sy, sz, 1.0)) @ p.inverted())

    def mirror_x(self):
        g = self.copy().xform(Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0)))
        return g

    def deform(self, fn):
        self.v = [fn(v) for v in self.v]
        return self

    def fc(self, idx):
        c = Vector((0, 0, 0))
        for i in idx:
            c += self.v[i]
        return c / len(idx)

    def paint(self, color, code=MATTE, where=None):
        self.f = [(idx, color, code) if (where is None or where(self.fc(idx))) else (idx, c, k)
                  for idx, c, k in self.f]
        return self

    def tris(self):
        return sum(len(idx) - 2 for idx, _, _ in self.f)


def merge(*geos):
    g = Geo()
    for x in geos:
        g.add(x)
    return g


def _weld(g, eps=1e-5):
    """Merges equal points (poles, seams) and drops degenerate faces."""
    keys, remap, verts = {}, [], []
    for v in g.v:
        k = (round(v.x / eps), round(v.y / eps), round(v.z / eps))
        j = keys.get(k)
        if j is None:
            j = keys[k] = len(verts)
            verts.append(v)
        remap.append(j)
    faces = []
    for idx, c, k in g.f:
        out = []
        for i in idx:
            j = remap[i]
            if j not in out:
                out.append(j)
        if len(out) >= 3:
            faces.append((tuple(out), c, k))
    g.v, g.f = verts, faces
    return g


def loft(rings, color=WHITE, code=MATTE, closed=True, cap0=False, cap1=False, flip=False):
    """Skin over rings that go upwards; the points of a ring go counter-clockwise seen from above."""
    g = Geo()
    n = len(rings[0])
    for r in rings:
        g.v.extend(Vector(p) for p in r)
    for i in range(len(rings) - 1):
        for j in range(n if closed else n - 1):
            a = i * n + j
            b = i * n + (j + 1) % n
            g.f.append(((a, b, b + n, a + n), color, code))
    if cap0:
        g.f.append((tuple(range(n - 1, -1, -1)), color, code))
    if cap1:
        base = (len(rings) - 1) * n
        g.f.append((tuple(range(base, base + n)), color, code))
    if flip:
        g.f = [(tuple(reversed(idx)), c, k) for idx, c, k in g.f]
    return _weld(g)


FINE = 1  # store pictures: 2 makes everything round twice as smooth


def ring(cx, cy, cz, rx, rz, n, phase=0.0, power=2.0):
    """Horizontal super-ellipse; angle 0 looks along +Z and grows towards +X."""
    out = []
    e = 2.0 / power
    for i in range(n):
        a = phase + 2 * math.pi * i / n
        s, c = math.sin(a), math.cos(a)
        out.append(V(cx + rx * math.copysign(abs(s) ** e, s), cy, cz + rz * math.copysign(abs(c) ** e, c)))
    return out


def lathe(profile, n=12, color=WHITE, code=MATTE, sx=1.0, sz=1.0, phase=0.0, cap0=False, cap1=False,
          power=2.0):
    """profile = [(radius, y), ...] from bottom to top."""
    rings = [ring(0, y, 0, max(r, 0.0) * sx, max(r, 0.0) * sz, n * FINE if n > 6 else n, phase, power) for r, y in profile]
    return loft(rings, color, code, cap0=cap0, cap1=cap1)


def ellipsoid(c, r, n=14, m=9, color=WHITE, code=MATTE, lat0=-90.0, lat1=90.0, power=2.0, vpower=2.0,
              phase=0.0):
    size = max(r)
    if size < 0.05:
        n, m = min(n, 6), min(m, 3)
    elif size < 0.1:
        n, m = min(n, 8), min(m, 5)
    elif size < 0.14:
        n, m = min(n, 10), min(m, 5)
    n, m = n * FINE, m * FINE
    rings = []
    for i in range(m + 1):
        lat = math.radians(lerp(lat0, lat1, i / m))
        cl, sl = math.cos(lat), math.sin(lat)
        cl = math.copysign(abs(cl) ** (2.0 / vpower), cl) if abs(cl) > 1e-6 else 0.0
        sl = math.copysign(abs(sl) ** (2.0 / vpower), sl)
        rings.append(ring(c[0], c[1] + r[1] * sl, c[2], r[0] * cl, r[2] * cl, n, phase, power))
    return loft(rings, color, code)


def tube(pts, radii, n=8, color=WHITE, code=MATTE, caps=True, flat=1.0, up=None, phase=0.0):
    """Tube along a polyline, radii: a number or a list."""
    pts = [Vector(p) for p in pts]
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * len(pts)
    rm = max(radii)
    n = min(n, 3 if rm < 0.0125 else 4 if rm < 0.02 else 5 if rm < 0.035 else 6 if rm < 0.055 else 10) * FINE
    dirs = []
    for i in range(len(pts)):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        dirs.append(d.normalized() if d.length > 1e-6 else V(0, 1, 0))
    ref = Vector(up) if up else (V(0, 0, 1) if abs(dirs[0].y) > 0.9 else V(0, 1, 0))
    nx = (ref - dirs[0] * ref.dot(dirs[0])).normalized()
    frames = []
    prev = dirs[0]
    for d in dirs:
        nx = prev.rotation_difference(d) @ nx
        nx = (nx - d * nx.dot(d)).normalized()
        frames.append((nx, d.cross(nx), d))
        prev = d

    def circle(p, fr, r):
        x, y, _ = fr
        return [p + x * (math.cos(phase + 2 * math.pi * j / n) * r) + y * (math.sin(phase + 2 * math.pi * j / n) * r * flat)
                for j in range(n)]

    rings = []
    if caps:
        d = frames[0][2]
        rings.append(circle(pts[0] - d * radii[0] * 0.45, frames[0], 0.0))
    for p, fr, r in zip(pts, frames, radii):
        rings.append(circle(p, fr, r))
    if caps:
        d = frames[-1][2]
        rings.append(circle(pts[-1] + d * radii[-1] * 0.45, frames[-1], 0.0))
    return loft(rings, color, code)


def torus(c, R, r, n=16, m=6, color=WHITE, code=MATTE, sx=1.0, sz=1.0, arc=(0, 360), flat=1.0):
    """Ring around the Y axis; arc: a part of the circle in degrees."""
    full = arc[1] - arc[0] >= 359.9
    n = min(n, 5 if R < 0.04 else 7 if R < 0.085 else 9 if R < 0.13 else 12 if R < 0.2 else 16) * FINE
    m = min(m, 3 if r < 0.0185 else 4 if r < 0.035 else 6) * FINE
    rings = []
    for i in range(n + 1):
        a = math.radians(arc[0] + (arc[1] - arc[0]) * i / n)
        base = Vector(c) + V(math.sin(a) * sx * R, 0, math.cos(a) * sz * R)
        dn = V(math.sin(a) / sx, 0, math.cos(a) / sz).normalized()
        rings.append([base + dn * (math.cos(2 * math.pi * j / m) * r)
                      + V(0, math.sin(2 * math.pi * j / m) * r * flat, 0) for j in range(m)])
    return loft(rings, color, code, cap0=not full, cap1=not full, flip=True)


def rbox(c, size, bevel=0.02, color=WHITE, code=MATTE, taper=1.0):
    """Box with bevelled edges; a bevel of 4 cm and less is not worth its vertices on scenery (SIMPLE)."""
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    if SIMPLE and bevel <= 0.045:
        g = Geo()
        for sy in (-1, 1):
            t = taper if sy > 0 else 1.0
            for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                g.v.append(Vector(c) + V(sx * hx * t, sy * hy, sz * hz * t))
        g.f = [(q, color, code) for q in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))]
        return g
    b = min(bevel, hx * 0.9, hy * 0.9, hz * 0.9)
    bm = bmesh.new()
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                t = taper if sy > 0 else 1.0
                for p in ((sx * (hx - b) * t, sy * hy, sz * (hz - b) * t),
                          (sx * hx * t, sy * (hy - b), sz * (hz - b) * t),
                          (sx * (hx - b) * t, sy * (hy - b), sz * hz * t)):
                    bm.verts.new(Vector(c) + Vector(p))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.02, verts=bm.verts, edges=bm.edges)
    bm.verts.index_update()
    g = Geo()
    bm.verts.ensure_lookup_table()
    g.v = [v.co.copy() for v in bm.verts]
    g.f = [(tuple(v.index for v in f.verts), color, code) for f in bm.faces]
    bm.free()
    return g


def cone(base, tip, r, n=6, color=WHITE, code=METAL):
    base, tip = Vector(base), Vector(tip)
    d = (tip - base).normalized()
    ref = V(0, 0, 1) if abs(d.y) > 0.9 else V(0, 1, 0)
    x = (ref - d * ref.dot(d)).normalized()
    y = d.cross(x)
    ring0 = [base + (x * math.cos(2 * math.pi * j / n) + y * math.sin(2 * math.pi * j / n)) * r for j in range(n)]
    return loft([ring0, [tip] * n], color, code, cap0=True)


def bvh_of(geos):
    verts, polys = [], []
    for g in geos:
        base = len(verts)
        verts.extend(g.v)
        polys.extend([tuple(i + base for i in idx) for idx, _, _ in g.f])
    return BVHTree.FromPolygons(verts, polys) if polys else None


def vertex_normals(g):
    nrm = [Vector((0, 0, 0)) for _ in g.v]
    for idx, _, _ in g.f:
        n = Vector((0, 0, 0))
        for k in range(len(idx)):
            a, b = g.v[idx[k]], g.v[idx[(k + 1) % len(idx)]]
            n.x += (a.y - b.y) * (a.z + b.z)
            n.y += (a.z - b.z) * (a.x + b.x)
            n.z += (a.x - b.x) * (a.y + b.y)
        for i in idx:
            nrm[i] += n
    return [n.normalized() if n.length > 1e-12 else V(0, 1, 0) for n in nrm]


_DIRS = []
for _i in range(40):
    _u = (_i + 0.5) / 40
    _r = math.sqrt(_u)
    _a = _i * 2.399963
    _DIRS.append(Vector((_r * math.cos(_a), _r * math.sin(_a), math.sqrt(1 - _u))))


def bake_ao(g, dist=0.3, strength=0.6, ground=0.0):
    """Ambient occlusion per vertex, a list of multipliers."""
    bvh = bvh_of([g])
    out = []
    for p, n in zip(g.v, vertex_normals(g)):
        q = V(0, 0, 1).rotation_difference(n)
        o = p + n * 0.006
        hit = 0.0
        for d in _DIRS:
            w = q @ d
            loc, _, _, dd = bvh.ray_cast(o, w, dist)
            if loc is not None:
                hit += 1.0 - (dd / dist) ** 2 * 0.6
            elif ground is not None and w.y < -0.05:
                t = (o.y - ground) / -w.y
                if 0 <= t < dist:
                    hit += 1.0 - (t / dist) ** 2 * 0.6
        out.append(1.0 - strength * hit / len(_DIRS))
    return out


# ======================================================================= ARRAYS
def arrays(g, sharp=50.0, ao=None, extra=None):
    """Geo -> split vertices: pos, nrm, col (rgb + code / 7), tri and, with extra(v), two numbers per vertex."""
    cs = math.cos(math.radians(sharp))
    fn = []
    inc = [[] for _ in g.v]
    for fi, (idx, _, _) in enumerate(g.f):
        n = Vector((0, 0, 0))
        for k in range(len(idx)):
            a, b = g.v[idx[k]], g.v[idx[(k + 1) % len(idx)]]
            n.x += (a.y - b.y) * (a.z + b.z)
            n.y += (a.z - b.z) * (a.x + b.x)
            n.z += (a.x - b.x) * (a.y + b.y)
        fn.append((n, n.normalized() if n.length > 1e-12 else V(0, 1, 0)))
        for i in idx:
            inc[i].append(fi)
    keys, pos, nrm, col, uv, tri = {}, [], [], [], [], []
    for fi, (idx, c, code) in enumerate(g.f):
        out = []
        for k, vi in enumerate(idx):
            m = Vector((0, 0, 0))
            for f2 in inc[vi]:
                if fn[f2][1].dot(fn[fi][1]) >= cs:
                    m += fn[f2][0]
            m = m.normalized() if m.length > 1e-12 else fn[fi][1]
            cc = c[k] if isinstance(c, list) else c
            key = (vi, round(m.x, 2), round(m.y, 2), round(m.z, 2), round(cc[0], 3), round(cc[1], 3), round(cc[2], 3), code)
            j = keys.get(key)
            if j is None:
                j = keys[key] = len(pos)
                v = g.v[vi]
                a = 1.0 if (ao is None or code == GLOW) else ao[vi]
                pos.append((v.x, v.y, v.z))
                nrm.append((m.x, m.y, m.z))
                col.append((cc[0] * a, cc[1] * a, cc[2] * a, code / 7.0))
                uv.append(extra(v) if extra else (0.0, 0.0))
            out.append(j)
        for k in range(1, len(out) - 1):
            tri.append((out[0], out[k], out[k + 1]))
    return dict(pos=np.array(pos, np.float32).reshape(-1, 3), nrm=np.array(nrm, np.float32).reshape(-1, 3),
                col=np.array(col, np.float32).reshape(-1, 4), uv=np.array(uv, np.float32).reshape(-1, 2),
                tri=np.array(tri, np.int32).reshape(-1, 3))


def mat(x=0.0, y=0.0, z=0.0, yaw=0.0, scale=1.0, pitch=0.0, roll=0.0):
    """Placement matrix, angles in degrees; yaw turns +Z towards +X."""
    s = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
    m = Matrix.Translation((x, y, z)) @ Euler((math.radians(pitch), math.radians(yaw), math.radians(roll)), "XYZ").to_matrix().to_4x4()
    return np.array(m @ Matrix.Diagonal((*s, 1.0)), np.float64)


class Batch:
    """Many placed copies merged into one mesh."""
    KEYS = ("pos", "nrm", "col", "uv")

    def __init__(self):
        self.parts = []

    def add(self, a, m=None, tint=None, uv=None):
        p = {k: a[k] for k in self.KEYS}
        p["tri"] = a["tri"]
        if m is not None:
            r = m[:3, :3]
            p["pos"] = (a["pos"] @ r.T + m[:3, 3]).astype(np.float32)
            n = a["nrm"] @ np.linalg.inv(r)
            p["nrm"] = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)).astype(np.float32)
            if np.linalg.det(r) < 0:
                p["tri"] = a["tri"][:, ::-1]
        if tint is not None:
            c = a["col"].copy()
            c[:, :3] *= np.array(tint, np.float32)
            p["col"] = c
        if uv is not None:
            p["uv"] = np.tile(np.array(uv, np.float32), (len(p["pos"]), 1))
        self.parts.append(p)
        return self

    def merged(self):
        out = {k: np.concatenate([p[k] for p in self.parts]) for k in self.KEYS}
        base, tris = 0, []
        for p in self.parts:
            tris.append(p["tri"] + base)
            base += len(p["pos"])
        out["tri"] = np.concatenate(tris)
        return out


def to_object(name, a, material=None, smooth=True):
    """Arrays in game space -> Blender object (Z up)."""
    me = bpy.data.meshes.new(name)
    n, t = len(a["pos"]), len(a["tri"])
    p = np.empty((n, 3), np.float32)
    p[:, 0], p[:, 1], p[:, 2] = a["pos"][:, 0], -a["pos"][:, 2], a["pos"][:, 1]
    me.vertices.add(n)
    me.vertices.foreach_set("co", p.ravel())
    me.loops.add(t * 3)
    me.loops.foreach_set("vertex_index", a["tri"].astype(np.int32).ravel())
    me.polygons.add(t)
    me.polygons.foreach_set("loop_start", np.arange(0, t * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(t, bool))
        q = np.empty((n, 3), np.float32)
        q[:, 0], q[:, 1], q[:, 2] = a["nrm"][:, 0], -a["nrm"][:, 2], a["nrm"][:, 1]
        me.normals_split_custom_set_from_vertices(q.tolist())
    for nm, src in (("Col", a["col"]), ("Bake", np.zeros((n, 4), np.float32))):
        c = me.color_attributes.new(nm, "FLOAT_COLOR", "POINT")
        c.data.foreach_set("color", src.astype(np.float32).ravel())
    if material:
        me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ========================================================================== GLB
def pack(m, step):
    """Scenery only: coarser numbers, equal points glued, points in the order of use. The archive gets a sixth smaller."""
    pos = np.round(m["pos"] / step).astype(np.int64)
    uv = np.round(m["uv"] * 512).astype(np.int64)
    col = np.minimum(255, (np.clip(m["col"], 0, 1) * 255 + 2.5).astype(np.int64) // 4 * 4)
    col[:, 3] = (np.clip(m["col"][:, 3], 0, 1) * 255 + 0.5).astype(np.int64)
    _, first, inv = np.unique(np.concatenate([pos, uv, col], 1), axis=0, return_index=True, return_inverse=True)
    tri = inv.reshape(-1)[np.asarray(m["tri"]).reshape(-1)].reshape(-1, 3)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    flat = tri.reshape(-1)
    _, at = np.unique(flat, return_index=True)
    order = flat[np.sort(at)]
    new = np.zeros(len(first), np.int64)
    new[order] = np.arange(len(order))
    src = first[order]
    return dict(pos=pos[src] * step, uv=uv[src] / 512, col=col[src] / 255, tri=new[flat].reshape(-1, 3))


def write_glb(path, meshes, step=1 / 256):
    """meshes: [(name, {pos, tri, nrm?, col?, uv?, uv1?})]. Positions are rounded: the archive packs better."""
    buf, views, accs, nodes, gm = bytearray(), [], [], [], []

    def put(arr, ctype, kind, target, norm=False, minmax=False):
        while len(buf) % 4:
            buf.append(0)
        raw = arr.tobytes()
        views.append(dict(buffer=0, byteOffset=len(buf), byteLength=len(raw), target=target))
        buf.extend(raw)
        acc = dict(bufferView=len(views) - 1, componentType=ctype, count=len(arr) if kind != "SCALAR" else arr.size, type=kind)
        if norm:
            acc["normalized"] = True
        if minmax:
            acc["min"], acc["max"] = [float(x) for x in arr.min(0)], [float(x) for x in arr.max(0)]
        accs.append(acc)
        return len(accs) - 1

    for name, m in meshes:
        att = {"POSITION": put(np.round(m["pos"] / step).astype(np.float32) * np.float32(step), 5126, "VEC3", 34962, minmax=True)}
        if m.get("nrm") is not None:
            q = np.where(np.linalg.norm(m["nrm"], axis=1, keepdims=True) > 0.5, m["nrm"], np.array([0, 1, 0]))
            q = np.round(q / np.linalg.norm(q, axis=1, keepdims=True) * 256) / 256
            att["NORMAL"] = put(q.astype(np.float32), 5126, "VEC3", 34962)
        if m.get("uv") is not None:
            att["TEXCOORD_0"] = put(np.round(m["uv"] * 4096).astype(np.float32) / 4096, 5126, "VEC2", 34962)
        if m.get("uv1") is not None:
            att["TEXCOORD_1"] = put(np.round(m["uv1"] * 8192).astype(np.float32) / 8192, 5126, "VEC2", 34962)
        if m.get("col") is not None:
            att["COLOR_0"] = put((np.clip(m["col"], 0, 1) * 255 + 0.5).astype(np.uint8), 5121, "VEC4", 34962, norm=True)
        tri = m["tri"]
        wide = len(m["pos"]) > 65535
        ind = put(tri.astype(np.uint32 if wide else np.uint16).reshape(-1), 5125 if wide else 5123, "SCALAR", 34963)
        gm.append(dict(name=name, primitives=[dict(attributes=att, indices=ind, material=0)]))
        nodes.append(dict(name=name, mesh=len(gm) - 1))
    while len(buf) % 4:
        buf.append(0)
    js = dict(asset=dict(version="2.0", generator="kart"), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=gm,
              materials=[dict(name="default")], accessors=accs, bufferViews=views, buffers=[dict(byteLength=len(buf))])
    j = json.dumps(js, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(j) + 8 + len(buf)))
        f.write(struct.pack("<II", len(j), 0x4E4F534A) + j)
        f.write(struct.pack("<II", len(buf), 0x004E4942) + bytes(buf))


def write_png(path, rgb_or_rgba):
    """uint8 array h x w (x channels), the first row on top."""
    import zlib
    a = rgb_or_rgba
    if a.ndim == 2:
        a = a[:, :, None]
    h, w, c = a.shape
    kind = {1: 0, 3: 2, 4: 6}[c]
    rows = np.empty((h, 1 + w * c), np.uint8)
    rows[:, 0] = 1  # Sub filter
    flat = a.reshape(h, w * c).astype(np.int16)
    sub = flat.copy()
    sub[:, c:] -= flat[:, :-c]
    rows[:, 1:] = (sub & 255).astype(np.uint8)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, kind, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(rows.tobytes(), 9)) + chunk(b"IEND", b""))


def weld(a, col=1 / 48):
    """Merges vertices with the same place and (almost) the same colour: baked meshes need no normals."""
    k = np.concatenate([np.round(a["pos"] * 256), np.round(a["col"] / col), np.round(a["uv"] * 64)], 1).astype(np.int64)
    _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    t = inv.reshape(-1)[a["tri"]]
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    return dict(pos=a["pos"][first], col=a["col"][first], uv=a["uv"][first], tri=t[ok])
