"""Tile textures of the ground and the roads, 512 px, drawn with numpy (use the python inside Blender):

    ../_tools/blender-5.2.6-windows-x64/5.2/python/bin/python.exe tools/kart/textures.py [name ...]

Every texture is a height map + colour map shaded from one side, and all of it wraps around.
Writes art/textures/t_<name>.png and prints the mean colour.
"""
import os
import struct
import sys
import zlib

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
N = 512
Y, X = np.mgrid[0:N, 0:N] / N


def hexc(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def noise(freq, seed=1, octaves=1, gain=0.5, aniso=(1.0, 1.0)):
    """Periodic smooth noise, about -1..1."""
    rng = np.random.default_rng(seed)
    out = np.zeros((N, N))
    amp, total = 1.0, 0.0
    for o in range(octaves):
        f = freq * 2 ** o
        spec = np.fft.fft2(rng.standard_normal((N, N)))
        fy = np.fft.fftfreq(N)[:, None] * N / aniso[1]
        fx = np.fft.fftfreq(N)[None, :] * N / aniso[0]
        r = np.sqrt(fx * fx + fy * fy)
        spec *= np.exp(-((r - f) / (f * 0.45)) ** 2)
        a = np.real(np.fft.ifft2(spec))
        out += amp * a / (a.std() + 1e-9)
        total += amp
        amp *= gain
    return out / total / 2.2


def blur(a, s):
    f = np.exp(-2 * (np.pi * s / N) ** 2 * ((np.fft.fftfreq(N)[:, None] * N) ** 2 + (np.fft.fftfreq(N)[None, :] * N) ** 2))
    if a.ndim == 3:
        return np.stack([np.real(np.fft.ifft2(np.fft.fft2(a[..., i]) * f)) for i in range(a.shape[2])], -1)
    return np.real(np.fft.ifft2(np.fft.fft2(a) * f))


def voronoi(n, seed=1, jitter=0.9, sx=1, sy=1):
    """Cells on a jittered n x n grid: distance to the nearest, to the second one, the id."""
    rng = np.random.default_rng(seed)
    nx, ny = int(n * sx), int(n * sy)
    off = (rng.random((ny, nx, 2)) - 0.5) * jitter
    cx, cy = np.floor(X * nx).astype(int), np.floor(Y * ny).astype(int)
    d1, d2, ident = np.full((N, N), 9.0), np.full((N, N), 9.0), np.zeros((N, N), int)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            gx, gy = cx + dx, cy + dy
            o = off[gy % ny, gx % nx]
            px, py = (gx + 0.5 + o[..., 0]) - X * nx, (gy + 0.5 + o[..., 1]) - Y * ny
            d = np.sqrt((px / 1.0) ** 2 + py ** 2)
            near = d < d1
            d2 = np.where(near, d1, np.minimum(d2, d))
            ident = np.where(near, (gy % ny) * nx + gx % nx, ident)
            d1 = np.where(near, d, d1)
    return d1, d2, ident


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * (t[..., None] if np.ndim(t) == 2 else t)


def shade(col, h, depth=1.0, ao=1.0, spec=0.0, soft=6, light=(-0.5, -0.7)):
    """Light from the top left, darker cracks."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * N / 40 * depth
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * N / 40 * depth
    nz = 1 / np.sqrt(gx * gx + gy * gy + 1)
    l = np.array([light[0], light[1], 1.0])
    l /= np.linalg.norm(l)
    d = (-gx * l[0] - gy * l[1] + l[2]) * nz / l[2]
    occ = np.clip((blur(h, soft) - h) * ao, -0.25, 0.8)
    out = col * (np.clip(d, 0.25, 1.7) * (1 - occ))[..., None]
    if spec:
        out = out + (np.clip(d - 1.05, 0, 1) ** 2 * spec)[..., None]
    return out


def sand():
    h = noise(7, 3, aniso=(1, 2.6)) * 0.35 + noise(26, 4, 2) * 0.12
    ripple = np.sin((Y * 11 + noise(3, 5) * 0.22) * 2 * np.pi) * 0.5
    h = h + ripple * 0.32 * smooth(-0.3, 0.8, noise(3, 9))
    c = mix(hexc("e9c07a"), hexc("ffe3a6"), smooth(-0.8, 0.8, h))
    c = mix(c, hexc("d9a861"), smooth(0.55, 1.1, noise(5, 11)) * 0.35)
    out = shade(c, h, 0.32, 0.10, 0.06)
    rng = np.random.default_rng(8)
    return grains(out, rng, 1500, (0.9, 1.12), 1.1)


def grains(img, rng, n, span, r):
    for _ in range(n):
        x, y, k = rng.integers(N), rng.integers(N), rng.uniform(*span)
        rr = max(1, int(r * rng.uniform(0.6, 1.5) + 0.5))
        ys, xs = np.arange(y, y + rr) % N, np.arange(x, x + rr) % N
        img[np.ix_(ys, xs)] *= k
    return img


def blades(n, seed, length, width, palette, base, bend=0.5, angle=0.9):
    """Grass: strokes from dark to light, the later ones on top."""
    rng = np.random.default_rng(seed)
    img = np.tile(base, (N, N, 1)).astype(float)
    img *= (1 + 0.12 * noise(6, seed + 1))[..., None]
    order = np.linspace(0, 1, n)
    for k in order:
        x0, y0 = rng.random(2) * N
        L = length * rng.uniform(0.6, 1.25)
        a = -np.pi / 2 + rng.normal(0, angle)
        b = rng.normal(0, bend)
        steps = int(L)
        t = np.linspace(0, 1, steps)
        ang = a + b * t
        xs, ys = x0 + np.cumsum(np.cos(ang)) , y0 + np.cumsum(np.sin(ang))
        c0 = palette[rng.integers(len(palette))]
        bright = 0.62 + 0.38 * k + rng.uniform(-0.05, 0.05)
        for i in range(steps):
            w = width * (1 - t[i] ** 1.6) + 0.4
            c = c0 * bright * (0.70 + 0.42 * t[i])
            for q in np.arange(-w, w + 0.5, 1.0):
                px, py = int(xs[i] - np.sin(ang[i]) * q) % N, int(ys[i] + np.cos(ang[i]) * q) % N
                img[py, px] = c * (1.10 if q < 0 else 0.92)
    return img


def grass():
    pal = [hexc("63c72e"), hexc("4fb52a"), hexc("86db3c"), hexc("3fa32c")]
    out = blades(5200, 5, 30, 2.3, pal, hexc("2f8a24"))
    return blur(out, 0.45)


def jungle():
    pal = [hexc("3aa83c"), hexc("2b9438"), hexc("66c23f"), hexc("1f7d36")]
    out = blades(3600, 6, 38, 3.6, pal, hexc("1c6b2c"), 0.9, 1.6)
    return blur(out, 0.45)


def asphalt():
    d1, d2, ident = voronoi(84, 4)
    rng = np.random.default_rng(2)
    tone = rng.random(84 * 84)[ident]
    h = smooth(0.6, 0.1, d1) * 0.22 + noise(4, 7, 2) * 0.10
    c = mix(hexc("7b8398"), hexc("8b93a9"), tone)
    c = mix(c, hexc("a9b0c4"), (tone > 0.95).astype(float) * smooth(0.45, 0.2, d1) * 0.8)
    c = mix(c, hexc("6c7489"), smooth(0.0, 1.0, noise(3, 12, 2)) * 0.55)
    return shade(c, h, 0.10, 0.10)


def dirt():
    d1, d2, ident = voronoi(15, 9)
    rng = np.random.default_rng(3)
    keep = (rng.random(225) < 0.30)[ident]
    stone = smooth(0.42, 0.24, d1) * keep
    h = noise(9, 21, 3) * 0.30 + stone * 0.55
    c = mix(hexc("b0713c"), hexc("d79a58"), smooth(-0.7, 0.8, noise(8, 22, 3)))
    c = mix(c, hexc("d9b58a"), stone)
    return shade(c, h, 0.32, 0.30, 0.04)


def trail():
    """Jungle road: packed red earth with two worn ruts, a few flat stones and fallen leaves."""
    d1, d2, ident = voronoi(9, 109, 0.9)
    rng = np.random.default_rng(23)
    keep = (rng.random(81) < 0.22)[ident]
    stone = smooth(0.34, 0.22, d1 + noise(14, 110) * 0.05) * keep
    h = noise(6, 111, 4) * 0.30 + noise(40, 112) * 0.05 + stone * 0.35
    c = mix(hexc("8a4a2c"), hexc("a8623a"), smooth(-0.7, 0.8, noise(4, 113, 3)))
    rut = np.exp(-((np.abs(X % 0.5 - 0.25) - 0.11 + noise(3, 114) * 0.025) / 0.035) ** 2)
    c = mix(c, hexc("7a3d24"), rut * 0.55)
    c = mix(c, hexc("b9925f"), stone * 0.85)
    l1, l2, lid = voronoi(11, 115, 0.9)
    leaf = smooth(0.16, 0.10, l1 + noise(22, 116) * 0.08) * (rng.random(121) < 0.14)[lid]
    c = mix(c, hexc("8d9a30"), leaf)
    return shade(c, h, 0.30, 0.22, 0.03)


def biscuit():
    """The cookie road: baked golden crumbs and small chocolate drops."""
    d1, d2, ident = voronoi(8, 131, 0.85)
    rng = np.random.default_rng(33)
    keep = (rng.random(64) < 0.30)[ident]
    chip = smooth(0.22, 0.15, d1 + noise(14, 132) * 0.03) * keep
    f1, f2, _ = voronoi(9, 133, 0.95)
    crack = smooth(0.05, 0.0, f2 - f1 + noise(20, 134) * 0.02) * smooth(0.0, 0.7, noise(4, 135))
    h = noise(14, 136, 3) * 0.16 + chip * 0.5 - crack * 0.25
    c = mix(hexc("e3a355"), hexc("f7c67c"), smooth(-0.6, 0.8, noise(5, 137, 3)))
    c = mix(c, hexc("c47d35"), crack * 0.7)
    c = mix(c, hexc("8a4a24"), chip)
    return shade(c, h, 0.30, 0.20, 0.08)


def packed():
    """The mountain road: blue packed snow with the marks of tyres."""
    h = noise(7, 141, 3) * 0.22 + noise(45, 142) * 0.05
    c = mix(hexc("7486cc"), hexc("97a8e6"), smooth(-0.8, 0.8, noise(4, 143, 3)))
    rut = np.exp(-((np.abs(X % 0.5 - 0.25) - 0.11 + noise(2, 144) * 0.012) / 0.028) ** 2)
    tread = smooth(-0.2, 0.6, np.sin((Y * 40 + np.abs(X % 0.25 - 0.125) * 34) * 2 * np.pi))
    c = mix(c, hexc("5c6cb4"), rut * (0.45 + 0.4 * tread))
    c = mix(c, hexc("cfdcff"), smooth(0.55, 1.1, noise(9, 145, 2)) * 0.6)
    out = shade(c, h - rut * 0.12, 0.26, 0.16, 0.06)
    rng = np.random.default_rng(41)
    for _ in range(500):
        x, y = rng.integers(N), rng.integers(N)
        out[y, x] = 1.2
    return out


def glaze():
    """Lake ice under the wheels: smooth, with streaks of light, a few cracks and blown snow."""
    c = mix(hexc("6fc4f0"), hexc("a9e4ff"), smooth(-0.9, 0.9, noise(3, 151, 3)))
    streak = smooth(0.35, 0.95, noise(5, 152, 2, aniso=(3, 1)))
    c = mix(c, hexc("e4f8ff"), streak * 0.6)
    d1, d2, _ = voronoi(3, 153, 0.95)
    crack = smooth(0.012, 0.0, d2 - d1 + noise(22, 154) * 0.02) * smooth(0.0, 0.7, noise(4, 155))
    c = mix(c, hexc("ffffff"), crack * 0.8)
    c = mix(c, hexc("f6f9ff"), smooth(0.6, 1.2, noise(7, 156, 3)) * 0.75)
    return shade(c, noise(5, 157) * 0.08, 0.10, 0.08)


def icing():
    """White sugar icing with small sprinkles; the track tints it."""
    h = noise(4, 121, 2) * 0.45 + noise(30, 122) * 0.04
    c = mix(hexc("e6e2ee"), hexc("ffffff"), smooth(-0.7, 0.8, h))
    img, hh = c.copy(), h.copy()
    rng = np.random.default_rng(31)
    pal = [hexc(x) for x in ("ffe05a", "5fd4ff", "ff5f9e", "8fe86a", "b98cff")]
    for _ in range(70):
        x, y, a = rng.random() * N, rng.random() * N, rng.random() * np.pi
        dx, dy = (X * N - x + N / 2) % N - N / 2, (Y * N - y + N / 2) % N - N / 2
        u, v = dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a)
        d = np.sqrt(np.maximum(np.abs(u) - 7, 0) ** 2 + v * v)
        m = smooth(4.4, 3.2, d)
        img = mix(img, pal[rng.integers(len(pal))], m)
        hh = hh + m * 0.3
    return shade(img, hh, 0.22, 0.16, 0.06)


def waffle():
    """Golden waffle squares."""
    n = 6
    fx, fy = X * n % 1, Y * n % 1
    e = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy))
    ridge = smooth(0.17, 0.09, e)
    h = ridge * 0.9 + noise(14, 125, 3) * 0.08
    c = mix(hexc("b96a1e"), hexc("f2b455"), ridge)
    c = mix(c, hexc("d8892e"), smooth(0.1, 0.9, noise(4, 126, 2)) * 0.5)
    return shade(c, h, 0.30, 0.25, 0.10)


def planks(n=4, cols=("c98a4b", "b87638", "dca05c"), seed=5, seam=0.05, nail=True):
    """Boards across the road: the road runs along Y."""
    rng = np.random.default_rng(seed)
    row = np.floor(Y * n).astype(int)
    fy = Y * n - row
    shift = rng.random(n)[row]
    tone = rng.random(n)[row]
    edge = np.minimum(fy, 1 - fy)
    grain = noise(5, seed + 2, 3, 0.6, (1, 9))
    ring = np.sin((fy * 3.2 + grain * 0.55 + shift * 9) * 2 * np.pi)
    h = smooth(0.0, seam, edge) * 0.9 + ring * 0.035 + grain * 0.03
    c = mix(hexc(cols[0]), hexc(cols[1]), tone)
    c = mix(c, hexc(cols[2]), smooth(0.2, 1.0, ring) * 0.35)
    c = mix(c, hexc("4a2a12"), 1 - smooth(0.0, seam * 0.8, edge))
    if nail:
        for x in (0.06, 0.94):
            d = np.sqrt(((X - x) * N) ** 2 + ((fy - 0.5) * N / n) ** 2)
            c = mix(c, hexc("6b4a30"), smooth(6.5, 4.5, d))
            h = h + smooth(7, 3, d) * 0.15
    return shade(c, h, 0.30, 0.25, 0.05)


def wood():
    return planks(4)


def cobble():
    d1, d2, ident = voronoi(7, 31, 0.62)
    e = d2 - d1
    rng = np.random.default_rng(6)
    tone = rng.random(49)[ident]
    dome = smooth(0.02, 0.42, e)
    h = dome * 1.0 + noise(24, 14, 2) * 0.05
    c = mix(hexc("9a9483"), hexc("c9bf9f"), tone)
    c = mix(c, hexc("b7a27a"), smooth(0.4, 1.0, noise(6, 41)) * 0.5)
    moss = smooth(0.24, 0.05, e + noise(9, 15) * 0.06)
    c = mix(c, hexc("5c9a3a"), moss)
    return shade(c, h, 0.42, 0.45, 0.05)


def temple():
    """Big hewn slabs with a carved frame."""
    n = 3
    fx, fy = X * n % 1, (Y * n) % 1
    ix, iy = np.floor(X * n).astype(int), np.floor(Y * n).astype(int)
    rng = np.random.default_rng(12)
    tone = rng.random((n, n))[iy, ix]
    e = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)) + noise(12, 3, 2) * 0.012
    h = smooth(0.0, 0.07, e) - 0.35 * smooth(0.035, 0.0, np.abs(e - 0.17)) + noise(16, 4, 3) * 0.07
    c = mix(hexc("c7b27f"), hexc("e6d3a0"), tone)
    c = mix(c, hexc("8f8a55"), smooth(0.3, 1.0, noise(5, 7, 2)) * 0.45)
    c = mix(c, hexc("5f9340"), smooth(0.05, 0.0, e) * 0.9)
    return shade(c, h, 0.34, 0.35, 0.04)


def snow():
    h = noise(5, 51, 3) * 0.42
    c = mix(hexc("cfe4fb"), hexc("ffffff"), smooth(-0.8, 0.5, h))
    out = shade(c, h, 0.20, 0.10)
    rng = np.random.default_rng(4)
    for _ in range(420):
        x, y = rng.integers(N), rng.integers(N)
        out[y, x] = 1.35
    return out


def ice():
    d1, d2, ident = voronoi(5, 61, 0.95)
    e = d2 - d1
    crack = smooth(0.035, 0.0, e + noise(20, 5) * 0.012)
    f1, f2, _ = voronoi(13, 62, 0.95)
    fine = smooth(0.03, 0.0, f2 - f1) * smooth(0.1, 0.8, noise(4, 63))
    c = mix(hexc("7ccdf2"), hexc("b8ecff"), smooth(-0.8, 0.9, noise(4, 64, 3)))
    c = mix(c, hexc("f4fdff"), np.clip(crack + fine * 0.7, 0, 1) * 0.85)
    gloss = smooth(0.45, 0.9, noise(4, 66, 1, aniso=(1, 3)))
    return shade(mix(c, hexc("e6fbff"), gloss * 0.45), noise(4, 65) * 0.2 - crack * 0.3, 0.2, 0.15)


def cookie():
    d1, d2, ident = voronoi(6, 71, 0.8)
    rng = np.random.default_rng(9)
    keep = (rng.random(36) < 0.42)[ident]
    chip = smooth(0.34, 0.24, d1 + noise(12, 72) * 0.03) * keep
    h = noise(14, 73, 3) * 0.20 + chip * 0.8
    c = mix(hexc("dd9a4e"), hexc("f3bf78"), smooth(-0.6, 0.8, noise(6, 74, 3)))
    c = mix(c, hexc("6b3518"), chip)
    return shade(c, h, 0.32, 0.25, 0.10)


def frosting():
    """Pink icing with sprinkles."""
    h = noise(4, 81, 2) * 0.4
    c = mix(hexc("ff8fc4"), hexc("ffc0de"), smooth(-0.8, 0.9, h))
    img, hh = c.copy(), h.copy()
    rng = np.random.default_rng(10)
    pal = [hexc(x) for x in ("fff27a", "7ae0ff", "ffffff", "a6f07a", "c79bff", "ff6a6a")]
    for _ in range(80):
        x, y, a = rng.random() * N, rng.random() * N, rng.random() * np.pi
        dx, dy = (X * N - x + N / 2) % N - N / 2, (Y * N - y + N / 2) % N - N / 2
        u, v = dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a)
        d = np.sqrt(np.maximum(np.abs(u) - 9, 0) ** 2 + v * v)
        m = smooth(5.2, 3.8, d)
        img = mix(img, pal[rng.integers(len(pal))], m)
        hh = hh + m * 0.35
    return shade(img, hh, 0.26, 0.22, 0.12)


def basalt():
    d1, d2, ident = voronoi(6, 91, 0.9)
    e = d2 - d1
    rng = np.random.default_rng(11)
    tone = rng.random(36)[ident]
    h = smooth(0.0, 0.16, e) * (0.7 + 0.3 * tone) + noise(18, 92, 3) * 0.10
    c = mix(hexc("4a4358"), hexc("6e6480"), tone)
    c = mix(c, hexc("8d7f96"), smooth(0.5, 1.2, noise(9, 93, 2)) * 0.5)
    return shade(c, h, 0.40, 0.40, 0.05)


def rock():
    h = noise(4, 95, 5, 0.55, (1.5, 1)) * 0.8
    d1, d2, _ = voronoi(4, 96, 0.95)
    h = h * 0.6 + smooth(0, 0.3, d2 - d1) * 0.5
    c = mix(hexc("a98f72"), hexc("d9c29c"), smooth(-0.5, 1.0, h))
    return shade(c, h, 0.38, 0.25, 0.04)


def minedirt():
    d1, d2, ident = voronoi(19, 99)
    rng = np.random.default_rng(13)
    keep = (rng.random(361) < 0.45)[ident]
    stone = smooth(0.45, 0.22, d1) * keep
    tone = rng.random(361)[ident]
    h = noise(8, 98, 3) * 0.28 + stone * 0.5
    c = mix(hexc("6f4f49"), hexc("94695a"), smooth(-0.7, 0.8, noise(6, 97, 3)))
    c = mix(c, mix(hexc("8d7c86"), hexc("b8a4a6"), tone), stone)
    return shade(c, h, 0.32, 0.32, 0.05)


def mineroad():
    """Packed earth of the mine: soft ruts along the road, a few small flat stones."""
    d1, d2, ident = voronoi(17, 101, 0.9)
    rng = np.random.default_rng(21)
    keep = (rng.random(289) < 0.10)[ident]
    stone = smooth(0.40, 0.26, d1) * keep
    h = noise(7, 102, 3) * 0.22 + stone * 0.10
    c = mix(hexc("8a6258"), hexc("a2766a"), smooth(-0.8, 0.8, noise(5, 103, 3)))
    ruts = smooth(0.4, 1.0, noise(4, 104, 2, aniso=(1, 6)))
    c = mix(c, hexc("6e4c48"), ruts * 0.5)
    c = mix(c, hexc("b38e86"), stone * 0.45)
    return shade(c, h, 0.22, 0.18, 0.03)


def lavarock():
    """Dark stones of the crater with a few hot seams."""
    d1, d2, ident = voronoi(5, 111, 0.9)
    e = d2 - d1 + noise(14, 112, 2) * 0.02
    rng = np.random.default_rng(22)
    tone = rng.random(25)[ident]
    h = smooth(0.0, 0.2, e) * (0.7 + 0.3 * tone) + noise(14, 113, 3) * 0.14
    c = mix(hexc("46324f"), hexc("6a4a66"), tone)
    c = mix(c, hexc("80586c"), smooth(0.4, 1.2, noise(9, 114, 2)) * 0.5)
    out = shade(c, h, 0.38, 0.35, 0.05)
    hot = smooth(0.09, 0.0, e) * smooth(0.0, 0.9, noise(3, 115, 2))
    out = mix(out, hexc("ff6a1c"), hot)
    return mix(out, hexc("ffc440"), smooth(0.6, 1.0, hot))


def wetroad():
    """Wet asphalt at night: a fine calm grain, puddles with long soft streaks of coloured light."""
    d1, d2, ident = voronoi(84, 120)
    tone = np.random.default_rng(23).random(84 * 84)[ident]
    wet = smooth(0.0, 0.6, noise(3, 121, 2, aniso=(1, 3)))
    h = smooth(0.6, 0.1, d1) * 0.07 * (1 - wet)
    c = mix(hexc("5f6290"), hexc("676a9a"), tone)
    c = mix(c, hexc("4b4e80"), wet * 0.8)
    for seed, col, amp in ((123, "c46ad8", 0.42), (124, "55b8e8", 0.42), (125, "a9acee", 0.35)):
        streak = smooth(0.25, 1.0, noise(7, seed, 2, aniso=(1, 7))) * wet
        c = mix(c, hexc(col), streak * amp)
    return shade(c, h, 0.08, 0.05)


def neon():
    """Dark polished panels, thin bright seams come from geometry."""
    n = 4
    fx, fy = X * n % 1, Y * n % 1
    e = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy))
    ix, iy = np.floor(X * n).astype(int), np.floor(Y * n).astype(int)
    tone = np.random.default_rng(14).random((n, n))[iy, ix]
    h = smooth(0.0, 0.035, e) * 0.6
    c = mix(hexc("3a3f78"), hexc("4c5296"), tone)
    c = mix(c, hexc("6d74c2"), smooth(0.6, 1.1, (fx + fy) * 0.7) * 0.35)
    c = mix(c, hexc("23264f"), 1 - smooth(0.0, 0.03, e))
    return shade(c, h, 0.22, 0.2, 0.10)


def city():
    """Paving of the night city."""
    n = 6
    row = np.floor(Y * n).astype(int)
    fx = (X * n / 2 + (row % 2) * 0.5) % 1
    fy = Y * n % 1
    e = np.minimum(np.minimum(fx, 1 - fx) * 2, np.minimum(fy, 1 - fy))
    ident = (np.floor((X * n / 2 + (row % 2) * 0.5) % (n / 2)).astype(int) + row * 7) % 97
    tone = np.random.default_rng(15).random(97)[ident]
    h = smooth(0.0, 0.08, e) * 0.7 + noise(30, 16) * 0.05
    c = mix(hexc("5a5688"), hexc("7571a8"), tone)
    return shade(c, h, 0.26, 0.28)


def waves():
    """Water: slope in rg, height in b, net of light in a."""
    h = noise(5, 201, 3, 0.55) * 0.6 + noise(9, 202, 2) * 0.4
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 6
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 6
    d1, d2, _ = voronoi(7, 203, 0.95)
    w1, w2, _ = voronoi(5, 204, 0.95)
    net = np.maximum(smooth(0.16, 0.0, d2 - d1), smooth(0.13, 0.0, w2 - w1) * 0.8)
    return np.stack([0.5 + gx, 0.5 + gy, 0.5 + h * 0.42, blur(net, 1.2)], -1)


ALL = [waves, sand, grass, jungle, asphalt, dirt, trail, packed, glaze, biscuit, icing, waffle, wood, cobble, temple, snow, ice, cookie, frosting, basalt, rock, minedirt, neon, city, mineroad, lavarock, wetroad]


def write_png(path, a):
    h, w, c = a.shape
    rows = np.empty((h, 1 + w * c), np.uint8)
    rows[:, 0] = 1
    flat = a.reshape(h, w * c).astype(np.int16)
    sub = flat.copy()
    sub[:, c:] -= flat[:, :-c]
    rows[:, 1:] = (sub & 255).astype(np.uint8)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2 if c == 3 else 6, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(rows.tobytes(), 9)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    only = sys.argv[1:]
    out = os.path.join(ROOT, "art", "textures")
    os.makedirs(out, exist_ok=True)
    for fn in ALL:
        if only and fn.__name__ not in only:
            continue
        a = np.clip(fn(), 0, 1)
        write_png(os.path.join(out, "t_%s.png" % fn.__name__), (a * 255 + 0.5).astype(np.uint8))
        print(fn.__name__, np.round(a.reshape(-1, a.shape[-1]).mean(0), 3), flush=True)
    if not only:
        write_png(os.path.join(out, "white.png"), np.full((8, 8, 3), 255, np.uint8))
