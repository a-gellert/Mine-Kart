"""Builds one track: blender -b --factory-startup --python tools/kart/blender/build_track.py -- <id> [--draft] [--plan] [--map=2048]

--plan   only the map of the road from above (art is not touched): <scratch>/plan_<id>.png
--draft  few samples, to look at the result fast
Result: art/tracks/<id>/*.glb, depth.png, art/light/<id>.jpg and src/data/gen/track_<id>.lua. The descriptions are in tracks/<id>.py.
"""
import importlib
import os
import random
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import props as PR  # noqa: E402
import tracklib as T  # noqa: E402
import blocks as BL  # noqa: E402
import vox  # noqa: E402
from geo import *  # noqa: E402,F403
from tracklib import *  # noqa: E402,F403


# size of the cubes by the name of a thing, where its measures do not tell
CELLS = {"cable": 0, "fan": 0.25, "umb": 0.25, "lng": 0.25, "tuft": 0.25, "rope": 0.125, "rail": 0.25, "bump": 0.25, "chev": 0.25, "pen": 0.25, "ball": 0.25, "surf": 0.25, "crate": 0.25,
         "gate": 0.5, "shark": 0.75, "isl": 4.0, "volc": 8.0, "cloud": 6.0, "bal": 1.0, "boat": 0.5}


class Builder:
    def __init__(self, tid, theme):
        self.id, self.t = tid, theme
        self.batch, self.marks, self.pads = Batch(), Batch(), []
        self.far = Batch()
        self.cache, self.cell, self.spots, self.count = {}, {}, [], {}
        self.rnd = random.Random(theme.get("seed", 1))
        self.nz = Noise2(theme.get("seed", 1))
        self.branches = []
        self.ramps, self.boost, self.coins, self.boxes, self.movers, self.jumps = [], [], [], [], [], []
        self.glides = []
        self.snap = False  # wild things stand straight on the grid

    # ------------------------------------------------------------ placing
    def proto(self, name, make, sharp=80, extra=None, scale=1.0):
        """Everything is made of cubes. The size of a cube: THEME["cells"][name], or by the size of the thing; 0 = as it is."""
        key = name if scale == 1.0 else "%s@%.2f" % (name, scale)
        if key not in self.cache:
            g = make()
            cubic = getattr(g, "cubic", False)
            if not cubic:
                g = g.oriented(name)
            if scale != 1.0:
                g.scale(scale)
            cells = self.t.get("cells", {})
            base = name.rstrip("0123456789.-")
            s = cells.get(name, cells.get(base, CELLS.get(name, CELLS.get(base))))
            if cubic:
                s = 0
            elif s is None:
                p = np.array([tuple(v) for v in g.v])
                s = BL.cell_for((p.max(0) - p.min(0)).max())
            a = self.cache[key] = vox.cubes(g, s, extra=extra) if s else arrays(g, 40, extra=extra)
            if s and not name.startswith("cloud"):  # nobody looks from below at what is low
                t = a["tri"]
                a["tri"] = t[~((a["nrm"][t[:, 0], 1] < -0.5) & (a["pos"][t[:, 0], 1] < 2.2))]
            self.cell[key] = s
        return self.cache[key]

    def put(self, name, make, x, z, y=None, yaw=0.0, scale=1.0, tint=None, sharp=80, extra=None, far=False, pitch=0, roll=0, sink=0.0, r=None):
        """Places a copy; y None = on the ground."""
        if y is None:
            y = float(self.land.height(x, z)[0]) - sink
        q = 1.0
        if not isinstance(scale, (tuple, list)):
            q, scale = max(0.25, round(scale * 4) / 4), 1.0  # the cubes keep their size, the thing gets more of them
        if self.snap or far:
            yaw = round(yaw / 90.0) * 90.0
            x, z = round(x * 2) / 2, round(z * 2) / 2
        a = self.proto(name, make, sharp, extra, q)
        key = name if q == 1.0 else "%s@%.2f" % (name, q)
        self.count[key] = self.count.get(key, 0) + 1
        (self.far if far else self.batch).add(a, mat(x, y, z, yaw, scale, pitch, roll), tint)
        if r:
            self.spots.append((x, z, r))
        return y

    def free(self, x, z, r):
        return all((x - a) ** 2 + (z - b) ** 2 > (r + c) ** 2 for a, b, c in self.spots)

    def scatter(self, n, r, fn, lo=1.5, hi=60, ymin=0.8, ymax=99, where=None, tries=40):
        """fn(x, z, y, distance to the road edge) at n random free places."""
        x0, z0, w = self.box
        done = 0
        N = n * tries
        X, Z = np.array([self.rnd.random() for _ in range(N)]) * w + x0, np.array([self.rnd.random() for _ in range(N)]) * w + z0
        D, _ = self.land.edge(X, Z)
        ok = (D > lo + r * 0.6) & (D < hi) & ~in_corridor(self.all, X, Z, r * 0.7)
        X, Z, D = X[ok], Z[ok], D[ok]
        Y = self.land.height(X, Z)
        for x, z, y, d in zip(X, Z, Y, D):
            if done >= n:
                break
            if not ymin <= y <= ymax or not self.free(x, z, r) or self.on_bridge(x, z, r) or (where and not where(x, z, y, d)):
                continue
            self.spots.append((x, z, r))
            self.snap = True
            fn(float(x), float(z), float(y), float(d))
            self.snap = False
            done += 1
        return done

    def shade_row(self, sun, step, fn, r=2.0, off=1.2, rb=0, chance=0.8):
        """Tall things on the sunny side of the road, so that their shadows lie across it. fn(x, z, y, d)"""
        q = self.all[rb]
        s = step * 0.5
        while s < q.length:
            i = q.i(s)
            side = 1 if q.rx[i] * sun[0] + q.rz[i] * sun[2] > 0 else -1
            u = side * (q.w[i] + (q.sl[i] if side < 0 else q.sr[i]) + r * 0.5 + off + self.rnd.uniform(0, 1.6))
            x, y, z, _ = q.point(s, u)
            if not (q.bridge[i] or q.gap[i]) and self.rnd.random() < chance and self.free(x, z, r) and not in_corridor(self.all, np.array([x]), np.array([z]), r * 0.4)[0]:
                self.spots.append((x, z, r))
                self.snap = True
                fn(float(x), float(z), float(self.land.height(x, z)[0]), off)
                self.snap = False
            s += step * self.rnd.uniform(0.75, 1.25)

    def on_bridge(self, x, z, r):
        for q in self.all:
            i = ((q.x - x) ** 2 + (q.z - z) ** 2).argmin()
            if (q.bridge[i] or q.gap[i]) and (q.x[i] - x) ** 2 + (q.z[i] - z) ** 2 < (q.w[i] + 1.5 + r) ** 2:
                return True
        return False

    def along(self, rb, s0, s1, side, L, name, make, off=0.35, turn=0.0, sharp=80, y=None, extra=None, tint=None):
        """Copies of a piece of length L along the outer edge of the shoulder, following the bends."""
        if s1 < s0:
            s1 += rb.length
        n = max(1, int(round((s1 - s0) / L)))
        for k in range(n):
            a, b = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n
            m = (a + b) / 2
            i = rb.i(m)
            u = -(rb.wl[i] + rb.sl[i] + off) if side < 0 else rb.wr[i] + rb.sr[i] + off
            ia, ib = rb.i(a), rb.i(b)
            ua = -(rb.wl[ia] + rb.sl[ia] + off) if side < 0 else rb.wr[ia] + rb.sr[ia] + off
            ub = -(rb.wl[ib] + rb.sl[ib] + off) if side < 0 else rb.wr[ib] + rb.sr[ib] + off
            p, q = rb.point(a % rb.length, ua), rb.point(b % rb.length, ub)
            d = math.hypot(q[0] - p[0], q[2] - p[2])
            yaw = math.degrees(math.atan2(q[0] - p[0], q[2] - p[2]))
            pitch = -math.degrees(math.atan2(q[1] - p[1], d))
            c = [(p[j] + q[j]) / 2 for j in range(3)]
            arr = self.proto(name, make, sharp, extra)
            self.count[name] = self.count.get(name, 0) + 1
            self.batch.add(arr, mat(c[0], (c[1] if y is None else y), c[2], yaw + turn + (180 if side < 0 else 0), (1, 1, d / L * 1.02), pitch if side > 0 else -pitch), tint)

    # -------------------------------------------------------------- sim things
    def coin_row(self, s, u=0.0, n=5, gap=3.2, du=0.0, rb=0):
        for k in range(n):
            self.coins.append((rb, s + k * gap, u + du * k))

    def box_row(self, s, us=(-5, -2.5, 0, 2.5, 5), rb=0):
        for u in us:
            self.boxes.append((rb, s, u))

    def ramp(self, s, L, h, u0, u1, rb=0, c1=None, c2=None, kind=1):
        """Wedge on the road. kind 2 = opens the glider."""
        r = self.all[rb]
        self.ramps.append((rb, s, s + L, u0, u1, h, kind))
        c1, c2 = c1 or PR.ORANGE, c2 or PR.WHITE_
        dark = tuple(c * 0.62 for c in c1)
        lift = lambda t: h * t ** 1.15 + 0.03

        def at(t, u, dy=0.0):
            x, y, z, _ = r.point((s + L * t) % r.length, u)
            return V(x, y + lift(t) + dy, z)
        g = Geo()
        # chevrons that point at the take-off: rows of the grid are bent into a V, three tones in turn
        m, skew, step = 12, (u1 - u0) * 0.30 / L, 1.05 / L
        rows, k = [], 0
        while True:
            row = [clamp(k * step - abs(j / m * 2 - 1) * skew) for j in range(m + 1)]
            rows.append(row)
            if min(row) >= 1:
                break
            k += 1
        for row in rows:
            g.v += [at(t, lerp(u0, u1, j / m)) for j, t in enumerate(row)]
        for k in range(len(rows) - 1):
            c = (c2, c1, c1, dark)[k % 4]
            for j in range(m):
                q = [(k, j), (k, j + 1), (k + 1, j + 1), (k + 1, j)]
                if rows[k][j] == rows[k + 1][j] and rows[k][j + 1] == rows[k + 1][j + 1]:
                    continue
                g.f.append((tuple(a_ * (m + 1) + b_ for a_, b_ in q), c, MATTE))
        n = 8
        for side, u in ((0, u0), (1, u1)):  # cheeks
            o = len(g.v)
            for k in range(n + 1):
                p = at(k / n, u)
                g.v += [p, V(p.x, p.y - lift(k / n) - 0.5, p.z)]
            for k in range(n):
                q = (o + k * 2, o + k * 2 + 2, o + k * 2 + 3, o + k * 2 + 1)
                g.f.append((q if side else tuple(reversed(q)), dark, MATTE))
        o = len(g.v)
        for j in range(m + 1):  # the wall under the edge
            p = at(1.0, lerp(u0, u1, j / m))
            g.v += [p, V(p.x, p.y - h - 0.5, p.z)]
        for j in range(m):
            q = (o + j * 2, o + j * 2 + 2, o + j * 2 + 3, o + j * 2 + 1)
            g.f.append((q, c1 if j % 2 else c2, MATTE))
        # a square border with lamps along the sides, a bar over the edge
        def beam(pts, w, h_, c, code=MATTE):
            """pts: pairs (left, right) of the lower corners."""
            o = len(g.v)
            for a, b_ in pts:
                g.v += [a, b_, V(b_.x, b_.y + h_, b_.z), V(a.x, a.y + h_, a.z)]
            for k in range(len(pts) - 1):
                q = o + k * 4
                for a, b_ in ((3, 2), (2, 1), (0, 3)):
                    g.f.append(((q + a, q + b_, q + b_ + 4, q + a + 4), c, code))
            g.f.append(((o, o + 1, o + 2, o + 3), c, code))
            q = o + len(pts) * 4 - 4
            g.f.append(((q + 1, q, q + 3, q + 2), c, code))
        for sg, u in ((1, u0), (-1, u1)):
            a, b_ = sorted((u, u + sg * 0.4))
            beam([(at(t / 6, a, -0.05), at(t / 6, b_, -0.05)) for t in range(7)], 0.4, 0.35, c2)
            for q in range(1, 6):
                t = q / 5.2
                d = 0.13 / L
                beam([(at(t - d, u + sg * 0.2 - 0.13, 0.3), at(t - d, u + sg * 0.2 + 0.13, 0.3)), (at(t + d, u + sg * 0.2 - 0.13, 0.3), at(t + d, u + sg * 0.2 + 0.13, 0.3))], 0.26, 0.22, rgb("fff3b0"), GLOW)
        beam([(at(1.0 - 0.3 / L, u0 + 0.4, 0.0), at(1.0 - 0.3 / L, u1 - 0.4, 0.0)), (at(1.0, u0 + 0.4, 0.0), at(1.0, u1 - 0.4, 0.0))], 0.3, 0.12, PR.YEL, GLOW if kind == 2 else MATTE)
        self.batch.add(arrays(g, 30))

    def pad(self, s, u=0.0, w=3.4, L=5.0, rb=0, lift=0.06):
        r = self.all[rb]
        self.boost.append((rb, s, u, w, L))
        n = 5
        pos, uv = [], []
        extra = 0.0
        for k in range(n + 1):
            for j in (0, 1):
                x, y, z, _ = r.point((s + L * k / n) % r.length, u + (j - 0.5) * w)
                pos.append((x, y + lift + extra, z))
                uv.append((j, k / n * L / w))
        tri = []
        for k in range(n):
            a = k * 2
            tri += [(a, a + 1, a + 3), (a, a + 3, a + 2)]
        self.pads.append(dict(pos=np.array(pos, np.float32), uv=np.array(uv, np.float32), nrm=np.tile(np.array([0, 1, 0], np.float32), (len(pos), 1)),
                              col=np.ones((len(pos), 4), np.float32), tri=np.array(tri, np.int32)))

    # -------------------------------------------------------------- painted on the road
    def line(self, rb, s0, s1, u, w, color, dash=None, lift=0.025):
        """A painted line; u: a number or fn(i)."""
        idx = rb.span(s0, s1)
        fu = u if callable(u) else (lambda i: u)
        a = strip(rb, lambda i: (fu(i) - w / 2, fu(i) + w / 2), idx, lift=lift, close=False)
        a["col"][:, :3] = color
        a["col"][:, 3] = 0
        if dash:
            on, off = dash
            seg = np.arange(len(idx) - 1)
            keep = np.repeat((seg % (on + off)) < on, 2)
            a["tri"] = a["tri"][keep]
        self.marks.add(a)

    def curb(self, rb, s0, s1, side, c1, c2, w=1.0, h=0.10, n=1):
        """Striped kerb on the edge of the road."""
        idx = rb.span(s0, s1)
        m = len(idx)
        for k in range(m - 1):
            pair = [idx[k], idx[k + 1]]
            col = c1 if (k // n) % 2 == 0 else c2
            e = lambda i: -rb.wl[i] if side < 0 else rb.wr[i]
            us = lambda i: (e(i) - w * 0.62, e(i) - w * 0.42, e(i) + w * 0.30, e(i) + w * 0.5)
            a = strip(rb, us, pair, close=False)
            q = a["pos"].reshape(2, 4, 3)
            q[:, 1, 1] += h
            q[:, 2, 1] += h
            q[:, (0, 3), 1] -= 0.02
            a["pos"] = q.reshape(-1, 3)
            a["col"][:, :3] = col
            a["col"][:, 3] = 0
            self.marks.add(a)

    def auto_curbs(self, rb, c1, c2, limit=1 / 62.0, w=1.1):
        k = wrap_smooth(rb.curv, 4)
        for side, on in ((-1, k > limit), (1, k < -limit)):
            on = on & ~rb.bridge & ~rb.gap
            self._runs(rb, on, lambda a, b, s=side: self.curb(rb, a - 6, b + 6, s, c1, c2, w))
            self._runs(rb, on, lambda a, b, s=-side: self.curb(rb, (a + b) / 2, b + 16, s, c1, c2, w))

    def _runs(self, rb, on, fn):
        if on.all() or not on.any():
            return
        st = int(np.argmin(on))
        i = 0
        while i < rb.n:
            j = (st + i) % rb.n
            if on[j]:
                k = i
                while on[(st + k) % rb.n] and k < rb.n:
                    k += 1
                if k - i >= 4:
                    fn((st + i) * rb.step, (st + k) * rb.step)
                i = k
            i += 1

    def start_line(self, rb, s=0.0):
        n = 16
        for row in range(3):
            for j in range(n):
                w = (rb.wl[0] + rb.wr[0]) / n
                u0 = -rb.wl[0] + j * w
                i = rb.i(s)
                p = [rb.point((s + a) % rb.length, u) for a, u in ((row * 0.8, u0), (row * 0.8, u0 + w), (row * 0.8 + 0.8, u0 + w), (row * 0.8 + 0.8, u0))]
                g = Geo()
                g.v = [V(q[0], q[1] + 0.025, q[2]) for q in p]
                g.f = [((0, 1, 2, 3), (0.98, 0.98, 0.98) if (row + j) % 2 else (0.10, 0.11, 0.14), GLOW)]
                self.marks.add(arrays(g))

    # ------------------------------------------------------------------ bridges
    def deck(self, rb, s0, s1, post=None, rail=None, L=4.0, depth=0.5, color=PR.WOODD):
        """Sides and supports of a bridge; the road surface itself is a part of the road mesh."""
        idx = rb.span(s0, s1)
        for side in (-1, 1):
            u = lambda i: (rb.wr[i] + rb.sr[i]) if side > 0 else -(rb.wl[i] + rb.sl[i])
            g = Geo()
            for i in idx:
                x, z = rb.x[i] + rb.rx[i] * u(i), rb.z[i] + rb.rz[i] * u(i)
                y = float(rb.height(np.array([i]), np.array([u(i)]))[0])
                g.v += [V(x, y + 0.04, z), V(x, y - depth, z)]
            for k in range(len(idx) - 1):
                q = (k * 2, k * 2 + 1, k * 2 + 3, k * 2 + 2)
                g.f.append((q if side < 0 else tuple(reversed(q)), color, MATTE))
            self.batch.add(arrays(g, 30))
        under = strip(rb, lambda i: (-(rb.wl[i] + rb.sl[i]), rb.wr[i] + rb.sr[i]), idx, lift=-depth, close=False)
        under["tri"] = under["tri"][:, ::-1]
        under["nrm"] = -under["nrm"]
        under["col"][:, :3] = tuple(c * 0.8 for c in color)
        self.batch.add(under)
        if post:
            d = 0.0
            tot = (len(idx) - 1) * rb.step
            while d <= tot:
                for side in (-1, 1):
                    i = idx[min(int(round(d / rb.step)), len(idx) - 1)]
                    u = (rb.wr[i] + rb.sr[i] - 0.1) if side > 0 else -(rb.wl[i] + rb.sl[i] - 0.1)
                    x, y, z, yaw = rb.point((s0 + d) % rb.length, u)
                    self.batch.add(self.proto("post", post), mat(x, y - 0.1, z, yaw))
                d += L * 2
        if rail:
            for side in (-1, 1):
                self.along(rb, s0, s1, side, L, "rail", rail, off=-0.1)


# ================================================================================ BUILD
def build(tid, draft=False, plan=None, size=2048, stats=False):
    t0 = time.time()
    mod = importlib.import_module("tracks." + tid)
    th = mod.THEME
    sc = reset(**th["light"])
    b = Builder(tid, th)
    rb = Ribbon(mod.POINTS, True, th.get("scale", 1.0), th.get("shoulder", 5.0), th.get("bank", 1.0), rmin=th.get("rmin", 0))
    b.r, b.all = rb, [rb]
    mod.shape(b)
    x0, x1, z0, z1 = rb.x.min(), rb.x.max(), rb.z.min(), rb.z.max()
    w = max(x1 - x0, z1 - z0) + 2 * th.get("margin", 62)
    b.box = BL.box_of((x0 + x1) / 2 - w / 2, (z0 + z1) / 2 - w / 2, w)
    w = b.box[2]
    k = int(np.abs(rb.curv).argmax())
    print("track %s: %.0f m, box %.0f m, tightest radius %.0f m at x %.0f z %.0f" % (tid, rb.length, w, 1 / abs(rb.curv[k]), rb.x[k], rb.z[k]), flush=True)
    if plan:
        return draw_plan(b, plan)
    b.land = BL.BlockLand(b.all, lambda x, z, d, ins: mod.relief(b, x, z, d, ins), th.get("blend", 16), th.get("block", 1.0))
    mod.decorate(b)

    # ---- ground meshes
    ground = []  # name, arrays, texture a, texture b
    tex = th["tex"]
    wy = th["water"]["y"] if th.get("water") else -1e9
    b.land.build(b.box, lambda a: mod.paint_land(b, a))
    ground.append(("land", b.land.tops(wy - 4.5), tex["land"], tex["side"]))
    walls = BL.joined(b.land.sides(floor=wy - 4.5), b.land.curtain())
    roads = {}
    for k, r in enumerate(b.all):
        def us(i, r=r):
            wl, wr, sl, sr = r.wl[i], r.wr[i], r.sl[i], r.sr[i]
            return (-wl - sl, -wl - sl * 0.45, -wl - min(0.9, sl * 0.3), -wl, -wl + 1.0, -wl * 0.5, 0, wr * 0.5, wr - 1.0, wr, wr + min(0.9, sr * 0.3), wr + sr * 0.45, wr + sr)
        idx = list(range(r.n))
        a = strip(r, us, idx, BL.TILE)
        m = 13
        a = fix_winding(a)
        fade = np.array([1, 1, 0.9, 0.56, 0.12, 0, 0, 0, 0.12, 0.56, 0.9, 1, 1])
        n = len(a["pos"]) // m
        al = np.tile(fade, n) + b.nz(a["pos"][:, 0], a["pos"][:, 2], 5.0, 2) * 0.35 * (np.tile(fade, n) > 0.05) * (np.tile(fade, n) < 0.95)
        seq = np.arange(n) % r.n
        firm = np.repeat(r.bridge[seq] | r.tunnel[seq], m)
        al = np.where(firm, 0, al)
        a["col"][:, 3] = np.clip(al, 0, 1)
        tint = 1.0 - 0.10 * sm(-0.2, 0.9, b.nz(a["pos"][:, 0] + 50, a["pos"][:, 2], 17.0, 2))
        track = np.tile(np.array([1, 1, 1, 1, 1, 0.93, 1.0, 0.93, 1, 1, 1, 1, 1]), n)  # darker where everybody drives
        a["col"][:, :3] = (tint * track)[:, None] * np.array(th.get("road_tint", (1, 1, 1)))
        seg = (a["tri"].min(1) // m) % r.n
        gone = r.gap[seg] | r.gap[(seg + 1) % r.n] if r.closed else r.gap[seg]
        kinds = np.where(gone, -1, r.surf[seg])
        for kind, piece in split_by(a, kinds):
            if kind >= 0:
                roads.setdefault(kind, Batch()).add(piece)
    for kind, bt in sorted(roads.items()):
        ground.append(("road%d" % kind, bt.merged(), th["surfaces"][kind], tex["side"]))
    if b.marks.parts:
        ground.append(("marks", b.marks.merged(), "white", tex["side"]))
    objs = [to_object(n, a, ground_material((0.95,) * 3 if ta == "white" else mean_color(ta), mean_color(tb))) for n, a, ta, tb in ground]
    if th.get("water"):
        wt = th["water"]
        pl = dict(pos=np.array([(-900, wt["y"], -900), (900, wt["y"], -900), (900, wt["y"], 900), (-900, wt["y"], 900)], np.float32), tri=np.array([(0, 2, 1), (0, 3, 2)]),
                  nrm=np.tile(np.array([0, 1, 0], np.float32), (4, 1)), col=np.tile(np.array([*wt["color"], 1.0], np.float32), (4, 1)))
        if wt.get("glow"):  # lava: the plane itself lights the scene
            pl["col"][:, 3] = 0.0
        wob = to_object("water", pl, prop_material(th.get("glow", 3.0)) if wt.get("glow") else prop_material())
        wob.visible_camera = False
        wob.visible_shadow = False
    wm = ground_material(mean_color(tex["below"], "d_"), mean_color(tex["below"], "d_"))
    wo = to_object("walls", dict(walls), wm)
    pm = prop_material(th.get("glow", 3.0))
    near = b.batch.merged()
    po = to_object("props", near, pm)
    fo = to_object("far", b.far.merged(), pm) if b.far.parts else None
    print("  walls: %d verts, land: %d verts" % (len(walls["pos"]), len(ground[0][1]["pos"])), flush=True)
    print("  %d ground tris, %d props verts / %d tris, %d far verts, %.0f s" % (sum(len(a["tri"]) for _, a, _, _ in ground), len(near["pos"]), len(near["tri"]), len(b.far.merged()["pos"]) if b.far.parts else 0, time.time() - t0), flush=True)

    top = sorted(((len(b.cache[k]["pos"]) * n, k, len(b.cache[k]["pos"]), n) for k, n in b.count.items()), reverse=True)[:24]
    print("  heaviest: " + ", ".join("%s(%g) %dx%d=%dk" % (k, b.cell.get(k, 0), v, n, t / 1000) for t, k, v, n in top), flush=True)
    if stats:
        return b
    # ---- light
    size = 1024 if draft else size
    light = render_light(sc, b.box, size, 12 if draft else 48, [po, wo] + ([fo] if fo else []))
    print("  light map %.0f s" % (time.time() - t0), flush=True)
    ex = th.get("exposure", 1.0)
    enc = np.power(np.clip(light * ex / 4.0, 0, 1), 1 / 2.2)  # the shader multiplies by 4^(1/2.2) = 1.878
    out = os.path.join(ART, "tracks", tid)
    os.makedirs(out, exist_ok=True)
    os.makedirs(os.path.join(ART, "light"), exist_ok=True)
    png = os.path.join(bpy.app.tempdir, "light.png")
    write_png(png, (enc * 255 + 0.5).astype(np.uint8))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", "-pix_fmt", "yuvj420p", os.path.join(ART, "light", tid + ".jpg")], check=True)
    lit = bake_vertices(sc, wo, 24 if draft else 128, light=True)
    enc = np.power(np.clip(lit * ex / 4.0, 0, 1), 1 / 2.2)
    walls["col"][:, :3] = np.clip(walls["col"][:, :3] * enc, 0, 1)
    chunks = []
    for ob, arr, name in ((po, near, "p"), (fo, b.far.merged() if fo else None, "far")):
        if ob is None:
            continue
        lit = bake_vertices(sc, ob, 24 if draft else 160)
        col = tone(lit, ex, th.get("sat", 1.10))
        glow = arr["col"][:, 3] < 0.05
        col[glow] = arr["col"][glow, :3]
        a = dict(pos=arr["pos"], uv=arr["uv"], tri=arr["tri"], col=np.concatenate([col, arr["col"][:, 3:]], 1).astype(np.float32))
        a["col"][:, 3] = np.where(glow, 0.0, 1.0)
        n0 = len(a["pos"])
        a = weld(a)
        print("  %s: %d -> %d verts" % (name, n0, len(a["pos"])), flush=True)
        if name == "far":
            chunks.append(("far", a))
        else:
            c = a["pos"][a["tri"]].mean(1)
            cell = 85.0
            key = np.floor((c[:, 0] - b.box[0]) / cell).astype(int) * 100 + np.floor((c[:, 2] - b.box[1]) / cell).astype(int)
            chunks += [("p%d" % k, p) for k, p in split_by(a, key)]
    print("  props light %.0f s" % (time.time() - t0), flush=True)

    # ---- files
    ground.append(("walls", walls, None, None))
    for n, a, ta, tb in ground:
        if n in ("land", "walls"):
            c = a["pos"][a["tri"]].mean(1)
            key = (c[:, 0] > b.box[0] + b.box[2] / 2).astype(int) + 2 * (c[:, 2] > b.box[1] + b.box[2] / 2).astype(int)
            parts = [("%s%d" % (n, k), pack(p, 1 / 64) if n == "walls" else p) for k, p in split_by(a, key)]
        elif len(a["tri"]) > 1500:
            c = a["pos"][a["tri"]].mean(1)
            key = np.floor((c[:, 0] - b.box[0]) / 130).astype(int) * 10 + np.floor((c[:, 2] - b.box[1]) / 130).astype(int)
            parts = [("%s_%d" % (n, k), p) for k, p in split_by(a, key)]
        else:
            parts = [(n, a)]
        write_glb(os.path.join(out, n + ".glb"), [(k, dict(pos=p["pos"], uv=p["uv"], col=p["col"], tri=p["tri"])) for k, p in parts])
    write_glb(os.path.join(out, "props.glb"), [(k, pack(p, 1 / 16 if k == "far" else 1 / 64)) for k, p in chunks], step=1 / 64)
    if b.pads:
        bt = Batch()
        bt.parts = b.pads
        p = bt.merged()
        write_glb(os.path.join(out, "pads.glb"), [("pads", dict(pos=p["pos"], uv=p["uv"], tri=p["tri"]))])
    if th.get("water"):
        n = int(w / BL.B)  # a point of the map is a block
        h = b.land.h[:n, :n].T
        h = np.where(b.land.full[:n, :n].T, np.maximum(h, wy + 1.0), h) - wy
        write_png(os.path.join(out, "depth.png"), (np.clip(h / 12.0 + 0.75, 0, 1) * 255).astype(np.uint8))
    write_lua(b, th, light, ex, tuple(n for n, _, _, _ in ground if n != "walls"))
    write_defold(b, th, ground)
    print("done %s %.0f s, light mean %s" % (tid, time.time() - t0, np.round(light.reshape(-1, 3).mean(0), 2)), flush=True)
    return b


def write_lua(b, th, light, ex, names):
    r = b.r
    line = racing_line(r)
    b.line = line
    x0, z0, w = b.box
    n = light.shape[0]
    # light on the karts: brightness and hue of the ground under them, left / middle / right
    def shade(q):
        out = []
        for i in range(0, q.n, 2):
            for u in (-0.6, 0.0, 0.6):
                x, z = q.x[i] + q.rx[i] * u * q.w[i], q.z[i] + q.rz[i] * u * q.w[i]
                px, pz = int((x - x0) / w * n), int((z - z0) / w * n)
                a = light[max(pz - 3, 0):pz + 4, max(px - 3, 0):px + 4].reshape(-1, 3).mean(0) * ex
                out.append(a)
        return np.array(out)
    full = np.percentile(shade(r).mean(1), 80)
    rows = []
    for q in b.all:
        c = np.clip(shade(q) / full, 0, 1.6)
        rows.append("{" + ",".join("%d" % round(v * 60) for v in c.ravel()) + "}")
    s = "-- created by tools/kart/blender/build_track.py\nreturn {\nid=%r,length=%.2f,\nbox={%.2f,%.2f,%.2f},\n" % (b.id, r.length, x0, z0, w)
    s = s.replace("id='%s'" % b.id, 'id="%s"' % b.id)
    s += "main=%s,\n" % ribbon_lua(r, line)
    s += "branches={%s},\n" % ",\n".join("{from=%.1f,to=%.1f,side=%d,ai=%.2f,road=%s}" % (s0, s1, side, ai, ribbon_lua(q, np.zeros(q.n))) for q, s0, s1, side, ai in b.branches)
    s += "ramps=%s,\npads=%s,\ncoins=%s,\nboxes=%s,\n" % (lua_rows(b.ramps), lua_rows(b.boost), lua_rows(b.coins), lua_rows(b.boxes))
    s += "movers={%s},\n" % ",".join("{" + ",".join("%s=%s" % (k, '"%s"' % v if isinstance(v, str) else lua_num(v)) for k, v in m.items()) + "}" for m in b.movers)
    s += "light={%s},\n" % ",".join(rows)
    s += "parts={%s},\nwater=%s,\n}\n" % (",".join('"%s"' % n for n in names), lua_num(th["water"]["y"]) if th.get("water") else "nil")
    p = os.path.join(ROOT, "src", "data", "gen")
    os.makedirs(p, exist_ok=True)
    open(os.path.join(p, "track_%s.lua" % b.id), "w", encoding="utf-8", newline="\n").write(s)


def write_defold(b, th, ground):
    """The .model files and the game object with everything that stands still."""
    d = "/art/tracks/%s/" % b.id
    out = os.path.join(ART, "tracks", b.id)
    comps = []

    def model(name, material, textures):
        t = "".join('  textures {\n    sampler: "%s"\n    texture: "%s"\n  }\n' % q for q in textures)
        s = 'mesh: "%s%s.glb"\nname: "{{NAME}}"\nmaterials {\n  name: "default"\n  material: "%s"\n%s}\n' % (d, name, material, t)
        open(os.path.join(out, name + ".model"), "w", newline="\n").write(s)
        comps.append(name)
    tp = "/art/textures/t_%s.png"
    for n, _, ta, tb in ground:
        if n == "walls":
            tx = th["tex"]
            model(n, "/art/materials/cliff.material", [("side_a", "/art/textures/s_%s.png" % tx["land"]), ("side_b", "/art/textures/s_%s.png" % tx["side"]), ("below", "/art/textures/d_%s.png" % tx["below"])])
            continue
        model(n, "/art/materials/ground.material", [("tex_a", tp % ta), ("tex_b", tp % tb), ("light_map", "/art/textures/white.png")])
    model("props", "/art/materials/props.material", [])
    if b.pads:
        model("pads", "/art/materials/pad.material", [])
    if th.get("water"):
        model_w = 'mesh: "/art/models/fx/water.glb"\nname: "{{NAME}}"\nmaterials {\n  name: "default"\n  material: "/art/materials/%s.material"\n' % th["water"].get("material", "water")
        model_w += "".join('  textures {\n    sampler: "%s"\n    texture: "%s"\n  }\n' % q for q in (("waves", "/art/textures/t_waves.png"), ("depth_map", d + "depth.png"))) + "}\n"
        open(os.path.join(out, "water.model"), "w", newline="\n").write(model_w)
        comps.append("water")
    go = "".join('components {\n  id: "%s"\n  component: "%s%s.model"\n}\n' % (c, d, c) for c in comps)
    open(os.path.join(out, b.id + ".go"), "w", newline="\n").write(go)


def draw_plan(b, path):
    """The road seen from above, north is up; numbers of the control points as dots."""
    n = 900
    img = np.full((n, n, 3), 235, np.uint8)
    x0, z0, w = b.box
    px = lambda x, z: (int((x - x0) / w * n), int((z - z0) / w * n))
    r0 = b.r
    lo, hi = r0.y.min(), r0.y.max()
    for r in reversed(b.all):
        for i in range(r.n * 4):
            f = i / 4
            for u in np.linspace(-1, 1, 41):
                k = int(f) % r.n
                q = r.point((f * r.step) % r.length if r.closed else min(f * r.step, r.length), u * (r.w[k] + (r.sl[k] if u < 0 else r.sr[k])))
                X, Y = px(q[0], q[2])
                on = abs(u) * (r.w[k] + r.sl[k]) < r.w[k]
                t = (r.y[k] - lo) / max(hi - lo, 0.1)
                c = (70 + 150 * t, 90, 200 - 120 * t) if on else (190, 200, 150)
                if r.gap[k]:
                    c = (255, 255, 255)
                elif r.bridge[k] and on:
                    c = (150, 100, 50)
                img[max(Y - 1, 0):Y + 1, max(X - 1, 0):X + 1] = c
    for k, s in enumerate(r0.pt_s):
        q = r0.point(s % r0.length, 0)
        X, Y = px(q[0], q[2])
        img[Y - 5:Y + 5, X - 5:X + 5] = (255, 220, 0) if k else (0, 220, 0)
        for d in range(k):
            xx, yy = X + 8 + (d % 5) * 5, Y - 6 + (d // 5) * 5
            img[yy:yy + 3, xx:xx + 3] = (0, 0, 0)
    write_png(path, img)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    opt = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in argv if a.startswith("--"))
    for tid in [a for a in argv if not a.startswith("--")]:
        build(tid, "draft" in opt, opt.get("plan"), int(opt.get("map", 2048)), "stats" in opt)
