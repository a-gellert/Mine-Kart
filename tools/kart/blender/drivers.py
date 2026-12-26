"""Drivers: animals with big heads, sitting. The origin is the seat, they look along +Z.
Parts: 0 body, 1 head, 2 left arm (+X), 6 right arm (-X), 7 springy on the head (ears, antennas), 5 tail."""
import math

from geo import *  # noqa: F403
from karts import GOLD, INK, STEEL, ao_with, join, tagged

NECK = (0, 0.40, 0.0)
WHITE_ = rgb("fdfdff")
GLOVE = rgb("ffffff")


def ball(c, r, color, code=SKIN, n=18, m=11, p=2.0, vp=2.0):
    r = r if isinstance(r, tuple) else (r, r, r)
    return ellipsoid(c, r, n, m, color, code, power=p, vpower=vp)


class Driver:
    def __init__(self, suit, belly=None, sleeve=None, glove=GLOVE, collar=None, w=1.0):
        self.pieces = []
        g = lathe([(0.10, -0.06), (0.205, 0.0), (0.235, 0.10), (0.215, 0.24), (0.165, 0.36), (0.10, 0.42), (0.0, 0.43)], 16, suit, SKIN, w, 0.86)
        if belly:
            g += ellipsoid((0, 0.16, 0.055), (0.165 * w, 0.17, 0.165), 14, 9, belly, SKIN)
        if collar:
            g += torus((0, 0.375, 0), 0.135, 0.052, 16, 6, collar, SKIN, w, 0.95)
        # knees
        for s in (-1, 1):
            g += tube([(s * 0.11, 0.02, 0.02), (s * 0.14, 0.09, 0.24), (s * 0.13, -0.05, 0.40)], [0.085, 0.082, 0.07], 8, suit, SKIN)
        self.body = g
        self.head = Geo()
        self.spring = []  # geo, pivot
        self.tail = None
        self.arms = []
        for s in (1, -1):
            a = tube([(s * 0.185 * w, 0.33, 0.0), (s * 0.27 * w, 0.23, 0.16), (s * 0.185, 0.27, 0.36)], [0.066, 0.062, 0.055], 8, sleeve or suit, SKIN)
            a += ball((s * 0.155, 0.285, 0.42), (0.070, 0.066, 0.072), glove, SKIN, 10, 7)
            a += ball((s * 0.115, 0.315, 0.41), (0.032, 0.036, 0.034), glove, SKIN, 7, 5)
            self.arms.append((a, (s * 0.185 * w, 0.33, 0.0)))

    def pack(self):
        P = [(self.body, 0, (0, 0, 0)), (self.head, 1, NECK), (self.arms[0][0], 2, self.arms[0][1]), (self.arms[1][0], 6, self.arms[1][1])]
        P += [(g, 7, p) for g, p in self.spring]
        if self.tail:
            P.append((self.tail[0], 5, self.tail[1]))
        solid = bvh_of([g for g, _, _ in P])
        out = []
        for g, part, piv in P:
            g.oriented()
            out.append(tagged(arrays(g, 60, ao_with(g, solid, 0.22, 0.50, None)), part, piv))
        return join(out)


def eye(x, y, z, r=0.085, tilt=0, iris=rgb("3a2418"), white=WHITE_, tall=1.18, out=10):
    """Big glossy eye looking forward."""
    s = 1 if x > 0 else -1
    g = ball((0, 0, 0), (r, r * tall, r * 0.62), white, SKIN, 14, 9)
    g += ball((-s * r * 0.10, 0, r * 0.30), (r * 0.66, r * tall * 0.74, r * 0.44), iris, SKIN, 12, 7)
    g += ball((-s * r * 0.10, 0, r * 0.42), (r * 0.42, r * tall * 0.50, r * 0.36), rgb("15161c"), SKIN, 10, 6)
    g += ball((s * r * 0.12, r * 0.42, r * 0.66), (r * 0.20, r * 0.22, r * 0.12), (1, 1, 1), GLOW, 8, 5)
    return g.rot(rx=-4, ry=s * out, rz=s * tilt).move(x, y, z)


def brow(x, y, z, c, L=0.11, tilt=12, r=0.020):
    s = 1 if x > 0 else -1
    return tube([(-L / 2, 0, 0), (0, 0.018, 0.012), (L / 2, 0, -0.008)], r, 6, c, SKIN).rot(rz=-s * tilt, ry=s * 14).move(x, y, z)


def leaf_ear(h, w, d, c, inner, tip=None, bend=0.0):
    """Pointed ear standing on the origin."""
    g = Geo()
    rings = []
    for i in range(8):
        t = i / 7
        k = (1 - t ** 1.7) * (0.80 + 0.45 * math.sin(math.pi * min(t * 1.4, 1)) * 0.6)
        rings.append(ring(0, h * t, -bend * t * t, max(w * k, 0.0), max(d * k, 0.0), 12))
    g = loft(rings, c, SKIN)
    if tip:
        g.paint(tip, SKIN, lambda q: q.y > h * 0.66)
    e = []
    for i in range(6):
        t = i / 5
        k = (1 - t ** 1.7) * 0.66
        e.append(ring(0, h * (0.08 + 0.66 * t), d * 0.50 * (1 - t * 0.6) - bend * t * t, w * k, d * 0.62 * k, 10))
    g += loft(e, inner, SKIN)
    return g


def goggles(y, z, r=0.10, x=0.115, band=INK, glass=rgb("8fe8ff"), R=0.36, tilt=-24):
    """Raised on the forehead."""
    g = Geo()
    for s in (-1, 1):
        g += torus((0, 0, 0), r, 0.026, 14, 6, band, SKIN).rot(rx=90).move(s * x, 0, 0)
        g += ball((s * x, 0, 0), (r * 0.94, r * 0.94, 0.035), glass, GLASS, 12, 5)
    return g.rot(rx=tilt).move(0, y, z)


def smile(w, y, z, c=INK, drop=0.035, r=0.011, curve=0.05):
    pts = []
    for i in range(7):
        t = i / 6 * 2 - 1
        pts.append((t * w / 2, y - drop * (1 - t * t), z - curve * t * t))
    return tube(pts, r, 5, c, SKIN)


def fox():
    org, cream, dk = rgb("ff8420"), rgb("fff3df"), rgb("4a2a1c")
    d = Driver(rgb("2f7fe0"), sleeve=rgb("2f7fe0"), collar=rgb("ff3f4e"))
    h = d.head
    h += ball((0, 0.70, 0.0), (0.345, 0.305, 0.315), org, n=22, m=13)
    for s in (-1, 1):
        h += ball((s * 0.20, 0.615, 0.10), (0.165, 0.150, 0.190), cream, n=14, m=9)
        h += cone((s * 0.27, 0.60, 0.04), (s * 0.45, 0.56, -0.02), 0.085, 8, cream, SKIN)
        h += eye(s * 0.128, 0.735, 0.268, 0.082, iris=rgb("5a8f2a"))
        h += brow(s * 0.135, 0.865, 0.265, dk)
        d.spring.append((leaf_ear(0.36, 0.135, 0.075, org, rgb("ffd9b8"), dk).rot(rz=-s * 20, rx=-4).move(s * 0.20, 0.90, -0.02), (s * 0.20, 0.90, -0.02)))
    h += ball((0, 0.625, 0.27), (0.115, 0.082, 0.165), cream, n=14, m=9)
    h += ball((0, 0.665, 0.425), (0.046, 0.036, 0.034), INK, n=10, m=7)
    h += smile(0.15, 0.592, 0.395, dk, 0.022, 0.010, 0.06)
    h += goggles(0.925, 0.205, 0.088, 0.105, rgb("6a3b22"), rgb("ffd75a"), tilt=-40)
    # scarf end and tail
    t = tube([(0, 0.02, -0.14), (0.04, 0.10, -0.34), (0.10, 0.34, -0.46), (0.10, 0.62, -0.42), (0.04, 0.82, -0.34)], [0.05, 0.10, 0.145, 0.135, 0.01], 12, org, SKIN)
    t.paint(cream, SKIN, lambda c: c.y > 0.60)
    d.tail = (t, (0, 0.04, -0.14))
    return d


def frog():
    gr, lt, dk = rgb("54cf3c"), rgb("e9f7b0"), rgb("2f8f2c")
    d = Driver(rgb("ff9d1f"), sleeve=gr, glove=gr, collar=rgb("ffd62e"))
    h = d.head
    h += ball((0, 0.66, 0.02), (0.385, 0.235, 0.315), gr, n=22, m=13, p=2.2)
    h += ball((0, 0.600, 0.06), (0.345, 0.155, 0.295), lt, n=20, m=11, p=2.2)
    for s in (-1, 1):
        h += ball((s * 0.185, 0.870, 0.06), (0.135, 0.135, 0.130), gr, n=16, m=10)
        h += eye(s * 0.190, 0.885, 0.130, 0.100, iris=rgb("c9731a"), tall=1.05, out=8)
        h += ball((s * 0.30, 0.625, 0.225), (0.050, 0.034, 0.030), rgb("ff9aa8"), n=8, m=5)
        h += ball((s * 0.035, 0.725, 0.332), (0.011, 0.014, 0.010), dk, n=6, m=4)
        for (x, y, z, r) in ((0.30, 0.76, -0.08, 0.045), (0.22, 0.80, -0.20, 0.035), (0.08, 0.86, -0.16, 0.05)):
            h += ball((s * x, y, z), (r, r * 0.7, r), dk, n=8, m=5)
    h += smile(0.46, 0.655, 0.345, dk, 0.050, 0.013, 0.14)
    # a cap turned backwards
    c = ellipsoid((0, 0.80, -0.06), (0.235, 0.185, 0.235), 16, 7, rgb("ff4d3a"), SKIN, 0, 90)
    c += ellipsoid((0, 0.81, -0.30), (0.15, 0.022, 0.13), 12, 5, rgb("ff4d3a"), SKIN)
    h += c.rot(rx=-6, pivot=(0, 0.8, 0))
    return d


def panda():
    wh, bk = rgb("fbfbfd"), rgb("2a2833")
    d = Driver(rgb("e8433a"), sleeve=bk, glove=bk, collar=rgb("ffd33a"), w=1.10)
    h = d.head
    h += ball((0, 0.69, 0.0), (0.365, 0.315, 0.320), wh, n=22, m=13, p=2.1)
    for s in (-1, 1):
        h += ball((s * 0.215, 0.625, 0.09), (0.165, 0.140, 0.205), wh, n=14, m=9)
        h += ball((s * 0.140, 0.710, 0.235), (0.105, 0.125, 0.085), bk, n=14, m=9).rot(rz=s * 24, pivot=(s * 0.14, 0.71, 0.235))
        h += eye(s * 0.130, 0.722, 0.292, 0.062, iris=rgb("4a2f20"), tall=1.10)
        e = ball((0, 0.05, 0), (0.115, 0.115, 0.070), bk, n=14, m=9)
        e += ball((0, 0.05, 0.035), (0.070, 0.070, 0.050), rgb("5b5568"), n=10, m=7)
        d.spring.append((e.rot(rz=-s * 38).move(s * 0.265, 0.905, -0.02), (s * 0.265, 0.905, -0.02)))
    h += ball((0, 0.612, 0.275), (0.115, 0.082, 0.095), wh, n=14, m=9)
    h += ball((0, 0.655, 0.362), (0.046, 0.032, 0.028), bk, n=10, m=7)
    h += smile(0.12, 0.605, 0.368, bk, 0.024, 0.010, 0.03)
    # bamboo leaf hat band
    h += torus((0, 0.87, -0.01), 0.262, 0.032, 20, 6, rgb("6bbf3a"), SKIN, 1.06, 0.95)
    for a in (-24, 6):
        lf = ellipsoid((0, 0.09, 0), (0.035, 0.10, 0.012), 8, 6, rgb("8fe04a"), SKIN).rot(rz=a)
        h += lf.move(0.20, 0.88, 0.17)
    d.tail = (ball((0, 0.10, -0.22), 0.075, wh, n=10, m=7), (0, 0.10, -0.18))
    return d


def penguin():
    nv, wh, org = rgb("2c4a9e"), rgb("fcfdff"), rgb("ff9a1f")
    d = Driver(nv, belly=wh, sleeve=nv, glove=nv, collar=rgb("ff5d8f"), w=1.08)
    h = d.head
    h += ball((0, 0.69, 0.0), (0.335, 0.320, 0.315), nv, n=22, m=13)
    for s in (-1, 1):
        h += ball((s * 0.115, 0.700, 0.115), (0.170, 0.195, 0.220), wh, n=16, m=11)
        h += eye(s * 0.120, 0.745, 0.288, 0.076, iris=rgb("2d6fd0"))
        h += ball((s * 0.215, 0.640, 0.250), (0.044, 0.030, 0.026), rgb("ffb0c0"), n=8, m=5)
        # headphones
        h += ball((s * 0.345, 0.690, 0.0), (0.055, 0.105, 0.105), rgb("ff5d8f"), n=14, m=9)
        h += torus((0, 0, 0), 0.090, 0.026, 14, 6, WHITE_, SKIN).rot(rz=90).move(s * 0.350, 0.690, 0.0)
    h += ball((0, 0.600, 0.10), (0.200, 0.120, 0.210), wh, n=16, m=9)
    h += ball((0, 0.655, 0.320), (0.085, 0.046, 0.105), org, n=12, m=7)
    h += ball((0, 0.628, 0.305), (0.066, 0.030, 0.080), rgb("e0761a"), n=10, m=6)
    h += torus((0, 0, 0), 0.350, 0.030, 20, 6, WHITE_, SKIN, 1.0, 1.0, arc=(-90, 90)).rot(rx=-90).move(0, 0.690, 0.0)
    for a in (-16, 10, 34):
        h += tube([(0, 0.98, -0.02), (0.02, 1.08, -0.05)], [0.030, 0.006], 6, nv, SKIN).rot(rz=-a, pivot=(0, 0.98, 0))
    d.tail = (cone((0, 0.06, -0.18), (0, 0.10, -0.34), 0.09, 8, nv, SKIN), (0, 0.06, -0.16))
    return d


def cat():
    vi, lt, dk = rgb("a86bf0"), rgb("f3e4ff"), rgb("6f3fb8")
    d = Driver(rgb("23c3b4"), sleeve=vi, glove=lt, collar=rgb("ffcf3a"))
    d.body += ball((0, 0.335, 0.135), 0.044, GOLD, METAL, 10, 7)
    h = d.head
    h += ball((0, 0.69, 0.0), (0.350, 0.295, 0.305), vi, n=22, m=13)
    for s in (-1, 1):
        h += eye(s * 0.140, 0.720, 0.262, 0.094, tilt=-10, iris=rgb("ffd23a"), tall=1.10)
        h += ball((s * 0.060, 0.605, 0.275), (0.080, 0.058, 0.070), lt, n=12, m=8)
        for a in (-10, 8):
            h += tube([(s * 0.13, 0.605, 0.30), (s * 0.40, 0.605 + a * 0.006, 0.23)], [0.008, 0.004], 4, WHITE_, SKIN)
        d.spring.append((leaf_ear(0.27, 0.135, 0.07, vi, rgb("ffb3da")).rot(rz=-s * 24).move(s * 0.205, 0.885, -0.01), (s * 0.205, 0.885, -0.01)))
        for y, q in ((0.73, 0.0), (0.65, 0.02)):
            h += tube([(s * 0.345, y, 0.06), (s * 0.315, y - 0.005, 0.155), (s * 0.27, y - 0.012, 0.21)], [0.006, 0.022, 0.006], 6, dk, SKIN)
    h += ball((0, 0.645, 0.332), (0.034, 0.026, 0.024), rgb("ff7ab8"), n=9, m=6)
    h += smile(0.09, 0.603, 0.345, dk, 0.020, 0.009, 0.0)
    for x in (-0.075, 0, 0.075):
        h += tube([(x, 0.985 - abs(x) * 0.30, 0.05), (x * 0.95, 0.935 - abs(x) * 0.2, 0.175)], [0.010, 0.026], 6, dk, SKIN)
    # star glasses pushed up
    for s in (-1, 1):
        st = Geo()
        for z in (0, 0.03):
            for i in range(10):
                a = math.pi * i / 5
                r = 0.105 if i % 2 == 0 else 0.052
                st.v.append(V(math.sin(a) * r, math.cos(a) * r, z))
        st.f.append((tuple(range(19, 9, -1)), rgb("ff4fa0"), GLASS))
        st.f.append((tuple(range(0, 10)), rgb("ff4fa0"), GLASS))
        for i in range(10):
            st.f.append(((i, i + 10, (i + 1) % 10 + 10, (i + 1) % 10), rgb("ffd23a"), SKIN))
        h += st.oriented().rot(rx=-48).move(s * 0.108, 0.925, 0.185)
    t = tube([(0, 0.02, -0.16), (0.10, 0.06, -0.36), (0.24, 0.26, -0.46), (0.22, 0.52, -0.40), (0.10, 0.62, -0.34)], [0.045, 0.048, 0.050, 0.050, 0.036], 9, vi, SKIN)
    t.paint(dk, SKIN, lambda c: int(c.y * 9 + 50) % 2 == 0 and c.y > 0.12)
    d.tail = (t, (0, 0.03, -0.16))
    return d


def bull():
    rd, lt, dk, horn = rgb("c8402c"), rgb("f7c9a4"), rgb("6b2018"), rgb("fff0d2")
    d = Driver(rgb("34384a"), sleeve=rd, glove=dk, collar=rgb("ffb92e"), w=1.22)
    h = d.head
    h += ball((0, 0.70, 0.0), (0.330, 0.300, 0.300), rd, n=22, m=13, p=2.3)
    h += ball((0, 0.585, 0.200), (0.215, 0.150, 0.190), lt, n=18, m=11, p=2.3)
    for s in (-1, 1):
        h += eye(s * 0.132, 0.765, 0.250, 0.078, tilt=12, iris=rgb("7a4a14"))
        h += brow(s * 0.135, 0.862, 0.262, dk, 0.15, -20, 0.028)
        h += ball((s * 0.075, 0.612, 0.372), (0.030, 0.038, 0.022), dk, n=8, m=6)
        hr = tube([(s * 0.24, 0.88, 0.0), (s * 0.42, 0.93, 0.02), (s * 0.52, 1.06, 0.06), (s * 0.50, 1.22, 0.10)], [0.085, 0.078, 0.052, 0.008], 10, horn, SKIN)
        hr.paint(rgb("8a5a3a"), SKIN, lambda c: abs(c.x) < 0.34)
        h += hr
        e = ellipsoid((s * 0.12, 0, 0), (0.135, 0.060, 0.045), 12, 7, rd, SKIN)
        e += ellipsoid((s * 0.12, 0.0, 0.022), (0.095, 0.036, 0.034), 10, 6, lt, SKIN)
        d.spring.append((e.rot(rz=-s * 14).move(s * 0.29, 0.775, -0.02), (s * 0.29, 0.775, -0.02)))
    h += torus((0, 0, 0), 0.056, 0.014, 14, 6, GOLD, METAL).rot(rx=78).move(0, 0.540, 0.392)
    h += smile(0.20, 0.520, 0.372, dk, 0.018, 0.010, 0.05)
    for x, L in ((-0.09, 0.10), (0.0, 0.14), (0.09, 0.10)):
        h += tube([(x * 0.6, 0.985, 0.02), (x, 1.01 + L * 0.3, 0.13), (x * 1.2, 0.95, 0.24)], [0.05, 0.055, 0.006], 8, dk, SKIN)
    t = tube([(0, 0.02, -0.18), (0.08, 0.12, -0.38), (0.12, 0.34, -0.46)], [0.030, 0.026, 0.022], 7, rd, SKIN)
    t += ball((0.12, 0.41, -0.47), (0.062, 0.085, 0.062), dk, n=10, m=7)
    d.tail = (t, (0, 0.03, -0.18))
    return d


def shark():
    bl, wh, dk = rgb("3fa9d6"), rgb("f7fcff"), rgb("1f5f86")
    d = Driver(rgb("ff6a3a"), sleeve=bl, glove=bl, collar=rgb("fff2b0"), w=1.10)
    h = d.head
    h += ball((0, 0.700, 0.02), (0.330, 0.300, 0.355), bl, n=22, m=13)
    h += ball((0, 0.735, 0.250), (0.215, 0.145, 0.225), bl, n=18, m=11)
    h += ball((0, 0.590, 0.09), (0.285, 0.175, 0.285), wh, n=20, m=11)
    # the grin
    h += ball((0, 0.600, 0.215), (0.205, 0.085, 0.185), rgb("8c1f34"), n=16, m=9)
    for i in range(8):
        a = math.radians(-62 + i * 17.7)
        x, z = math.sin(a) * 0.200, 0.215 + math.cos(a) * 0.182
        h += cone((x, 0.655, z), (x * 0.97, 0.590, z + 0.004), 0.027, 5, WHITE_, SKIN)
        if i % 2:
            h += cone((x * 0.95, 0.545, z - 0.005), (x * 0.95, 0.595, z), 0.022, 5, WHITE_, SKIN)
    for s in (-1, 1):
        h += eye(s * 0.215, 0.800, 0.225, 0.074, tilt=14, iris=rgb("202a3a"), out=26)
        h += brow(s * 0.215, 0.885, 0.235, dk, 0.13, -16, 0.022)
        for i in range(3):
            h += tube([(s * 0.318, 0.70 - i * 0.004, -0.02 - i * 0.055), (s * 0.312, 0.62, -0.03 - i * 0.055)], 0.011, 5, dk, SKIN)
        # flippers
        f = loft([ring(0, 0, 0, 0.10, 0.03, 8), ring(0, 0.14, -0.05, 0.075, 0.022, 8), ring(0, 0.26, -0.12, 0.0, 0.0, 8)], bl, SKIN)
        d.spring.append((f.rot(rz=-s * 96, rx=10).move(s * 0.31, 0.62, -0.02), (s * 0.31, 0.62, -0.02)))
    fin = []
    for i in range(6):
        t = i / 5
        fin.append(ring(0, 0.93 + 0.34 * t, -0.03 - 0.16 * t * t, 0.045 * (1 - t) ** 0.7, 0.175 * (1 - t) ** 0.85, 10))
    d.spring.append((loft(fin, bl, SKIN), (0, 0.93, -0.03)))
    t = tube([(0, 0.06, -0.15), (0, 0.10, -0.36), (0, 0.20, -0.50)], [0.13, 0.085, 0.04], 10, bl, SKIN)
    for q in (1, -1):
        t += loft([ring(0, 0, 0, 0.035, 0.085, 8), ring(0, 0.15, -0.06, 0.025, 0.055, 8), ring(0, 0.28, -0.14, 0, 0, 8)], bl, SKIN).rot(rx=-30 if q > 0 else -150).move(0, 0.20, -0.50)
    d.tail = (t, (0, 0.06, -0.15))
    return d


def robot():
    ye, dk, cy = rgb("ffc928"), rgb("23283a"), rgb("63f5ff")
    d = Driver(rgb("e9edf5"), sleeve=rgb("aab4c6"), glove=ye, collar=dk)
    d.body += ball((0, 0.20, 0.185), (0.075, 0.075, 0.03), cy, GLOW, 12, 6)
    d.body += torus((0, 0, 0), 0.085, 0.018, 14, 5, STEEL, METAL).rot(rx=90).move(0, 0.20, 0.19)
    h = d.head
    h += rbox((0, 0.70, 0.0), (0.66, 0.50, 0.52), 0.15, ye, SKIN)
    h += rbox((0, 0.70, 0.225), (0.54, 0.37, 0.10), 0.10, dk, GLASS)
    for s in (-1, 1):
        h += rbox((s * 0.130, 0.730, 0.279), (0.092, 0.130, 0.014), 0.040, cy, GLOW)
        h += lathe([(0.0, 0.07), (0.08, 0.06), (0.10, 0.02), (0.10, -0.02), (0.0, -0.03)][::-1], 12, STEEL, METAL).rot(rz=-90 * s).move(s * 0.34, 0.70, 0)
        h += ball((s * 0.415, 0.70, 0), (0.025, 0.045, 0.045), rgb("ff5a4a"), GLOW, 9, 6)
    for i in range(7):
        t = i / 6 * 2 - 1
        h += rbox((t * 0.080, 0.600 + 0.030 * t * t, 0.280), (0.022, 0.022, 0.012), 0.004, cy, GLOW)
    a = tube([(0, 0.94, -0.02), (0.02, 1.16, -0.06)], 0.018, 6, STEEL, METAL)
    a += ball((0.02, 1.20, -0.065), 0.062, rgb("ff5a4a"), GLOW, 12, 8)
    d.spring.append((a, (0, 0.94, -0.02)))
    h += torus((0, 0.95, -0.02), 0.055, 0.022, 12, 5, STEEL, METAL)
    for s in (-1, 1):
        for y in (0.56, 0.84):
            h += ball((s * 0.255, y, 0.205), 0.018, STEEL, METAL, 6, 4)
    return d


LIST = [("fox", fox), ("frog", frog), ("panda", panda), ("penguin", penguin), ("cat", cat), ("bull", bull), ("shark", shark), ("robot", robot)]
