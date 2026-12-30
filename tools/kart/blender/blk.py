"""Things that stand on a track in dozens, built of blocks by hand: a palm of vox.cubes() costs five times more.

Every function has the name and the arguments of its smooth forefather in props*.py and returns a Geo of flat quads
(cubic = True: build_track.py takes it as it is). Metres, y = 0 on the ground.
"""
import math
import random

from mathutils import Vector, noise as mnoise

from geo import GLOW, MATTE, Geo, V, clamp, lerp, rgb
from vox import AXES, DIRS

WHITE_ = rgb("fffaf0")


def mul(c, k):
    return tuple(clamp(x * k) for x in c)


def mix(a, b, t):
    return tuple(lerp(x, y, clamp(t)) for x, y in zip(a, b))


class Cells:
    """Cells of a grid with colours; geo() gives the outer faces, equal neighbours merged. low: no faces that look down below it."""

    def __init__(self, s):
        self.s = s if isinstance(s, tuple) else (s, s, s)
        self.c = {}

    def box(self, x0, x1, y0, y1, z0, z1, color, code=MATTE):
        """From x0 to x1 - 1 and so on."""
        for x in range(x0, x1):
            for y in range(y0, y1):
                for z in range(z0, z1):
                    if color is None:
                        self.c.pop((x, y, z), None)
                    else:
                        self.c[(x, y, z)] = (color, code)
        return self

    def put(self, x, y, z, color, code=MATTE):
        self.c[(int(x), int(y), int(z))] = (color, code)
        return self

    def geo(self, off=(0.0, 0.0, 0.0), low=2.2, span=64):
        g = Geo()
        g.cubic = True
        for d in range(6):
            ua, va = AXES[d]
            ax = 3 - ua - va
            side = 1 if DIRS[d][ax] > 0 else 0
            lay = {}
            for p, key in self.c.items():
                q = list(p)
                q[ax] += 1 if side else -1
                if tuple(q) in self.c or (d == 3 and p[1] * self.s[1] + off[1] < low):
                    continue
                lay.setdefault(p[ax], {})[(p[ua], p[va])] = key
            for k, f in lay.items():
                for u, v in sorted(f, key=lambda e: (e[1], e[0])):
                    key = f.get((u, v))
                    if key is None:
                        continue
                    w = h = 1
                    while w < span and f.get((u + w, v)) == key:
                        w += 1
                    while h < span and all(f.get((u + i, v + h)) == key for i in range(w)):
                        h += 1
                    for i in range(w):
                        for j in range(h):
                            f[(u + i, v + j)] = None
                    b = len(g.v)
                    for cu, cv in ((u, v), (u + w, v), (u + w, v + h), (u, v + h)):
                        p = [0.0] * 3
                        p[ua], p[va], p[ax] = cu, cv, k + side
                        g.v.append(V(*(p[i] * self.s[i] + off[i] for i in range(3))))
                    g.f.append(((b, b + 1, b + 2, b + 3), key[0], key[1]))
        return g


def box(x0, x1, y0, y1, z0, z1, color, code=MATTE, skip="b", face=None):
    """A box by its corners. skip: sides that nobody sees, letters of l r b t k f (left, right, bottom, top, back, front)."""
    g = Geo()
    g.cubic = True
    g.v = [V(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    sides = dict(l=(0, 4, 6, 2), r=(1, 3, 7, 5), b=(0, 1, 5, 4), t=(2, 6, 7, 3), k=(0, 2, 3, 1), f=(4, 5, 7, 6))
    for q, idx in sides.items():
        if q not in skip:
            c, k = (face or {}).get(q, (color, code))
            g.f.append((idx, c, k))
    return g


def join(*gs):
    g = Geo()
    for q in gs:
        g += q
    g.cubic = True
    return g


def field(r, s, fn, look, base=-1):
    """Relief of columns inside a circle: fn(x, z) -> height or None, look(x, y, z, top, height) -> colour."""
    c = Cells(s)
    n = int(math.ceil(r / s))
    top = {}
    for i in range(-n, n):
        for k in range(-n, n):
            h = fn((i + 0.5) * s, (k + 0.5) * s)
            if h is not None and round(h / s) > base:
                top[(i, k)] = int(round(h / s))
    for (i, k), h in top.items():
        lo = min(top.get((i + a, k + b), base) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        for y in range(max(base, min(lo, h - 1)), h):
            c.put(i, y, k, *look((i + 0.5) * s, y * s, (k + 0.5) * s, y == h - 1, h * s))
    return c


def lump(c, x, y, z, rx, ry, rz, color, rnd, rough=0.25, code=MATTE):
    """An uneven ball of cells; color(t) with t 0..1 from the bottom to the top."""
    for i in range(int(math.floor(x - rx)) - 1, int(math.ceil(x + rx)) + 1):
        for j in range(int(math.floor(y - ry)) - 1, int(math.ceil(y + ry)) + 1):
            for k in range(int(math.floor(z - rz)) - 1, int(math.ceil(z + rz)) + 1):
                q = ((i + 0.5 - x) / rx) ** 2 + ((j + 0.5 - y) / ry) ** 2 + ((k + 0.5 - z) / rz) ** 2
                if q < 1 + rnd.uniform(-rough, rough):
                    c.put(i, j, k, color((j + 0.5 - y) / ry * 0.5 + 0.5), code)
    return c


def tones(lo, hi, n=3):
    cs = [mix(lo, hi, i / (n - 1)) for i in range(n)]
    return lambda t: cs[max(0, min(n - 1, int(t * n)))]


# ============================================================================== PLANTS
def palm(h=7.5, lean=1.6, seed=1, leaf=(rgb("2f9e3c"), rgb("7fd040")), trunk=(rgb("96643a"), rgb("c49058")), n=9, size=3.6, code=MATTE):
    s = 0.5
    rnd = random.Random(seed)
    c = Cells(s)
    H = int(round(h / s))
    sx, sz = [(1, 0), (0, 1), (-1, 0), (0, -1)][seed % 4]
    x = z = 0
    for y in range(-1, H):
        q = int(round(lean * (max(y, 0) / H) ** 1.7 / s))
        x, z = sx * q, sz * q
        c.put(x, y, z, trunk[(y // 3) % 2])
    y = H
    c.put(x, y, z, leaf[0], code)
    L = max(4, int(round(size / s)) - 2)
    for i, (dx, dz) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
        n1 = L + rnd.randrange(2)
        px, pz = (0, 1) if dx else (1, 0)
        w = rnd.choice((-1, 1))
        for k in range(1, n1 + 1):
            d = 0 if k < 3 else -(k - 1) // 2 if k < 5 else -(k - 3)
            col = leaf[1] if k > 2 else leaf[0]
            c.put(x + dx * k, y + d, z + dz * k, col, code)
            if 1 < k < n1:
                c.put(x + dx * k + px * w, y + d, z + dz * k + pz * w, col, code)
    for dx, dz in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        for k in range(1, 4):
            c.put(x + dx * k, y + (1 if k == 1 else 0 if k == 2 else -1), z + dz * k, leaf[1] if k > 1 else leaf[0], code)
    for dx, dz in ((1, 0), (0, 1), (-1, 0)):  # coconuts
        if code == MATTE:
            c.put(x + dx, y - 1, z + dz, rgb("6f4424"))
    return c.geo((-s / 2, 0, -s / 2))


def bush(r=1.0, seed=1, c=(rgb("2c8f38"), rgb("6cc63e")), res=0.62, flowers=None):
    rnd = random.Random(seed)
    s = 0.5 * max(0.5, round(r * 2) / 2)
    q = Cells(s)
    col = [mix(c[0], c[1], t) for t in (0.1, 0.55, 1.0)]
    for i in range(-2, 2):
        for k in range(-2, 2):
            corner = i in (-2, 1) and k in (-2, 1)
            if corner and rnd.random() < 0.75:
                continue
            h = 1 if corner or (i in (-2, 1) or k in (-2, 1)) and rnd.random() < 0.5 else 2 if i in (-2, 1) or k in (-2, 1) or rnd.random() < 0.4 else 3
            for y in range(h):
                q.put(i, y, k, col[min(y, 2)] if h > 1 else col[1])
    g = q.geo()
    if flowers:
        top = {}
        for (i, y, k) in q.c:
            top[(i, k)] = max(top.get((i, k), 0), y)
        spots = list(top.items())
        rnd.shuffle(spots)
        e = s * 0.24
        for j, ((i, k), y) in enumerate(spots[:6]):
            x, z, y = (i + 0.5) * s, (k + 0.5) * s, (y + 1) * s
            g += box(x - e, x + e, y, y + e, z - e, z + e, flowers[j % len(flowers)])
    g.cubic = True
    return g


def tuft(h=0.9, seed=1, c=(rgb("3f9e33"), rgb("8fd84a")), n=8):
    rnd = random.Random(seed)
    g = Geo()
    for i in range(4):
        a = i * 1.57 + rnd.random()
        x, z = round(math.sin(a) * h * 0.28 * 8) / 8, round(math.cos(a) * h * 0.28 * 8) / 8
        t = h * (0.45 + 0.6 * rnd.random())
        g += box(x - 0.07, x + 0.07, 0, t, z - 0.07, z + 0.07, c[i % 2] if i else c[1])
    g.cubic = True
    return g


def rock(r=1.0, seed=1, c=(rgb("8d7a68"), rgb("c8b392")), flat=0.75, sub=2, amount=0.34):
    rnd = random.Random(seed)
    s = 0.5 * r
    q = Cells(s)
    lump(q, rnd.uniform(-0.3, 0.3), 0.6, rnd.uniform(-0.3, 0.3), rnd.uniform(1.6, 2.2), 2.4 * flat, rnd.uniform(1.6, 2.2), tones(mix(c[0], c[1], 0.3), c[1], 3), rnd, 0.22)
    if rnd.random() < 0.7:
        a = rnd.random() * 6.28
        lump(q, math.sin(a) * 1.8, 0.2, math.cos(a) * 1.8, 1.2, 1.1, 1.2, tones(mix(c[0], c[1], 0.3), c[1], 2), rnd, 0.2)
    q.c = {p: k for p, k in q.c.items() if p[1] >= -1}
    return q.geo()


def cliff(w=10, h=8, seed=1, c=(rgb("a5835c"), rgb("e8cb95")), d=5):
    rnd = random.Random(seed)
    s = 1.0
    o = Vector((seed * 5.1, seed * 2.3, 0))
    cs = [mix(c[0], c[1], t) for t in (0.05, 0.35, 0.65, 1.0)]

    def height(x, z):
        q = math.hypot(x / (w * 0.5), z / (d * 0.75))
        if q > 1.0 + 0.25 * mnoise.noise(Vector((x * 0.5, z * 0.5, 0)) + o):
            return None
        return h * (1.05 - 0.75 * q * q) * (0.8 + 0.5 * mnoise.noise(Vector((x * 0.28, z * 0.28, 3)) + o)) + rnd.choice((0, 0, 1))
    return field(w * 0.75, s, height, lambda x, y, z, top, hh: (cs[3] if top else cs[int(y // 2) % 3], MATTE), -2).geo()


# =============================================================================== TRACK
def rope_fence(L=4.0, c=rgb("b87a42"), rope=rgb("d9a062")):
    z = -L / 2
    g = box(-0.16, 0.16, -0.7, 1.15, z - 0.16, z + 0.16, c)
    for y in (0.42, 0.80):
        g += box(-0.07, 0.07, y, y + 0.17, z + 0.17, -z - 0.17, rope, skip="bkf")  # the ends stay outside of the posts: inside it is dark
    g.cubic = True
    return g


def bumper(L=4.0, c1=rgb("ff3b45"), c2=WHITE_, h=0.85, n=4):
    """Low wall of coloured blocks along Z."""
    g = Geo()
    for i in range(n):
        z0, z1 = (i / n - 0.5) * L, ((i + 1) / n - 0.5) * L
        g += box(-0.42, 0.42, -0.7, h, z0, z1, c1 if i % 2 else c2, skip="bkf")
    g.cubic = True
    return g


SKINS = [rgb(x) for x in ("ffdca8", "ffa24a", "ffffff", "b9c8e4", "8ff05a", "e8a4ff")]


def fan(c=rgb("ff3b45"), seed=1, up=True):
    """Spectator: a square little animal with raised hands."""
    skin = SKINS[seed % 6]
    dark = rgb("1d2230")
    g = box(-0.25, 0.25, 0, 0.62, -0.16, 0.16, c, skip="bt")
    g += box(-0.32, 0.32, 0.62, 1.22, -0.30, 0.30, skin)
    for x in (-0.18, 0.06):
        g += quad((x, 0.86), (x + 0.12, 1.04), 0.305, dark)
    g += quad((-0.13, 0.68), (0.13, 0.80), 0.305, mix(skin, WHITE_, 0.55))
    k = seed % 3
    for sx in (-1, 1):
        a, b = (0.12, 0.32) if k != 2 else (0.05, 0.19)
        t = (1.40, 1.36, 1.72)[k]
        x0, x1 = sorted((sx * a, sx * b))
        g += box(x0, x1, 1.22, t, -0.08, 0.08, skin)
        y0, y1 = (0.42, 1.02) if up else (0.1, 0.55)
        x0, x1 = sorted((sx * 0.34, sx * 0.48))
        g += box(x0, x1, y0, y1, -0.08, 0.08, skin)
    g.cubic = True
    return g


def quad(a, b, z, color, code=MATTE):
    """A flat picture on the front side."""
    g = Geo()
    g.v = [V(a[0], a[1], z), V(b[0], a[1], z), V(b[0], b[1], z), V(a[0], b[1], z)]
    g.f = [((0, 1, 2, 3), color, code)]
    return g


# ===================================================================== THE START, WALLS
def start_gate(half=9.0, c1=rgb("ff3b45"), c2=rgb("ffc92e"), h=7.2):
    """Gate over the start line, the road runs along Z: two striped towers, a chequered beam, lamps."""
    s = 0.5
    dark = rgb("20242f")
    c = Cells(s)
    n = int(round((half + 1.2) / s))
    H = int(round(h / s))
    for q in (-1, 1):
        a, b = (n - 1, n + 2) if q > 0 else (-n - 2, -n + 1)
        c.box(a - 1, b + 1, 0, 1, -2, 2, c1)
        for y in range(1, H):
            c.box(a, b, y, y + 1, -1, 2, c1 if y // 2 % 2 else WHITE_)
        c.box(a - 1, b + 1, H, H + 1, -2, 3, c2)
        c.box(a, b, H + 1, H + 3, -1, 2, c2)
        c.box(a + 1, b - 1, H + 3, H + 4, 0, 1, rgb("fff3a0"), GLOW)
    for i in range(-n + 1, n - 1):
        for y in range(4):
            c.box(i, i + 1, H - 4 + y, H - 3 + y, 0, 1, dark if ((i // 2) + (y // 2)) % 2 else WHITE_)
        c.box(i, i + 1, H, H + 1, 0, 1, c1)
        c.box(i, i + 1, H - 5, H - 4, 0, 1, c2)
        if i % 5 == 2:
            c.box(i, i + 1, H + 1, H + 2, 0, 1, rgb("fff3a0"), GLOW)
    return c.geo(low=-9)


def wall_piece(seed=1, L=3.0, h=0.9, moss=0.25):
    """Barrier of old blocks along Z."""
    from props_jungle import MOSS, stone_color
    rnd = random.Random(seed)
    g = Geo()
    for i in range(2):
        d, hh = L / 2, round(h * rnd.uniform(0.8, 1.3) * 4) / 4
        z = -L / 2 + i * d
        g += box(-0.375, 0.375, -0.3, hh, z, z + d, stone_color(rnd, moss))
        if rnd.random() < 0.5:
            g += box(-0.25, 0.375, hh, hh + 0.25, z + 0.25, z + 0.75, MOSS[1])
    g.cubic = True
    return g


def ruin_wall(seed=1, L=4.0, h=3.6):
    from props_jungle import LEAF, MOSS, stone_color
    rnd = random.Random(seed)
    g = Geo()
    hh = h / 3
    for j in range(3):
        o = 0.5 if j % 2 else -0.5
        for a, b in ((-L / 2, o), (o, L / 2)):
            if j == 2 and rnd.random() < 0.45:
                continue
            w = 0.5 - 0.0625 * (j % 2)
            g += box(-w, w, hh * j - 0.1, hh * (j + 1) - 0.1, a, b, stone_color(rnd, 0.18), skip="b" if j == 0 else "")
    for i in range(3):
        z = round(rnd.uniform(-L / 2, L / 2 - 0.5) * 4) / 4
        a = h * rnd.uniform(0.2, 0.5)
        g += box(-0.625, -0.5, a, h * 0.66, z, z + 0.25, MOSS[2], skip="r")
        g += box(-0.75, -0.5, a - 0.1, a + 0.4, z - 0.125, z + 0.375, LEAF[1 + i % 2], skip="r")
    g.cubic = True
    return g


def torch(h=2.4):
    from props_jungle import FLAME, FLAME2, STONE
    k = lambda f: f(0.5) if callable(f) else f
    g = box(-0.25, 0.25, -0.3, h - 0.25, -0.25, 0.25, STONE[2])
    g += box(-0.5, 0.5, h - 0.25, h + 0.25, -0.5, 0.5, STONE[1], skip="")
    g += box(-0.375, 0.375, h + 0.25, h + 0.875, -0.375, 0.375, k(FLAME2), GLOW)
    g += box(-0.25, 0.25, h + 0.875, h + 1.25, -0.25, 0.25, k(FLAME), GLOW)
    g += box(-0.125, 0.125, h + 1.25, h + 1.6, -0.125, 0.125, rgb("fff3a0"), GLOW)
    g.cubic = True
    return g


# ============================================================================ FAR AWAY
def cloud(seed=1, w=16, c=(rgb("cfe2f7"), rgb("ffffff"))):
    rnd = random.Random(seed)
    s = w / 11.0
    q = Cells((s, s * 0.8, s))
    x = -5
    while x < 5:
        n = rnd.randrange(2, 5)
        a = 1 - abs(x + n / 2) / 7.5
        d = max(1, int(round(3.2 * a + rnd.uniform(-0.6, 0.6))))
        h = max(1, int(round(3.0 * a + rnd.uniform(-1.0, 0.5))))
        z = rnd.randrange(-1, 2)
        for y in range(h):
            q.box(x, min(x + n, 6), y, y + 1, z - d + (y > 1), z + d - (y > 1), c[0] if y == 0 and h > 1 else c[1])
        x += n - (rnd.random() < 0.3)
    g = q.geo(low=-99)
    return g


def far_trees(q, spots, s, rnd, cols=(rgb("2e8a3a"), rgb("57b040"))):
    for i, y, k in spots:
        q.box(i, i + 1, y, y + 2, k, k + 1, cols[0])
        q.box(i - 1, i + 2, y + 1, y + 2, k, k + 1, cols[1])
        q.box(i, i + 1, y + 1, y + 2, k - 1, k + 2, cols[1])


def island(r=40, h=16, seed=1, c=(rgb("e9c982"), rgb("5fb648")), trees=True):
    s = 4.0
    rnd = random.Random(seed)
    o = Vector((seed * 3.7, 0, seed))

    def height(x, z):
        a = math.atan2(x, z)
        f = 1 + 0.35 * mnoise.noise(Vector((math.sin(a) * 1.3, 0, math.cos(a) * 1.3)) + o)
        q = math.hypot(x, z) / (r * f)
        if q > 1:
            return None
        return max(s, h * (1 - q) ** 1.1 * (1.25 + 0.6 * mnoise.noise(Vector((x * 0.05, 5, z * 0.05)) + o)))
    q = field(r * 1.3, s, height, lambda x, y, z, top, hh: ((c[0] if hh <= s * 1.1 else c[1] if top else mix(rgb("9a6a40"), c[0], 0.25)), MATTE), -1)
    if trees:
        tops = [(i, y + 1, k) for (i, y, k), v in q.c.items() if (i, y + 1, k) not in q.c and y >= 1]
        rnd.shuffle(tops)
        far_trees(q, tops[:5], s, rnd)
    return q.geo(low=-99)


def massif(r=100, h=90, seed=1, low=rgb("5f8a5a"), rock=rgb("8d8a94"), snow=None, line=0.5, n=28, rings=8, s=None):
    """A far mountain of blocks."""
    s = s or max(4.0, round(r / 11.0))
    o = Vector((seed * 7.3, seed * 2.1, seed * 4.7))

    def height(x, z):
        a = math.atan2(x, z)
        q = math.hypot(x, z) / (r * (1 + 0.22 * mnoise.noise(Vector((math.sin(a) * 1.4, 3.0, math.cos(a) * 1.4)) + o)))
        if q > 1:
            return None
        ridge = 1.0 - abs(mnoise.noise(Vector((x / r * 1.9, 0, z / r * 1.9)) + o)) * 2.0
        return h * (1 - q) ** 1.15 * (0.72 + 0.40 * ridge)

    def look(x, y, z, top, hh):
        t = y / h + 0.10 * mnoise.noise(Vector((x * 0.06, y * 0.05, z * 0.06)) + o)
        if snow and t > line:
            return (snow if top or t > line + 0.12 else mix(snow, rock, 0.35)), MATTE
        if t < 0.26:
            return (low if top else mul(low, 0.86)), MATTE
        return (mul(rock, 1.08) if top else mul(rock, 0.92 if int(y / s) % 2 else 1.0)), MATTE
    return field(r * 1.25, s, height, look, -1).geo(low=-99)


def volcano(r=70, h=60, c=(rgb("4f9a4a"), rgb("8f6f74")), lava=True):
    s = max(4.0, round(r / 12.0))
    hot = rgb("ff8a2a")

    def height(x, z):
        a = math.atan2(x, z)
        q = math.hypot(x, z) / (r * (1 + 0.16 * mnoise.noise(Vector((math.sin(a) * 2.2, 0, math.cos(a) * 2.2)))))
        if q > 1:
            return None
        return h * (0.88 if q < 0.13 else min(1.0, (1.12 - q) ** 1.7 * 1.05))

    def look(x, y, z, top, hh):
        q = math.hypot(x, z) / r
        if lava and (q < 0.13 and top or abs(x + s * 0.5) < s * 0.6 and z > 0 and y > h * 0.35):
            return hot, GLOW
        t = y / h
        return (mix(c[0], c[1], t * 1.6) if top else mix(mul(c[0], 0.85), mul(c[1], 0.92), t * 1.6)), MATTE
    q = field(r * 1.2, s, height, look, -1)
    q.c = {p: (tuple(round(v * 12) / 12 for v in k[0]) if k[1] == MATTE else k[0], k[1]) for p, k in q.c.items()}
    return q.geo(low=-99)


def mountain(r=80, h=60, seed=1, c=(rgb("1f6a55"), rgb("5fa06a"))):
    return massif(r, h, seed, c[0], mix(c[0], c[1], 0.7), c[1], 0.62)


def peak(r=90, h=90, seed=1, col=(rgb("7470b4"), rgb("928cc8"))):
    return massif(r, h * 1.12, seed, col[0], col[1], rgb("f4f8ff"), 0.42)


# ============================================================================== JUNGLE
BARK = (rgb("5a3a24"), rgb("8a6240"))
LEAF = (rgb("14663a"), rgb("2f9a3a"), rgb("66b838"))


def jtree(h=16.0, seed=1):
    """Huge forest tree: a trunk two blocks thick, roots, wide flat crowns, vines."""
    rnd = random.Random(seed)
    s = 1.0
    q = Cells(s)
    H = int(h)
    q.box(-1, 1, -1, H, -1, 1, BARK[0])
    for y in range(1, H, 4):
        q.box(-1, 1, y, y + 1, -1, 1, BARK[1])
    for dx, dz in ((1, 0), (-2, -1), (0, 1), (-1, -2)):
        q.box(dx, dx + 1, -1, rnd.randrange(1, 4), dz, dz + 1, BARK[0])
    col = tones(LEAF[0], LEAF[2], 3)
    lump(q, 0, H + 1, 0, 5.4, 2.0, 5.4, col, rnd, 0.15)
    for i in range(3):
        a = i * 2.1 + rnd.random()
        x, z, y = math.sin(a) * 5.0, math.cos(a) * 5.0, H - rnd.uniform(1.5, 4.0)
        lump(q, x, y, z, 3.0, 1.5, 3.0, col, rnd, 0.15)
        for k in range(1, 5):
            q.put(math.floor(x * k / 5), math.floor(y - 1 + (k - 5) * 0.4), math.floor(z * k / 5), BARK[0])
    g = q.geo()
    for i in range(6):  # vines
        a = rnd.random() * 6.28
        x, z = round(math.sin(a) * 4.4), round(math.cos(a) * 4.4)
        L = rnd.uniform(3.0, 7.0)
        g += box(x - 0.12, x + 0.12, H - L, H + 0.5, z - 0.12, z + 0.12, LEAF[1], skip="bt")
    g.cubic = True
    return g


def canopy(seed=1, h=10.0):
    rnd = random.Random(seed)
    q = Cells(1.0)
    H = int(h * 0.62)
    q.box(0, 1, -1, H, 0, 1, BARK[0])
    col = tones(rgb("0f5236"), LEAF[1] if seed % 2 else rgb("5c9a34"), 3)
    lump(q, 0.5, H + 1.6, 0.5, 3.4, 2.6, 3.4, col, rnd, 0.18)
    return q.geo()


def bigleaf(seed=1, size=2.6, n=6):
    """A plant of long leaves: rows of blocks that rise and hang over."""
    rnd = random.Random(seed)
    s = round(size / 6.5 * 8) / 8
    q = Cells(s)
    for j, (dx, dz) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1))[:n]):
        L = rnd.randrange(3, 6) - (dx != 0 and dz != 0)
        c1, c2 = (LEAF[0], LEAF[1]) if j % 2 else (LEAF[1], LEAF[2])
        for k in range(1, L + 1):
            y = min(k, 3) if k < 4 else 6 - k
            q.put(dx * k, y - 1, dz * k, c2 if k > 2 else c1)
            if k < 3:
                q.put(dx * k, max(0, y - 2), dz * k, c1)
    q.box(0, 1, 0, 1, 0, 1, LEAF[0])
    return q.geo((-s / 2, 0, -s / 2))


def vine_clump(seed=1):
    return bush(1.2, seed + 20, (LEAF[1], LEAF[2]))


def fernpalm(h=7.0, seed=1):
    return palm(h, 1.0 + (seed % 3) * 0.5, seed, (LEAF[1], rgb("8fcc3c")), (BARK[0], BARK[1]), size=4.2)


# ================================================================================ SNOW
SNOW, SNOW2 = rgb("f7fbff"), rgb("e4eefc")


def pine(h=9.0, seed=1, tiers=4, n=9, col=(rgb("16514a"), rgb("2f7f62"))):
    """Fir with snow on every tier."""
    s = 0.5 if h < 7 else 0.75 if h < 12 else 1.0
    q = Cells(s)
    H = int(h / s)
    q.box(0, 1, -1, H - 1, 0, 1, rgb("5a3a2c"))
    y = max(2, int(H * 0.18))
    t = 0
    while y < H:
        k = (y - H * 0.18) / (H * 0.82)
        r = max(0, int(round((1 - k) * h * 0.27 / s)))
        for i in range(2):
            rr = r - i
            if rr < 0 or y >= H:
                break
            for x in range(-rr, rr + 1):
                for z in range(-rr, rr + 1):
                    if abs(x) == rr and abs(z) == rr and rr > 0:
                        continue
                    q.put(x, y, z, SNOW if i == 1 or r <= 1 else col[t % 2])
            y += 1
        t += 1
    q.put(0, H, 0, SNOW)
    return q.geo((-s / 2, 0, -s / 2))


def pine_far(h=10.0, seed=1):
    s = h / 7.0
    q = Cells(s)
    a = (rgb("2a5a66"), rgb("34686e"))[seed % 2]
    for y, r in ((0, 0), (1, 2), (2, 1), (3, 1), (4, 0), (5, 0)):
        q.box(-r, r + 1, y, y + 1, -r, r + 1, SNOW2 if y in (2, 5) else a)
    return q.geo((-s / 2, 0, -s / 2))


def snowbank(L=4.0, seed=1):
    rnd = random.Random(seed)
    g = Geo()
    n = 4
    for i in range(n):
        h = (0.6, 0.85, 0.7, 1.0)[(i + seed) % 4]
        w = (0.5, 0.65, 0.55)[(i + seed) % 3]
        g += box(-w, w, -0.7, h, (i / n - 0.5) * L, ((i + 1) / n - 0.5) * L, SNOW if (i + seed) % 2 else SNOW2)
    if seed % 2:
        g += box(-0.62, -0.50, 0, 1.6, -0.06, 0.06, rgb("e8364a"))
        g += box(-0.70, -0.42, 1.6, 1.88, -0.14, 0.14, rgb("ffd98a"), GLOW, skip="")
    g.cubic = True
    return g


def rock_snow(seed=1):
    g = rock(1.0, seed, (rgb("4a4a7a"), rgb("7a76a8")))
    top = max(v.y for v in g.v)
    g.f = [(i, SNOW if g.fc(i).y > top * 0.6 and abs(g.v[i[0]].y - g.v[i[2]].y) < 1e-4 else c, k) for i, c, k in g.f]
    g.cubic = True
    return g


# =============================================================================== CANDY
def cotton_tree(h=7.0, c=rgb("ff9ecb"), seed=1):
    rnd = random.Random(seed)
    s = 0.5
    q = Cells(s)
    H = int(h * 0.72 / s)
    q.box(0, 1, -1, H, 0, 1, rgb("fff0d8"))
    for y in range(0, H, 2):
        q.box(0, 1, y, y + 1, 0, 1, rgb("ff7fa8"))
    col = tones(mul(c, 0.86), mix(c, (1, 1, 1), 0.5), 3)
    r = h * 0.27 / s
    lump(q, 0.5, H + r * 0.6, 0.5, r, r * 0.8, r, col, rnd, 0.12)
    for i in range(2):
        a = i * 3.0 + rnd.random()
        lump(q, 0.5 + math.sin(a) * r * 0.8, H + r * 0.3, 0.5 + math.cos(a) * r * 0.8, r * 0.6, r * 0.55, r * 0.6, col, rnd, 0.12)
    return q.geo((-s / 2, 0, -s / 2))


def gumdrop(r=0.8, c=rgb("ff4f9a")):
    a, b = mul(c, 0.88), mix(c, (1, 1, 1), 0.35)
    g = box(-r, r, -0.4, r * 0.7, -r, r, a, skip="b")
    g += box(-r * 0.68, r * 0.68, r * 0.7, r * 1.3, -r * 0.68, r * 0.68, b)
    g.cubic = True
    return g


def marshmallow(L=3.4, c=rgb("ff9ecb"), seed=1):
    g = Geo()
    for i, col in enumerate((c, WHITE_)):
        z = -L / 2 + L * i / 2
        g += box(-0.62, 0.62, -0.5, 1.0, z + 0.04, z + L / 2 - 0.04, col)
    g.cubic = True
    return g


def gumrow(L=3.4, seed=1, cols=None):
    cols = cols or [rgb(x) for x in ("ff4f9a", "ffc93a", "4ed0ff", "9ce04a", "b678ff", "ff8a3a")]
    g = Geo()
    for i in range(2):
        g += gumdrop(0.70, cols[(seed + i * 3) % 6]).move(0, 0, -L / 2 + L * (i + 0.5) / 2)
    g.cubic = True
    return g


def jelly_hill(r=5.0, h=4.0, c=rgb("c8a0ff")):
    s = 1.0 if r > 3 else 0.5
    col = tones(mul(c, 0.8), mix(c, (1, 1, 1), 0.3), 3)
    return field(r, s, lambda x, z: h * max(0.0, 1 - (math.hypot(x, z) / r) ** 3.0) + 0.01 if math.hypot(x, z) < r else None, lambda x, y, z, top, hh: (col(y / h), MATTE), -1).geo()


def icecream_peak(r=60, h=55, c=rgb("ff9ecb"), seed=1):
    return massif(r, h * 1.15, seed, mul(c, 0.94), c, WHITE_, 0.46)
