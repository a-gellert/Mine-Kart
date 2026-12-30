"""What the tracks have in common: things beside the road, the start with its crowd, barriers, signs, tunnels, arches.

Kit(b) is made in decorate() of tracks/<id>.py. side: 1 = right, -1 = left. off: metres from the outer edge of the shoulder.
"""
import math

import numpy as np

import props as PR
from blk import Cells
from geo import *  # noqa: F403
from tracklib import in_corridor


class Kit:
    def __init__(self, b, low=-99.0):
        self.b, self.r, self.rnd, self.low = b, b.r, b.rnd, low
        self.bare = np.zeros(b.r.n, bool)  # here is neither a barrier nor a lamp
        self.pools = []                    # x, z, radius, colour: light on the ground, see glow_on()

    # ------------------------------------------------------------ places
    def ground(self, x, z):
        return float(self.b.land.height(x, z)[0])

    def out(self, s, side, off=0.0, rb=0):
        q = self.b.all[rb]
        i = q.i(s) if q.closed else min(q.n - 1, int(s / q.step))
        return side * (q.w[i] + (q.sl[i] if side < 0 else q.sr[i]) + off)

    def clear(self, x, z, rad):
        return not in_corridor(self.b.all, np.array([x]), np.array([z]), rad)[0]

    def outer(self, s):
        """The outside of the bend."""
        return 1 if self.r.curv[self.r.i(s)] > 0 else -1

    def beside(self, s, side, off, key, make, rad=3.0, yaw=0.0, scale=1.0, dy=-0.2, y=None, face=True, force=False, **kw):
        """A thing beside the road, its front (+Z) looks at the road; face=False: along the road. -> (x, y, z, yaw) or None"""
        x, _, z, a = self.r.point(s % self.r.length, self.out(s, side, off))
        if not force and not (self.clear(x, z, rad * 0.6) and self.b.free(x, z, rad * 0.6) and self.ground(x, z) > self.low):
            return None
        a = a + (90 * side if face else 0) + yaw
        h = (self.ground(x, z) if y is None else y) + dy
        self.b.put(key, make, x, z, h, a, scale, r=rad, **kw)
        return x, h, z, a

    def over(self, s, key, make, y=0.0, yaw=0.0, **kw):
        """A thing across the road: make(half) with half = the width to the outer edge of the shoulder."""
        i = self.r.i(s)
        half = max(self.r.w[i] + self.r.sr[i], self.r.w[i] + self.r.sl[i])
        x, h, z, a = self.r.point(s % self.r.length, 0)
        self.b.put(key, lambda: make(half), x, z, h + y, a + yaw, **kw)

    # ------------------------------------------------------------ the start
    def start(self, c1, c2, seat, crowd=None, gate=None):
        b, r, rnd = self.b, self.r, self.rnd
        b.start_line(r, 0.0)
        x, y, z, yaw = r.point(1.2, 0)
        b.put("gate", gate or (lambda: PR.start_gate(r.w[0] + 1.6, c1, c2)), x, z, y, yaw, r=4)
        k = 0
        for side in (-1, 1):
            for row in range(2):
                for i in range(10):
                    s = -22 + i * 3.6 + rnd.uniform(-0.4, 0.4)
                    x, y, z, yaw = r.point(s % r.length, self.out(s % r.length, side, 2.2 + row * 1.7))
                    k += 1
                    gy = self.ground(x, z)
                    n = k % 12
                    make = (lambda k=k, c=PR.GAY[(k * 5 + row) % 8]: PR.fan(c, k)) if crowd is None else (lambda k=k: crowd(k))
                    b.put("fan%d" % n, make, x, z, gy + 0.9 + row * 0.75, yaw + 90 * side + rnd.uniform(-15, 15), 1.25, extra=lambda v: (0.0, 1.0), r=0.8)
                    if i % 3 == 1:
                        b.put("seat", lambda: Cells(0.5).box(-2, 2, -2, 2, -11, 11, seat).geo(), x, z, gy + row * 0.75, yaw)

    # ------------------------------------------------------------ the edges
    def edge_lines(self, color, w=0.22, inset=0.7, dash=None, middle=None):
        r = self.r
        a, z = self.b.gap if getattr(self.b, "gap", None) else (0, 0)
        s0, s1 = (z, a) if z else (0, r.length)
        for u in (-1, 1):
            self.b.line(r, s0, s1, lambda i, u=u: u * (r.w[i] - inset), w, color, dash=dash)
        if middle:
            self.b.line(r, s0, s1, 0.0, 0.24, middle, dash=(2, 4))

    def barrier(self, L, name, make, off=0.45, rb=0, others=()):
        """Pieces of length L on both sides, not where another road goes through."""
        b, q = self.b, self.b.all[rb]
        for side in (-1, 1):
            on = ~(q.bridge | q.gap)
            if rb == 0:
                on = on & ~self.bare
            if others:
                for i in range(q.n):
                    u = -(q.wl[i] + q.sl[i] + off) if side < 0 else q.wr[i] + q.sr[i] + off
                    x, z = q.x[i] + q.rx[i] * u, q.z[i] + q.rz[i] * u
                    on[i] &= not in_corridor(others, np.array([x]), np.array([z]), 0.4)[0]
            fn = lambda s: (lambda: make(s))
            if on.all():
                b.along(q, 0, q.length, side, L, "%s%d" % (name, side + 1), fn(side), off)
            else:
                b._runs(q, on, lambda a, c, s=side: b.along(q, a, c if q.closed else min(c, q.length), s, L, "%s%d" % (name, s + 1), fn(s), off))

    def chevrons(self, places, c1, c2=PR.WHITE_, off=1.8, **kw):
        for s in places:
            s %= self.r.length
            i = self.r.i(s)
            side = self.outer(s)
            x, y, z, yaw = self.r.point(s, self.out(s, side, off))
            if not (self.r.gap[i] or self.r.bridge[i] or self.bare[i]) and self.clear(x, z, 1.0):
                self.b.put("chev%d" % side, lambda q=side: PR.chevron(c1, c2) if q < 0 else PR.chevron(c1, c2).mirror_x(), x, z, None, yaw + 180 - side * 24, r=1.6, **kw)

    def lamps(self, step, key, make, off=1.6, first=24.0, color=None, rad=6.0, both=False, **kw):
        """One after another along the road, on the left and on the right in turn."""
        r, s, n = self.r, first, 0
        while s < r.length - 14:
            i = r.i(s)
            if not (r.bridge[i] or r.gap[i] or self.bare[i]):
                for side in ((-1, 1) if both else (1 if n % 2 else -1,)):
                    x, y, z, yaw = r.point(s, self.out(s, side, off))
                    if self.clear(x, z, 0.6) and self.b.free(x, z, 0.8):
                        self.b.put(key, make, x, z, min(y, self.ground(x, z)) - 0.1 if off > 2.5 else y - 0.3, yaw + 90 * side, r=1.0, **kw)
                        if color:
                            self.pools.append((x, z, rad, color))
            s += step
            n += 1

    def glow_on(self, c, p, strength=0.85):
        """Pools of light on the colour of the ground, for paint_land."""
        for x, z, rad, col in self.pools:
            d = np.hypot(p[:, 0] - x, p[:, 2] - z)
            t = np.clip((rad - d) / (rad * 0.75), 0, 1)
            k = (t * t * (3 - 2 * t) * strength)[:, None]
            c[:, :3] = c[:, :3] * (1 - k) + np.array(col) * k
        return c

    # ------------------------------------------------------------ the relief
    def carve(self, s0, s1, floor, half, slope, rough=1.2):
        """A chasm across the road under a jump or a bridge."""
        b, r = self.b, self.r
        if s1 < s0:
            s1 += r.length
        cx, _, cz, yaw = r.point(((s0 + s1) / 2) % r.length, 0)
        fx, fz = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
        old = b.land.height

        def height(x, z):
            x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
            t, u = (x - cx) * fx + (z - cz) * fz, (x - cx) * -fz + (z - cz) * fx
            low = floor + np.maximum(np.abs(t) - (s1 - s0) / 2, 0) * slope + np.maximum(np.abs(u) - half, 0) * slope * 0.7
            return np.minimum(old(x, z), low + rough * b.nz(x, z, 9, 2))
        b.land.height = height

    def banks(self, g0, g1, make, depth=6.0, key="bank"):
        """The two walls under the ends of a gap: make(half) looks along +Z into the gap, its top is at y = 0."""
        for s, turn in ((g0, 0), (g1, 180)):
            x, y, z, yaw = self.r.point(s % self.r.length, 0)
            i = self.r.i(s)
            self.b.put("%s%d" % (key, turn), lambda i=i: make(self.r.w[i] + self.r.sr[i] + 0.4), x, z, y - 0.12, yaw + turn)


def leap(b, g0, L, drop, h=2.3, run=12.0, c1=None, c2=None, flat=80.0):
    """A jump with a glide: the road goes down by `drop` over the gap of L metres. Call it in shape()."""
    r = b.r
    y0 = float(r.y[r.i(g0)])
    for i in range(r.n):
        q = (r.s[i] - g0 + r.length / 2) % r.length - r.length / 2
        if -45 <= q <= 0:
            t = np.clip((-q - 15) / 30, 0, 1)
            r.y[i] = y0 + (r.y[i] - y0) * t * t * (3 - 2 * t)
        elif 0 < q <= L:
            r.y[i] = y0 - drop * q / L
        elif L < q <= L + flat:
            t = np.clip((q - L - 20) / (flat - 20), 0, 1)
            t = t * t * (3 - 2 * t)
            r.y[i] = (y0 - drop) * (1 - t) + r.y[i] * t
    r.tilt[r.span(g0 - 30, g0 + L + 40)] = 0
    r.gap[r.span(g0 + 1, g0 + L - 1)] = True
    b.ramp(g0 - run, run, h, -r.w[r.i(g0)], r.w[r.i(g0)], c1=c1, c2=c2, kind=2)
    b.gap = (g0, g0 + L)


def around_wind(k=0.1):
    """extra= of put: leaves and flags move in the wind, more at the top."""
    return lambda v: (clamp(v.y * k), (v.x + v.z) * 0.2 % 0.8)


def pulse(k=0.1, off=0.0):
    """extra= of put: the colour of the lights breathes, the wave runs upwards."""
    return lambda v: (-1.0, ((v.y * k + off) % 1.0) * 0.9)
