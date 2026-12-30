"""Sound of the trailer: music and the sounds of the game at the moments when the game played them.
Runs with the python of Blender (numpy): python.exe tools/kart/trailer/audio.py dist/trailer/edl_play_en.json dist/trailer/sound_play_en.wav
The music is Neon Sign Circuit (climax) by MintoDog, CC0, 160 beats a minute: https://opengameart.org/content/neon-sign-circuit -> dist/trailer/music/neon.ogg"""
import json
import os
import re
import subprocess
import sys

import numpy as np

SR, HERE = 48000, os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
edl = json.load(open(sys.argv[1], encoding="utf-8"))
N = int(edl["frames"] / 60 * SR)
out = np.zeros((N, 2), np.float32)
cache = {}
lua = open(os.path.join(ROOT, "src", "platform", "audio.lua"), encoding="utf-8").read()
LOUD = {m[0]: float(m[1]) for m in re.findall(r"(\w+) = \{ ([\d.]+), [\d.]+", lua)}


def load(path, *cut):
    if path not in cache:
        raw = subprocess.run(["ffmpeg", "-v", "error", *cut, "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
        cache[path] = np.frombuffer(raw, np.float32).reshape(-1, 2)
    return cache[path]


def add(a, at, gain):
    i = int(at * SR)
    if i < 0:
        a, i = a[-i:], 0
    a = a[:N - i]
    if len(a):
        out[i:i + len(a)] += a * gain


def fx(name, at, gain=1.0, speed=1.0, length=None):
    a = load(os.path.join(ROOT, "art", "audio", name + ".ogg"))
    if speed != 1:
        x = np.arange(0, len(a) - 1, speed)
        a = np.stack([np.interp(x, np.arange(len(a)), a[:, c]) for c in (0, 1)], 1).astype(np.float32)
    if length:
        a = a[:int(length * SR)].copy()
        k = min(len(a), int(0.12 * SR))
        a[-k:] *= np.linspace(1, 0, k)[:, None]
    add(a, at, gain * LOUD.get(name, 0.6))


def drone(name, at, length, gain, speed):
    """A loop under a shot, with soft ends."""
    a = load(os.path.join(ROOT, "art", "audio", name + ".ogg"))
    x = (np.arange(int(length * SR)) * speed) % (len(a) - 1)
    a = np.stack([np.interp(x, np.arange(len(a)), a[:, c]) for c in (0, 1)], 1).astype(np.float32)
    k = int(0.05 * SR)
    a[:k] *= np.linspace(0, 1, k)[:, None]
    a[-k:] *= np.linspace(1, 0, k)[:, None]
    add(a, at, gain)


music = load(os.path.join(ROOT, "dist", "trailer", "music", "neon.ogg"))
m = music[int(edl["music"] * SR):][:N].copy()
k = int(1.4 * SR)
m[-k:] *= (np.linspace(1, 0, k) ** 1.5)[:, None]
add(m, 0, 0.62)

QUIET = {"tick": 0.35, "bump": 0.6, "place_up": 0.5}
for c in edl["cuts"]:
    at, end = c["at"] / 60, (c["at"] + c["n"]) / 60
    near = {}
    for t, name, gain, speed in c.get("sounds", []):
        p = at + t - c["from"] / 60
        if p < at - 0.02 or p > end - 0.05 or p - near.get(name, -9) < 0.045:
            continue
        near[name] = p
        fx(name, p, gain * QUIET.get(name, 1.25), speed)
    if c["clip"].startswith(("race", "new", "hook", "knock", "duo")):
        drone("engine", at, c["n"] / 60, 0.16, 1.25)
        drone("wind", at, c["n"] / 60, 0.10, 1.0)
    if c["at"] and not c.get("soft"):
        fx("whoosh", at - 0.12, 0.8, 1.15)
for at, name, gain, speed in edl["extra"]:
    fx(name, at / 60, gain, speed)

raw = sys.argv[2] + ".f32"
out.tofile(raw)
# loud, but nothing over -1 dB
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", raw, "-af",
                "volume=3.2dB,alimiter=limit=0.84:attack=4:release=70:level=false:latency=true,atrim=end_sample=%d" % N, "-c:a", "pcm_s16le", sys.argv[2]], check=True)
os.remove(raw)
