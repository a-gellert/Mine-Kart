"""The ground made of blocks: columns of a square grid instead of a smooth relief.

BlockLand looks like tracklib.Land from outside: height(x, z) gives the top of the column, so everything that asks for the
ground stands on a block. tops() and sides() are the two meshes: tops take the light map seen from above, sides carry
their own baked light in the vertices.
"""
import numpy as np

import tracklib as T
from tracklib import Land, WALL, in_corridor, mesh_normals

B = 2.0          # a block, metres
TILE = 4.0       # 32 pixels of a texture = two blocks


class Snapped:
    """height(x, z) of one state of the relief: carve() of the tracks puts new ones over it."""

    def __init__(self, land, raw):
        self.land, self.raw, self.cache = land, raw, {}

    def __call__(self, x, z):
        x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
        i, k = np.floor(x / B).astype(int), np.floor(z / B).astype(int)
        key = i * 100003 + k
        new = [q for q in np.unique(key) if q not in self.cache]
        if new:
            first = {q: n for n, q in enumerate(key)}
            at = np.array([first[q] for q in new])
            h, _, _ = self.land.columns(i[at], k[at], self.raw)
            self.cache.update(zip(new, h))
        return np.array([self.cache[q] for q in key])


class BlockLand(Land):
    def __init__(self, ribbons, natural, blend=16.0, step=1.0, far=46.0):
        super().__init__(ribbons, natural, blend)
        self.step, self.far = step, far
        self.raw = super().height
        self.now = None

    @property
    def height(self):
        if self.now is None or self.now.raw is not self.raw:
            self.now = Snapped(self, self.raw)
        return self.now

    @height.setter
    def height(self, fn):
        self.raw = fn

    def road_under(self, x, z):
        """Height of the road surface above a point (inf where there is no road) for points of the corridor."""
        out = np.full(len(x), np.inf)
        for r in self.ribbons:
            ok = ~(r.bridge | r.gap)
            wl, wr = r.wl + r.sl + np.where(r.el == WALL, 1.1, 0), r.wr + r.sr + np.where(r.er == WALL, 1.1, 0)
            for a in range(0, len(x), 4000):
                b = slice(a, a + 4000)
                dx, dz = x[b][:, None] - r.x, z[b][:, None] - r.z
                j = (dx * dx + dz * dz).argmin(1)
                n = np.arange(len(j))
                u = dx[n, j] * r.rx[j] + dz[n, j] * r.rz[j]
                t = dx[n, j] * r.fx[j] + dz[n, j] * r.fz[j]
                hit = ok[j] & (u > -wl[j]) & (u < wr[j]) & (np.abs(t) < r.step * 1.5)
                out[b] = np.where(hit, np.minimum(out[b], r.height(j, u)), out[b])
        return out

    def columns(self, i, k, raw=None):
        """Tops of columns: height, is a part under the road, is all of it there."""
        raw = raw or self.raw
        x, z = (i + 0.5) * B, (k + 0.5) * B
        d, _ = self.edge(x, z)
        # far away the blocks are twice as big
        big = d > self.far
        x2, z2 = (np.floor(i / 2) * 2 + 1.0) * B, (np.floor(k / 2) * 2 + 1.0) * B
        h = raw(np.where(big, x2, x), np.where(big, z2, z))
        st = np.where(big, self.step * 2, np.where(d < 5.0, self.step / 2, self.step))
        h = np.where(d < 2.5, np.floor((h - 0.05) / st), np.round(h / st)) * st  # by the road never above its shoulder
        near = d < 4.0
        lim = np.full((len(x), 9), np.inf)
        if near.any():
            for n, (a, b) in enumerate(((0, 0), (-1, -1), (1, -1), (1, 1), (-1, 1), (-1, 0), (1, 0), (0, -1), (0, 1))):
                lim[near, n] = self.road_under(x[near] + a * B * 0.49, z[near] + b * B * 0.49)
        part = np.isfinite(lim).any(1)
        full = np.isfinite(lim).all(1)
        low = lim.min(1)
        h = np.where(part, np.floor((np.where(part, low, 0) - 0.06) / self.step * 2) * self.step / 2, h)
        return h, part, full

    def build(self, box, paint, levels=5):
        """All the columns of the box and their looks. paint(dict(pos, nrm)) -> rgba per column."""
        x0, z0, w = box
        self.i0, self.k0 = int(np.floor(x0 / B)), int(np.floor(z0 / B))
        n = int(np.ceil(w / B)) + 1
        gi, gk = np.meshgrid(np.arange(n) + self.i0, np.arange(n) + self.k0, indexing="ij")
        h, part, full = self.columns(gi.ravel(), gk.ravel())
        x, z = (gi.ravel() + 0.5) * B, (gk.ravel() + 0.5) * B
        s = self.raw(x, z).reshape(n, n)  # slopes come from the smooth relief
        gx, gz = np.gradient(s, B)
        nr = np.stack([-gx, np.ones_like(gx), -gz], -1).reshape(-1, 3)
        nr /= np.linalg.norm(nr, axis=1, keepdims=True)
        c = paint(dict(pos=np.stack([x, np.where(part, s.ravel(), h), z], 1), nrm=nr))
        self.h, self.part, self.full = h.reshape(n, n), part.reshape(n, n), full.reshape(n, n)
        c = c.astype(float)
        c[:, :3] = np.round(c[:, :3] * levels * 2) / (levels * 2)
        c[:, 3] = (c[:, 3] > 0.5)
        self.c = c.reshape(n, n, 4)
        _, ident = np.unique(np.round(c * 1000).astype(int), axis=0, return_inverse=True)
        self.ident = ident.reshape(n, n)
        self.n = n

    def look(self, x, z):
        i, k = np.clip(np.floor(x / B).astype(int) - self.i0, 0, self.n - 1), np.clip(np.floor(z / B).astype(int) - self.k0, 0, self.n - 1)
        return self.c[i, k]

    def tops(self, hide_below=-1e9, span=8):
        n, h, idn = self.n, self.h, self.ident
        done = self.full | (h < hide_below)
        pos, col = [], []
        for i in range(n):
            k = 0
            while k < n:
                if done[i, k]:
                    k += 1
                    continue
                a, q = h[i, k], idn[i, k]
                e = k + 1
                while e < n and e - k < span and not done[i, e] and h[i, e] == a and idn[i, e] == q:
                    e += 1
                f = i + 1
                while f < n and f - i < span and not done[f, k:e].any() and (h[f, k:e] == a).all() and (idn[f, k:e] == q).all():
                    f += 1
                done[i:f, k:e] = True
                pos.append(((i, k), (f, k), (f, e), (i, e), a))
                col.append(self.c[i, k])
                k = e
        q = np.array([[(c[0] + self.i0, p[4] / B, c[1] + self.k0) for c in p[:4]] for p in pos], float).reshape(-1, 3) * B
        c = np.repeat(np.array(col), 4, 0)
        base = np.arange(len(pos))[:, None] * 4
        tri = np.concatenate([base + np.array((0, 2, 1)), base + np.array((0, 3, 2))], 1).reshape(-1, 3)
        return dict(pos=q.astype(np.float32), uv=(q[:, (0, 2)] / TILE).astype(np.float32), col=c.astype(np.float32), tri=tri.astype(np.int32),
                    nrm=np.tile(np.array([0, 1, 0], np.float32), (len(q), 1)))

    def sides(self, span=4, floor=None):
        """Walls between columns of different height. uv: along the wall, blocks down from the top."""
        P, U, C, N = [], [], [], []
        n = self.n

        def quad(p, u, c, nr):
            P.extend(p)
            U.extend(u)
            C.extend([c] * 4)
            N.extend([nr] * 4)
        for ax, sg in ((0, 1), (0, -1), (1, 1), (1, -1)):
            nb = np.roll(self.h, -sg, ax)
            fn = np.roll(self.full, -sg, ax)
            on = (self.h > nb + 1e-6) & ~(self.full & fn)
            if ax == 0:
                on[-1 if sg > 0 else 0, :] = False
            else:
                on[:, -1 if sg > 0 else 0] = False
            if floor is not None:
                nb = np.maximum(nb, floor)
                on &= self.h > nb + 1e-6
            nr = [0.0, 0.0, 0.0]
            nr[0 if ax == 0 else 2] = float(sg)
            for a in range(n):
                k = 0
                line = (lambda m: m[a, :]) if ax == 0 else (lambda m: m[:, a])
                o, h, l, q = line(on), line(self.h), line(nb), line(self.ident)
                while k < n:
                    if not o[k]:
                        k += 1
                        continue
                    e = k + 1
                    while e < n and e - k < span and o[e] and h[e] == h[k] and l[e] == l[k] and q[e] == q[k]:
                        e += 1
                    c = self.c[a, k] if ax == 0 else self.c[k, a]
                    y1, y0 = h[k], l[k]
                    cuts = [y1, y0] if y1 - y0 <= B + 0.01 else [y1, max(y0 + B, y1 - B * 4), y0] if y1 - y0 < B * 5 else [y1, y1 - B * 3, y0 + B, y0]
                    pl = ((a + (1 if sg > 0 else 0)) + (self.i0 if ax == 0 else self.k0)) * B
                    t0, t1 = (k + (self.k0 if ax == 0 else self.i0)) * B, (e + (self.k0 if ax == 0 else self.i0)) * B
                    for ya, yb in zip(cuts, cuts[1:]):
                        if ax == 0:
                            p = [(pl, yb, t0), (pl, yb, t1), (pl, ya, t1), (pl, ya, t0)]
                        else:
                            p = [(t0, yb, pl), (t1, yb, pl), (t1, ya, pl), (t0, ya, pl)]
                        u = [(t0 / TILE, (y1 - yb) / B), (t1 / TILE, (y1 - yb) / B), (t1 / TILE, (y1 - ya) / B), (t0 / TILE, (y1 - ya) / B)]
                        if (ax == 0) == (sg > 0):
                            p, u = p[::-1], u[::-1]
                        quad(p, u, c, nr)
                    k = e
        return pack(P, U, C, N)

    def curtain(self, depth=5.0, ledge=1.0):
        """What is seen under the edge of the road: a ledge for the fences goes with the road, the wall below is here."""
        P, U, C, N = [], [], [], []
        for r in self.ribbons:
            ok = ~(r.bridge | r.gap)
            for side in (-1, 1):
                e = r.el if side < 0 else r.er
                w = (r.wl + r.sl if side < 0 else r.wr + r.sr) + np.where(e == WALL, ledge, 0)
                x, z = r.x + r.rx * side * w, r.z + r.rz * side * w
                y = r.height(np.arange(r.n), side * w)
                k = self.look(x, z)
                m = r.n if r.closed else r.n - 1
                s = np.arange(r.n + 1) * r.step / TILE
                for i in range(0, m):
                    j = (i + 1) % r.n
                    if not (ok[i] and ok[j]):
                        continue
                    p = [(x[i], y[i] - depth, z[i]), (x[j], y[j] - depth, z[j]), (x[j], y[j], z[j]), (x[i], y[i], z[i])]
                    u = [(s[i], depth / B), (s[i + 1], depth / B), (s[i + 1], 0), (s[i], 0)]
                    if side > 0:
                        p, u = p[::-1], u[::-1]
                    P.extend(p)
                    U.extend(u)
                    C.extend([k[i]] * 4)
                    N.extend([(r.rx[i] * side, 0.0, r.rz[i] * side)] * 4)
        return pack(P, U, C, N)


def box_of(x0, z0, w):
    """A square that starts and ends on the grid of the big blocks."""
    x0, z0 = np.floor(x0 / B / 2) * B * 2, np.floor(z0 / B / 2) * B * 2
    return float(x0), float(z0), float(np.ceil(w / B / 2) * B * 2)


def cell_for(size):
    """Size of the cubes for a thing of this height or width, metres."""
    for lim, s in ((1.3, 0.125), (5.5, 0.25), (17, 0.5), (45, 1.0), (90, 2.0), (180, 4.0)):
        if size <= lim:
            return s
    return 8.0


def pack(P, U, C, N):
    m = len(P) // 4
    base = np.arange(m)[:, None] * 4
    tri = np.concatenate([base + np.array((0, 1, 2)), base + np.array((0, 2, 3))], 1).reshape(-1, 3)
    pos, nrm = np.array(P, np.float32).reshape(-1, 3), np.array(N, np.float32).reshape(-1, 3)
    if m:  # every face looks where its normal looks
        a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
        bad = (np.cross(b - a, c - a) * nrm[tri[:, 0]]).sum(1) < 0
        tri[bad] = tri[bad][:, ::-1]
    return dict(pos=pos, uv=np.array(U, np.float32).reshape(-1, 2), col=np.array(C, np.float32).reshape(-1, 4), nrm=nrm, tri=tri.astype(np.int32))


def joined(*parts):
    parts = [p for p in parts if len(p["pos"])]
    out = {q: np.concatenate([p[q] for p in parts]) for q in ("pos", "uv", "col", "nrm")}
    base, tri = 0, []
    for p in parts:
        tri.append(p["tri"] + base)
        base += len(p["pos"])
    out["tri"] = np.concatenate(tri)
    return out
