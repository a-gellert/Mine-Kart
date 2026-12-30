"""Turns any solid of geo.py into cubes, the way the whole game looks: vox.cubes(geo, size) -> arrays like geo.arrays().

A cell is full when its middle is inside a closed piece or when enough of a thin surface goes through it. The colour of
every outer face is what a ray from outside meets first, so eyes, stripes and other small things stay where they were.
Equal neighbouring faces are merged into one quad.
"""
import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from geo import GLOW, Geo

DIRS = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)])
# the two axes of a face, counter-clockwise from outside: u x v = normal
AXES = [(1, 2), (2, 1), (2, 0), (0, 2), (0, 1), (1, 0)]


def _pieces(g):
    """Connected pieces: faces, closed or not, volume."""
    par = list(range(len(g.v)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for idx, _, _ in g.f:
        a = find(idx[0])
        for j in idx[1:]:
            par[find(j)] = a
    groups = {}
    for k, (idx, _, _) in enumerate(g.f):
        groups.setdefault(find(idx[0]), []).append(k)
    out = []
    for ks in groups.values():
        edges, vol = {}, 0.0
        o = g.v[g.f[ks[0]][0][0]]
        for k in ks:
            idx = g.f[k][0]
            for i in range(len(idx)):
                e = (min(idx[i], idx[i - 1]), max(idx[i], idx[i - 1]))
                edges[e] = edges.get(e, 0) + 1
            a = g.v[idx[0]] - o
            for i in range(1, len(idx) - 1):
                vol += a.dot((g.v[idx[i]] - o).cross(g.v[idx[i + 1]] - o))
        bad = sum(1 for n in edges.values() if n != 2)
        out.append((ks, bad <= len(edges) * 0.12, abs(vol) / 6))
    return out


def _fill(g, pieces, s, off, thin):
    """Full cells for one position of the grid."""
    pts = np.array([tuple(v) for v in g.v])
    lo = np.floor((pts.min(0) - off) / s).astype(int) - 1
    n = np.ceil((pts.max(0) - off) / s).astype(int) + 1 - lo
    full = np.zeros(n, bool)
    area = np.zeros(n)
    tri = np.array([(f[0][0], f[0][i], f[0][i + 1]) for f in g.f for i in range(1, len(f[0]) - 1)])
    a, b, c = pts[tri[:, 0]], pts[tri[:, 1]], pts[tri[:, 2]]
    ar = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    cnt = np.maximum(1, np.ceil(ar / (s * s / 14))).astype(int)
    k = np.repeat(np.arange(len(tri)), cnt)
    r = np.random.default_rng(7).random((len(k), 2))
    q = np.sqrt(r[:, 0:1])
    p = a[k] * (1 - q) + b[k] * (q * (1 - r[:, 1:2])) + c[k] * (q * r[:, 1:2])
    cell = np.floor((p - off) / s).astype(int) - lo
    np.add.at(area, tuple(cell.T), (ar / cnt)[k])
    full |= area > thin * s * s
    for ks, closed, vol in pieces:
        if not closed or vol < s ** 3 * 0.4:
            continue
        used = sorted({i for k in ks for i in g.f[k][0]})
        mp = {v: i for i, v in enumerate(used)}
        t = BVHTree.FromPolygons([g.v[i] for i in used], [tuple(mp[i] for i in g.f[k][0]) for k in ks])
        q = pts[used]
        i0 = np.maximum(np.floor((q.min(0) - off) / s).astype(int) - lo, 0)
        i1 = np.minimum(np.floor((q.max(0) - off) / s).astype(int) - lo + 1, n)
        for i in range(i0[0], i1[0]):
            for j in range(i0[1], i1[1]):
                for m in range(i0[2], i1[2]):
                    if full[i, j, m]:
                        continue
                    pc = Vector(((i + lo[0] + 0.5) * s + off[0], (j + lo[1] + 0.5) * s + off[1], (m + lo[2] + 0.5) * s + off[2]))
                    co, nr, _, _ = t.find_nearest(pc)
                    if co is not None and (pc - co).dot(nr) < 0:
                        full[i, j, m] = True
    return full, lo


def solid(g, s, thin=0.34, odd=None):
    """Geo -> full cells, colours of the faces: (full, lo, off, colour index n x 6, palette)."""
    pieces = _pieces(g)
    true = sum(v for _, _, v in pieces)
    best = None
    for h in ((0.0, 0.5) if odd is None else ((0.5,) if odd else (0.0,))):
        off = np.array([h * s, 0.0, h * s])
        full, lo = _fill(g, pieces, s, off, thin)
        err = abs(full.sum() * s ** 3 - true)
        if full.any() and (best is None or err < best[0] * 0.97):
            best = (err, full, lo, off)
    if best is None:
        return None
    _, full, lo, off = best
    # what is closed from all sides is not seen
    tree = BVHTree.FromPolygons(g.v, [f[0] for f in g.f])
    pal, look = [], {}
    face = np.full(full.shape + (6,), -1, np.int32)
    taps = ((0, 0), (0.27, 0.27), (-0.27, 0.27), (0.27, -0.27), (-0.27, -0.27))
    for i, j, m in np.argwhere(full):
        c = (np.array((i, j, m)) + lo + 0.5) * s + off
        for d in range(6):
            q = np.array((i, j, m)) + DIRS[d]
            if full[tuple(q)] if (q >= 0).all() and (q < full.shape).all() else False:
                continue
            votes = {}
            ua, va = AXES[d]
            for tu, tv in taps:
                o = c + DIRS[d] * s * 1.05
                o[ua] += tu * s
                o[va] += tv * s
                _, _, hit, _ = tree.ray_cast(Vector(o), Vector(-DIRS[d].astype(float)), s * 1.5)
                if hit is not None:
                    votes[hit] = votes.get(hit, 0) + 1
            if votes:
                by = {}
                for k, n in votes.items():
                    key = _key(g.f[k])
                    by[key] = by.get(key, 0) + n * (1.6 if key[1] == GLOW else 1)
                key = max(by, key=by.get)
            else:
                key = _key(g.f[tree.find_nearest(Vector(c))[2]])
            if key not in look:
                look[key] = len(pal)
                pal.append(key)
            face[i, j, m, d] = look[key]
    return full, lo, off, face, pal


def _key(f):
    c = f[1]
    if isinstance(c, list):
        c = tuple(sum(q[i] for q in c) / len(c) for i in range(3))
    return tuple(round(v * 40) / 40 for v in c), f[2]


def mesh(full, lo, off, face, pal, s, ao=0.0, span=64, extra=None):
    """Quads. ao: strength of the shade in the corners between cubes (0 = the light is baked later)."""
    pos, nrm, col, tri = [], [], [], []
    pad = np.pad(full, 1)
    sh = np.array(full.shape)
    for d in range(6):
        ua, va = AXES[d]
        ax = 3 - ua - va
        side = 1 if DIRS[d][ax] > 0 else 0
        for k in range(sh[ax]):
            sel = [slice(None)] * 3
            sel[ax] = k
            idx = face[tuple(sel) + (d,)]  # the free axes stay in the order x, y, z
            lay = np.moveaxis(face[..., d], (ua, va, ax), (0, 1, 2))[:, :, k]
            if (lay < 0).all():
                continue
            nu, nv = lay.shape
            shade = None
            if ao:
                kk = k + 1 + (1 if side else -1)  # the layer in front of the faces
                fr = np.moveaxis(pad, (ua, va, ax), (0, 1, 2))[:, :, kk]
                shade = np.zeros((nu, nv, 4), np.int8)
                for q, (du, dv) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
                    a = fr[1 + du:1 + du + nu, 1:1 + nv]
                    b = fr[1:1 + nu, 1 + dv:1 + dv + nv]
                    c = fr[1 + du:1 + du + nu, 1 + dv:1 + dv + nv]
                    shade[..., q] = np.where(a & b, 3, a.astype(int) + b + c)
            done = lay < 0
            for v in range(nv):
                for u in range(nu):
                    if done[u, v]:
                        continue
                    c = lay[u, v]
                    w = h = 1
                    t = shade[u, v] if ao else None
                    flat = not ao or (t == t[0]).all()
                    ok = lambda a, b: not done[a, b] and lay[a, b] == c and (not ao or (shade[a, b] == t).all())
                    if flat or (t[0] == t[1] and t[2] == t[3]):
                        while u + w < nu and w < span and ok(u + w, v):
                            w += 1
                    if flat or (w == 1 and t[0] == t[3] and t[1] == t[2]):
                        while v + h < nv and h < span and all(ok(u + i, v + h) for i in range(w)):
                            h += 1
                    done[u:u + w, v:v + h] = True
                    base = len(pos)
                    for q, (cu, cv) in enumerate(((u, v), (u + w, v), (u + w, v + h), (u, v + h))):
                        p = [0.0, 0.0, 0.0]
                        p[ua], p[va], p[ax] = cu, cv, k + side
                        pos.append([(p[i] + lo[i]) * s + off[i] for i in range(3)])
                        nrm.append(DIRS[d])
                        rgb_, code = pal[c]
                        m = 1.0 - ao * (t[q] / 3.0) if ao and code != GLOW else 1.0
                        col.append((rgb_[0] * m, rgb_[1] * m, rgb_[2] * m, code / 7.0))
                    flip = ao and int(t[0]) + int(t[2]) > int(t[1]) + int(t[3])
                    tri += [(base, base + 1, base + 3), (base + 1, base + 2, base + 3)] if flip else [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    pos = np.array(pos, np.float32).reshape(-1, 3)
    uv = np.array([extra(Vector(p)) for p in pos], np.float32).reshape(-1, 2) if extra else np.zeros((len(pos), 2), np.float32)
    return dict(pos=pos, nrm=np.array(nrm, np.float32).reshape(-1, 3), col=np.array(col, np.float32).reshape(-1, 4), uv=uv, tri=np.array(tri, np.int32).reshape(-1, 3))


def cubes(g, s, thin=0.34, ao=0.0, span=64, extra=None, odd=None):
    r = solid(g, s, thin, odd)
    if r is None:
        return dict(pos=np.zeros((0, 3), np.float32), nrm=np.zeros((0, 3), np.float32), col=np.zeros((0, 4), np.float32), uv=np.zeros((0, 2), np.float32), tri=np.zeros((0, 3), np.int32))
    return mesh(*r, s, ao, span, extra)


class Grid:
    """Cubes put by hand: boxes of cells with a colour. Cell (0, 0, 0) starts at the origin."""

    def __init__(self, s):
        self.s, self.c = s, {}

    def box(self, x0, x1, y0, y1, z0, z1, color, code=7):
        """Both ends are inside. color None clears."""
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    if color is None:
                        self.c.pop((x, y, z), None)
                    else:
                        self.c[(x, y, z)] = (color, code)
        return self

    def sym(self, x0, x1, *a, **k):
        """The same on both sides of x = 0 (cells -1 and 0 touch it)."""
        self.box(x0, x1, *a, **k)
        return self.box(-1 - x1, -1 - x0, *a, **k)

    def skin(self, where, color, code=7):
        for p, (c, k) in list(self.c.items()):
            if where(*p):
                self.c[p] = (color, code)
        return self

    def mesh(self, ao=0.0, span=64, extra=None, off=(0, 0, 0)):
        k = np.array(list(self.c))
        lo = k.min(0)
        full = np.zeros(k.max(0) - lo + 1, bool)
        face = np.full(full.shape + (6,), -1, np.int32)
        pal, look = [], {}
        for p in self.c:
            full[tuple(np.array(p) - lo)] = True
        for p, key in self.c.items():
            if key not in look:
                look[key] = len(pal)
                pal.append(key)
            for d in range(6):
                if tuple(np.array(p) + DIRS[d]) not in self.c:
                    face[tuple(np.array(p) - lo) + (d,)] = look[key]
        return mesh(full, lo, np.array(off, float), face, pal, self.s, ao, span, extra)
