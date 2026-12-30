"""Texture of the water, 512 px, drawn with numpy (use the python inside Blender):

    ../_tools/blender-5.2.6-windows-x64/5.2/python/bin/python.exe tools/kart/textures.py

Slope, height and a net of light, all of it wraps around. The pixel textures of the ground and the blocks: pixels.py.
Writes art/textures/t_waves.png and white.png.
"""
import os
import struct
import sys
import zlib

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
N = 512
Y, X = np.mgrid[0:N, 0:N] / N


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


def waves():
    """Water: slope in rg, height in b, net of light in a."""
    h = noise(5, 201, 3, 0.55) * 0.6 + noise(9, 202, 2) * 0.4
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 6
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 6
    d1, d2, _ = voronoi(7, 203, 0.95)
    w1, w2, _ = voronoi(5, 204, 0.95)
    net = np.maximum(smooth(0.16, 0.0, d2 - d1), smooth(0.13, 0.0, w2 - w1) * 0.8)
    return np.stack([0.5 + gx, 0.5 + gy, 0.5 + h * 0.42, blur(net, 1.2)], -1)


ALL = [waves]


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
