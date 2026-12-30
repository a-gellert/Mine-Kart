"""Sounds made from nothing: the ghost, the sheep, the cannon -> art/audio/*.ogg, .sound and app/audio.go.
../_tools/blender-5.2.6-windows-x64/5.2/python/bin/python.exe tools/kart/synth_audio.py   (needs numpy and ffmpeg)"""
import os
import subprocess

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "art", "audio")
SR = 32000
rnd = np.random.default_rng(5)


def t_(d):
    return np.arange(int(SR * d)) / SR


def env(t, a, d, hold=0.0):
    e = np.minimum(1, t / a)
    return e * np.where(t > hold, np.exp(-(t - hold) / d), 1)


def band(x, f, q):
    """Resonance at f."""
    w = 2 * np.pi * f / SR
    al = np.sin(w) / (2 * q)
    b0, a0, a1, a2 = al, 1 + al, -2 * np.cos(w), 1 - al
    y = np.zeros_like(x)
    x1 = x2 = y1 = y2 = 0.0
    for i, v in enumerate(x):
        o = (b0 * v - b0 * x2 - a1 * y1 - a2 * y2) / a0
        x2, x1, y2, y1 = x1, v, y1, o
        y[i] = o
    return y


def low(x, f):
    k, y, s = 1 - np.exp(-2 * np.pi * f / SR), np.zeros_like(x), 0.0
    for i, v in enumerate(x):
        s += (v - s) * k
        y[i] = s
    return y


def boo():
    """Oo-oo-ooh: a hollow voice that goes up and falls, with a breath and an echo."""
    t = t_(1.15)
    f = 330 + 170 * np.sin(np.pi * np.minimum(1, t / 0.62)) - 120 * np.clip((t - 0.5) / 0.6, 0, 1) + 13 * np.sin(2 * np.pi * 6.2 * t)
    p = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(p) + 0.28 * np.sin(2 * p) + 0.10 * np.sin(3 * p)
    x += 0.5 * band(rnd.normal(0, 1, len(t)), 900, 3)
    x *= env(t, 0.07, 0.22, 0.55)
    y = np.copy(x)
    for d, g in ((0.13, 0.4), (0.26, 0.2)):
        n = int(d * SR)
        y[n:] += x[:-n] * g
    return y


def sheep():
    """Baa: a buzzing throat through two resonances, trembling."""
    out = np.zeros(int(SR * 1.0))
    for at, f0, d, g in ((0.0, 300, 0.62, 1.0), (0.20, 372, 0.55, 0.6)):
        t = t_(d)
        f = f0 * (1 + 0.05 * np.sin(2 * np.pi * 8.5 * t)) * (1.06 - 0.16 * t / d)
        p = np.cumsum(f) / SR
        saw = 2 * (p % 1) - 1
        trem = 0.55 + 0.45 * np.sin(2 * np.pi * 8.5 * t + 0.6)
        x = band(saw, 820, 4) * 1.3 + band(saw, 1750, 6) + band(saw, 2700, 7) * 0.5 + 0.06 * saw
        x *= trem * np.minimum(1, t / 0.03) * np.clip((d - t) / 0.12, 0, 1)
        n = int(at * SR)
        out[n:n + len(x)] += x * g
    return out


def shot():
    """A small cork cannon: a thump, a crack and a whistle of the ball."""
    t = t_(0.5)
    f = 60 + 190 * np.exp(-t / 0.035)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(t, 0.002, 0.10) * 1.3
    x += low(rnd.normal(0, 1, len(t)), 2600) * env(t, 0.001, 0.045) * 1.6
    w = 1500 - 900 * t / 0.5
    x += 0.10 * np.sin(2 * np.pi * np.cumsum(w) / SR) * env(t, 0.05, 0.16)
    return np.tanh(x * 1.6)


def save(name, x):
    x = x / np.abs(x).max() * 10 ** (-1.5 / 20)
    pcm = (x * 32767).astype("<i2").tobytes()
    p = os.path.join(OUT, name + ".ogg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis", "-b:a", "64k", p], input=pcm, check=True)
    open(os.path.join(OUT, name + ".sound"), "w", newline="\n").write('sound: "/art/audio/%s.ogg"\ngroup: "master"\ngain: 1.0\n' % name)
    print(name, os.path.getsize(p), "bytes, %.2f s" % (len(x) / SR))


go = os.path.join(ROOT, "app", "audio.go")
s = open(go, encoding="utf-8").read()
for name, fn in (("boo", boo), ("sheep", sheep), ("shot", shot)):
    save(name, fn())
    if 'id: "%s"' % name not in s:
        s += 'components {\n  id: "%s"\n  component: "/art/audio/%s.sound"\n}\n' % (name, name)
if 'id: "engine2"' not in s:  # the kart of the second player
    s += 'components {\n  id: "engine2"\n  component: "/art/audio/engine.sound"\n}\n'
open(go, "w", encoding="utf-8", newline="\n").write(s)
