"""Pixel textures of the block world, drawn with numpy (use the python inside Blender):

    ../_tools/blender-5.2.6-windows-x64/5.2/python/bin/python.exe tools/kart/pixels.py [--sheet=file.png]

A block of the ground is 2 m and 16 pixels, a texture of the ground or the road is two blocks: 32 x 32.
  art/textures/t_<name>.png   ground and roads
  art/textures/s_<name>.png   side of the upper block (32 x 16)
  art/textures/d_<name>.png   side of the blocks below (32 x 16)
  art/textures/blocks.png     blocks of the karts: cells of 32 px, a tile of 16 px in the middle, the rest repeats its edge.
                              The order of the tiles is in src/data/gen/tiles.lua.
"""
import os
import re
import struct
import sys
import zlib

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TEX = os.path.join(ROOT, "art", "textures")


def hx(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def near(v, h, w):
    return np.roll(np.roll(v, h, 0), w, 1)


def field(h, w, seed, blob=0.5, r=1):
    """Random numbers 0..1 with an even spread; blob: how much they come in patches."""
    rng = np.random.default_rng(seed)
    a = rng.random((h, w))
    b = rng.random((h, w))
    for _ in range(r):
        b = sum(near(b, i, j) * q for i, j, q in ((0, 0, 2), (1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1))) / 6
    b = b.ravel().argsort().argsort().reshape(h, w) / (h * w)
    v = a * (1 - blob) + b * blob
    return v.ravel().argsort().argsort().reshape(h, w) / (h * w)


def speck(cols, seed, h=32, w=32, weights=None, blob=0.5, r=1):
    """Patches and dots of a few colours."""
    v = field(h, w, seed, blob, r)
    q = np.cumsum(weights or [1] * len(cols)).astype(float)
    q /= q[-1]
    return np.array([hx(c) for c in cols])[np.minimum(np.searchsorted(q, v), len(cols) - 1)]


def dots(img, cols, n, seed, size=(1, 1)):
    rng = np.random.default_rng(seed)
    h, w = img.shape[:2]
    for _ in range(n):
        y, x = rng.integers(0, h), rng.integers(0, w)
        c = hx(cols[rng.integers(0, len(cols))])
        for i in range(size[0]):
            for j in range(size[1]):
                img[(y + i) % h, (x + j) % w] = c
    return img


def bevel(img, k=0.16, x0=0, y0=0, w=None, h=None, dark=None):
    """Light upper left edge, dark lower right one."""
    h, w = h or img.shape[0], w or img.shape[1]
    d = k if dark is None else dark
    s = img[y0:y0 + h, x0:x0 + w]
    s[0, :] = s[0, :] * (1 - k) + 255 * k
    s[:, 0] = s[:, 0] * (1 - k) + 255 * k
    s[-1, :] *= 1 - d
    s[:, -1] *= 1 - d
    return img


def art(rows, pal, base=None):
    """Picture from letters; a dot leaves the base."""
    out = np.array(base, float) if base is not None else np.zeros((len(rows), len(rows[0]), 3))
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != ".":
                out[y, x] = hx(pal[c])
    return out


# ============================================================================ GROUND
def bricks(cols, line, seed, bw=8, bh=4, h=32, w=32, blob=0.3, shift=None):
    """Rows of bricks: every brick has its own tone."""
    rng = np.random.default_rng(seed)
    img = speck(cols, seed, h, w, blob=blob)
    for r in range(h // bh):
        off = (shift if shift is not None else bw // 2) * (r % 2)
        for c in range(w // bw):
            k = rng.uniform(0.90, 1.10)
            for x in range(bw):
                xx = (c * bw + off + x) % w
                img[r * bh:(r + 1) * bh, xx] *= k
            img[r * bh, [(c * bw + off + x) % w for x in range(bw)]] *= 1.08
            img[r * bh:(r + 1) * bh, (c * bw + off + bw - 1) % w] = hx(line)
        img[(r + 1) * bh - 1, :] = hx(line)
    return img


def planks(cols, line, seed, h=32, w=32, ph=8):
    rng = np.random.default_rng(seed)
    img = np.zeros((h, w, 3))
    for r in range(h // ph):
        base = hx(cols[rng.integers(0, len(cols))])
        v = rng.random((ph, w))
        for _ in range(3):
            v = (v + np.roll(v, 1, 1) + np.roll(v, 2, 1)) / 3  # grain along the plank
        v = (v - v.mean()) / (v.std() + 1e-6)
        img[r * ph:(r + 1) * ph] = base * (1 + 0.055 * np.clip(np.round(v), -2, 2))[..., None]
        img[(r + 1) * ph - 1] = hx(line)
        x = (rng.integers(0, w // 8) * 8 + 4) % w
        img[r * ph:(r + 1) * ph - 1, x] = hx(line)
        img[r * ph] *= 1.07
        for q in (x + 2, x - 2):
            img[r * ph + 2, q % w] = hx(line)
    return img


def cracks(img, color, n, seed, L=9):
    rng = np.random.default_rng(seed)
    h, w = img.shape[:2]
    for _ in range(n):
        y, x = rng.integers(0, h), rng.integers(0, w)
        dy, dx = rng.choice([-1, 1]), rng.choice([-1, 1])
        for _ in range(L):
            img[y % h, x % w] = hx(color)
            if rng.random() < 0.5:
                x += dx
            else:
                y += dy
    return img


def scales(cols, line, seed, n=6, h=32, w=32):
    """Cobbles: cells around random points."""
    rng = np.random.default_rng(seed)
    p = np.stack([rng.random(n) * h, rng.random(n) * w], 1)
    y, x = np.mgrid[0:h, 0:w]
    d = np.stack([np.hypot((y - a + h / 2) % h - h / 2, (x - b + w / 2) % w - w / 2) for a, b in p])
    i = d.argmin(0)
    s = np.sort(d, 0)
    tone = rng.uniform(0.88, 1.12, n)
    img = speck(cols, seed + 1, h, w, blob=0.4) * tone[i][..., None]
    img[(s[1] - s[0]) < 1.0] = hx(line)
    return img


def ground():
    G = {}
    G["grass"] = speck(["3f8f22", "4a9e29", "58ad30", "6abd3c", "378020"], 1, weights=[3, 4, 3, 1.2, 1.3], blob=0.45)
    G["jungle"] = dots(speck(["1f6b28", "28792c", "338a33", "419b3a", "1a5c26"], 2, weights=[3, 4, 3, 1.4, 1.6], blob=0.5), ["63b545"], 10, 5)
    G["sand"] = dots(speck(["e6cd8e", "ddc183", "efd99e", "d3b577"], 3, weights=[4, 3, 2.4, 1], blob=0.42), ["f7e8b8"], 16, 2)
    G["rock"] = speck(["b99f7c", "c7ae8a", "aa9070", "d3bc98", "97805f"], 4, weights=[4, 3, 2.5, 1.5, 0.8], blob=0.62)
    G["snow"] = speck(["f2f7fd", "e6eefa", "fbfdff", "dae5f6"], 5, weights=[4, 3, 3, 1], blob=0.55)
    G["icing"] = dots(speck(["f7eef5", "f1e2ee", "fdf6fb", "ead6e6"], 6, weights=[4, 3, 3, 1], blob=0.55), ["ff8fc0", "8fd8ff", "ffe07a", "a6f0a0"], 26, 8)
    G["lavarock"] = speck(["543a54", "62445f", "47304a", "71506a", "3a2740"], 7, weights=[4, 3, 3, 1.3, 1.6], blob=0.6)
    G["basalt"] = speck(["564b63", "62566f", "4a4057", "70647c"], 8, weights=[4, 3, 3, 1.2], blob=0.6)
    c = speck(["5e5d8e", "676697", "555484"], 9, blob=0.4)
    for y in (0, 16):
        for x in (0, 16):
            bevel(c, 0.10, x, y, 16, 16, 0.20)
    G["city"] = c
    n = speck(["3d4683", "454f90", "363f78"], 10, blob=0.4)
    n[15::16, :] = hx("5bd0ff")
    n[:, 15::16] = hx("5bd0ff")
    G["neon"] = n
    # roads
    a = dots(speck(["7d8194", "858a9d", "777b8e", "8f94a6"], 11, weights=[4, 4, 2.5, 1.2], blob=0.30), ["a2a7b8", "686c7f"], 26, 3)
    G["asphalt"] = a
    G["wood"] = planks(["bf8345", "b67a3f", "c98d4e", "ae7239"], "83532a", 12)
    G["biscuit"] = dots(scales(["e3aa60", "dda258", "ebb56e"], "c98a45", 13, 7), ["7a4522"], 14, 4, (2, 2))
    w = speck(["c98a38", "c2822f", "d19342"], 14, blob=0.3)
    for q in range(0, 32, 8):
        w[q:q + 2, :] = hx("e8b060")
        w[:, q:q + 2] = hx("e8b060")
        w[(q + 2) % 32, :] *= 0.82
        w[:, (q + 2) % 32] *= 0.82
    G["waffle"] = w
    G["trail"] = dots(speck(["945431", "8a4c2b", "a0603a", "7f4427"], 15, weights=[4, 3, 2.5, 1.5], blob=0.55), ["b98a62", "6d3a20"], 20, 6)
    G["temple"] = bricks(["c1b07e", "b8a675", "cbbb8b"], "8d7f58", 16, 16, 8)
    G["mineroad"] = scales(["976b65", "8d625d", "a3766f"], "6b4646", 17, 12)
    G["packed"] = speck(["7f94d6", "8a9fde", "7489cc", "98ace6"], 18, weights=[4, 3, 2.5, 1.2], blob=0.62)
    g = speck(["8fd5f7", "9bdcfa", "84cbf2"], 19, weights=[5, 3, 2], blob=0.7)
    G["glaze"] = cracks(g, "c9f0ff", 6, 3, 11)
    G["wetroad"] = dots(speck(["5f5f8c", "666794", "585883", "70719f"], 20, weights=[4, 4, 2.5, 1], blob=0.35), ["8c8dbb"], 14, 7)
    # the desert, the castle, the farm, the islands in the sky
    G["dune"] = dots(speck(["e9b768", "e0ab5a", "f1c67c", "d69e4f"], 51, weights=[4, 3, 2.4, 1], blob=0.50), ["f8d998"], 14, 5)
    q = speck(["c7673f", "ba5c39", "d4784b", "a94f33"], 52, weights=[4, 3, 2.4, 1.2], blob=0.62)
    G["mesa"] = q
    G["sandroad"] = dots(speck(["cf9a58", "c58f4f", "daa866", "b98446"], 53, weights=[4, 3, 2.5, 1.3], blob=0.55), ["e8c083", "a87339"], 18, 6)
    q = speck(["e3c48a", "dcba7e", "ebcf98"], 54, blob=0.4)
    for y in (0, 16):
        for x in (0, 16):
            bevel(q, 0.14, x, y, 16, 16, 0.22)
    G["slabs"] = q
    G["gloom"] = dots(speck(["4d6a66", "456059", "587870", "3b5350", "62567c"], 55, weights=[4, 3, 2, 1.4, 1.2], blob=0.52), ["8fb48c", "7a5a9c"], 14, 9)
    G["darkrock"] = speck(["5b5878", "656284", "504d6c", "716e92"], 56, weights=[4, 3, 3, 1.2], blob=0.6)
    G["cobbles"] = scales(["77759a", "6e6c90", "8280a6"], "4a4868", 57, 12)
    G["carpet"] = bricks(["6d6890", "655f88", "767199"], "4c476c", 58, 16, 8)
    G["straw"] = dots(speck(["c9b24a", "bea53f", "d6c05c", "b39836", "a8ad48"], 59, weights=[4, 3, 2.6, 1.4, 1.2], blob=0.5), ["ecd980", "e58a3a"], 20, 4)
    q = speck(["8a5a34", "7f502d", "95643c", "71472a"], 60, weights=[4, 3, 2.5, 1.5], blob=0.55)
    G["soil"] = q
    G["farmroad"] = dots(speck(["b98a5a", "af8050", "c49766", "a17346"], 61, weights=[4, 3, 2.5, 1.4], blob=0.55), ["d9b483", "8d6238", "dcb84e"], 24, 7)
    G["meadow"] = dots(speck(["62c46a", "56b861", "74d078", "4aa858"], 62, weights=[4, 3, 2.5, 1.2], blob=0.45), ["fff2b0", "ff9ad0", "ffffff"], 20, 8)
    G["marble"] = speck(["dfe4f6", "d3daf1", "eaeefb", "c4cdea"], 63, weights=[4, 3, 2.5, 1.2], blob=0.62)
    q = speck(["e7ecfa", "dde4f6", "f1f4fd"], 64, blob=0.4)
    for y in (0, 16):
        for x in (0, 16):
            bevel(q, 0.10, x, y, 16, 16, 0.16)
    q[[0, 16]] = hx("a9b9ea")
    q[:, [0, 16]] = hx("a9b9ea")
    G["skyroad"] = q
    q = np.zeros((32, 32, 3))
    for j, c in enumerate(["ff5a6a", "ff9a3c", "ffd83c", "5fdc6a", "3fb8ff", "6a7cff", "c06aff", "ff7ac8"]):
        q[:, j * 4:j * 4 + 4] = speck([c, c], 65 + j, 32, 4, blob=0.3)
    q *= speck(["ffffff", "f0f0f0", "e4e4e4"], 80, blob=0.4) / 255.0
    q[::8] *= 0.93
    G["rainbow"] = q
    G["white"] = speck(["ffffff", "f3f4f6", "e9ebee"], 21, weights=[5, 3, 1.4], blob=0.35)
    # what nobody drives on, for props and later use
    G["cobble"] = scales(["89956c", "7e8a62", "95a178"], "5e694a", 22, 11)
    return G


def fringe(top, below, seed, lo=3, hi=6):
    """Side of the upper block: the colour of the top hangs down in teeth."""
    rng = np.random.default_rng(seed)
    out = np.array(below)
    d = rng.integers(lo, hi + 1, 32)
    for x in range(32):
        k = d[x]
        out[:k, x] = top[:k, x]
        out[k - 1, x] *= 0.86
        out[k, x] *= 0.80
    return out


def sides(G):
    S, D = {}, {}
    dirt = lambda s, c: dots(speck(c, s, 16, 32, weights=[4, 3, 3, 1.5], blob=0.5), [c[2], c[3]], 9, s, (1, 2))
    earth = dirt(31, ["8f6038", "83562f", "9c6c42", "6f4726"])
    D["beach"] = earth
    S["grass"] = fringe(G["grass"], earth, 32)
    S["sand"] = speck(["e0c686", "d6b979", "e9d294", "ccad6c"], 33, 16, 32, weights=[4, 3, 2.4, 1.2], blob=0.45)
    S["sand"][12:14] *= 0.93
    D["jungle"] = dirt(34, ["6e5233", "64492c", "7b5e3d", "533b22"])
    S["jungle"] = fringe(G["jungle"], D["jungle"], 35, 4, 8)
    S["rock"] = speck(["b09673", "bda482", "a08766", "8c7454"], 36, 16, 32, weights=[4, 3, 2.5, 1.2], blob=0.62)
    # candy: icing over sponge cake with jam
    cake = speck(["e8b878", "e0ae6c", "f0c488", "d49c58"], 37, 16, 32, weights=[4, 3, 3, 1.4], blob=0.35)
    cake[9:11] = speck(["f0608a", "e24c78"], 38, 2, 32)
    D["candy"] = cake
    S["icing"] = fringe(G["icing"], cake, 39, 4, 9)
    D["snow"] = speck(["6c6aa8", "7674b2", "605e9b", "8280be"], 40, 16, 32, weights=[4, 3, 3, 1.4], blob=0.6)
    S["snow"] = fringe(G["snow"], D["snow"], 41, 4, 8)
    D["mine"] = speck(["4a3049", "553853", "402841", "64435f"], 42, 16, 32, weights=[4, 3, 3, 1.4], blob=0.6)
    S["lavarock"] = speck(["573c57", "644661", "4b334e", "74526c"], 43, 16, 32, weights=[4, 3, 3, 1.4], blob=0.55)
    S["basalt"] = speck(["5a4f67", "665a73", "4e445b", "746880"], 44, 16, 32, weights=[4, 3, 3, 1.4], blob=0.55)
    D["neon"] = bricks(["474a80", "4e518a", "404376"], "2f3160", 45, 16, 8, 16, 32)
    S["city"] = bricks(["5a5a8c", "626296", "525282"], "3c3c6c", 46, 16, 8, 16, 32)
    s = np.array(S["city"])
    s[2:4] = hx("5bd0ff")
    S["neon"] = s
    S["dune"] = speck(["dba756", "cf9a4a", "e5b566", "c28c40"], 71, 16, 32, weights=[4, 3, 2.4, 1.2], blob=0.5)
    q = speck(["c0613c", "b35737", "cc7048"], 72, 16, 32, weights=[4, 3, 2], blob=0.6)
    q[3:5] = speck(["e0935c", "d8874f"], 73, 2, 32)
    q[10:12] = speck(["96432e", "8d3d2b"], 74, 2, 32)
    S["mesa"] = q
    D["desert"] = np.array(q)
    D["castle"] = speck(["474464", "504d70", "3d3a58", "5b587c"], 75, 16, 32, weights=[4, 3, 3, 1.4], blob=0.6)
    S["gloom"] = fringe(G["gloom"], D["castle"], 76, 4, 8)
    S["darkrock"] = speck(["55526f", "5f5c7c", "4a4763", "6b6888"], 77, 16, 32, weights=[4, 3, 3, 1.4], blob=0.55)
    D["farm"] = dirt(78, ["7c5030", "714728", "885c38", "5f3b22"])
    S["straw"] = fringe(G["straw"], D["farm"], 79, 3, 7)
    S["soil"] = np.array(D["farm"])
    D["sky"] = speck(["b9a5d8", "ad98ce", "c6b4e2", "9a86be"], 80, 16, 32, weights=[4, 3, 3, 1.4], blob=0.6)
    S["meadow"] = fringe(G["meadow"], D["sky"], 81, 4, 9)
    S["marble"] = speck(["cfd5ee", "c2c9e6", "dbe0f4", "b2bbdd"], 82, 16, 32, weights=[4, 3, 3, 1.4], blob=0.6)
    return S, D


# =============================================================================== KARTS
STEEL = ["8d95a8", "98a0b3", "828a9d", "a6aec0"]


def tiles():
    """name -> 16 x 16 x 3. Paint tiles are almost white: the colour comes from the vertices."""
    T = {}
    n16 = lambda c, s, w=None, b=0.4: speck(c, s, 16, 16, w, b)
    p = n16(["f4f4f6", "ececf0", "fbfbfc", "e2e3e8"], 1, [5, 3, 3, 1], 0.4)
    T["paint"] = bevel(np.array(p), 0.35, dark=0.13)
    q = bevel(np.array(p), 0.35, dark=0.13)      # a panel with rivets
    q[3:13, 3:13] *= 0.955
    for y, x in ((2, 2), (2, 13), (13, 2), (13, 13)):
        q[y, x] = hx("9aa0b0")
        q[y - 1, x - 1] = 255
    T["panel"] = q
    f = n16(STEEL, 3, [4, 3, 3, 1.2])
    f = bevel(f, 0.28, dark=0.26)
    for y, x in ((3, 3), (3, 12), (12, 3), (12, 12)):
        f[y, x] = hx("5d6476")
        f[y - 1, x] = hx("c9d0de")
    T["frame"] = f
    d = bevel(n16(["3b4054", "424860", "353a4c", "4b5169"], 4, [4, 3, 3, 1]), 0.18, dark=0.3)
    T["dark"] = d
    # seat: stitched leather
    s = bevel(n16(["c23a3a", "b43232", "cd4545", "a62b2b"], 5, [4, 3, 3, 1]), 0.22, dark=0.25)
    s[:, 5] *= 0.8
    s[:, 10] *= 0.8
    s[1::3, 6] = hx("f2b0a0")
    T["seat"] = s
    # engine blocks: three stages
    for k, (c, rim, hot) in enumerate(((["6b7286", "747b90", "61687b"], "a9b1c4", "ff9a2e"), (["c0803a", "cb8c45", "b27433"], "ffd98a", "ffe14a"), (["2fb5c4", "3cc4d2", "28a5b4"], "c4fbff", "ff5ad0"))):
        e = n16(c, 6 + k, None, 0.3)
        e[1::3] *= 0.70
        e[2::3] *= 1.10
        e[:2] = e[-2:] = hx(rim)
        e[:, :2] = e[:, -2:] = hx(rim)
        e[-1] *= 0.7
        e[:, -1] *= 0.8
        e[6:10, 6:10] = hx("2a2d3a")
        e[7:9, 7:9] = hx(hot)
        T["engine%d" % k] = e
    x = bevel(n16(["b4bccd", "a8b0c2", "c2cad9"], 9), 0.4, dark=0.35)
    x[4:12, 4:12] = hx("6f778b")
    x[5:11, 5:11] = hx("262936")
    T["pipe"] = x
    g = np.array(d)
    g[2:14, 2:14] = hx("1c1f2b")
    for i in range(3, 14, 3):
        g[2:14, i] = hx("9aa3b6")
    T["grille"] = g
    l = np.tile(hx("fff2b8"), (16, 16, 1))
    l[:2] = l[-2:] = l[:, :2] = l[:, -2:] = hx("d8b65a")
    l[4:8, 4:8] = 255
    T["lamp"] = l
    r = np.tile(hx("ff3b3b"), (16, 16, 1))
    r[:2] = r[-2:] = r[:, :2] = r[:, -2:] = hx("8e1620")
    r[4:7, 4:9] = hx("ffb0a0")
    T["tail"] = r
    # ------------------------------------------------ what the player builds with
    w = planks(["c08a4c", "b47e42", "cc9758"], "7d5228", 21, 16, 16, 4)
    T["wood"] = w
    y, xx = np.mgrid[0:16, 0:16]
    rr = np.maximum(abs(y - 7.5), abs(xx - 7.5))
    t = np.where((rr.astype(int) % 2 == 0)[..., None], hx("cf9c5e"), hx("b17c42"))
    t[rr > 7] = hx("6b4524")
    T["wood_top"] = t
    s = scales(["8b8f9c", "9599a6", "80848f"], "5c606c", 22, 9, 16, 16)
    T["stone"] = s
    i = bevel(n16(["d3d9e4", "dde3ed", "c8cfdc"], 23, None, 0.6), 0.6, dark=0.22)
    i[7] *= 0.88
    i[8] = i[8] * 0.6 + 100
    for a, b in ((3, 3), (3, 12), (12, 3), (12, 12)):
        i[a, b] = hx("8f98aa")
    T["iron"] = i
    o = n16(["241a3c", "2d2149", "1b132f", "3d2c63"], 24, [4, 3, 3, 1.3], 0.65)
    o = dots(o, ["7a55c8", "5b3fa0"], 9, 3)
    T["obsidian"] = bevel(o, 0.10, dark=0.2)
    sl = np.tile(hx("63d63a"), (16, 16, 1))
    sl *= (0.93 + 0.12 * field(16, 16, 25, 0.8))[..., None]
    sl[0] = sl[-1] = sl[:, 0] = sl[:, -1] = hx("46ad28")
    sl[4:12, 4:12] = hx("4cc02c")
    sl[5:11, 5:11] = hx("86ee58")
    sl[2, 2:6] = hx("d2ffb8")
    sl[3, 2] = hx("d2ffb8")
    T["slime"] = sl
    tn = np.tile(hx("e23a30"), (16, 16, 1))
    for q in range(0, 16, 4):
        tn[:, q] = hx("a8201c")
        tn[:, q + 1] = hx("f4695a")
    tn[5:11] = hx("fbf4e4")
    tn[5] = tn[10] = hx("cfc4ac")
    fl = ["................", "................", "................", "................", "................", "................",
          "......k..k......", ".....kkkkkk.....", "......k..k......", "................"]
    tn = art(["................"] * 6 + ["...k..kk..k.....", "..kkk.kk.kkk....", "...k..kk..k.....", "................"] + ["................"] * 6, {"k": "2a2220"}, tn)
    T["dynamite"] = tn
    tt = np.tile(hx("d8352c"), (16, 16, 1))
    for a in range(0, 16, 4):
        for b in range(0, 16, 4):
            tt[a:a + 3, b:b + 3] = hx("f05a4a")
            tt[a + 1, b + 1] = hx("fbf4e4")
    tt[6:10, 6:10] = hx("3a2a22")
    tt[7:9, 7:9] = hx("ffd84a")
    T["dynamite_top"] = tt
    ic = n16(["8fdcff", "9fe4ff", "80d0f8"], 26, [4, 3, 2], 0.7)
    ic = bevel(ic, 0.55, dark=0.12)
    for k in range(5):
        ic[4 + k, 10 - k] = hx("e6fbff")
        ic[9 + k // 2, 12 - k // 2] = hx("d4f5ff")
    T["ice"] = ic
    sp = np.array(T["stone"]) * 0.62
    for a, b, c in ((3, 4, 0), (4, 11, 1), (10, 3, 1), (11, 10, 0), (7, 7, 0)):
        sp[a - 1:a + 2, b] = sp[a, b - 1:b + 2] = hx("ff3a52" if c else "ff7a3a")
        sp[a, b] = hx("ffe9a0")
    T["spark"] = sp
    go = bevel(n16(["ffd23a", "ffdc58", "f5c224"], 27, None, 0.65), 0.6, dark=0.24)
    go[3:5, 3:9] = hx("fff3b0")
    go[11, 6:13] = hx("d99a14")
    T["gold"] = go
    m = bevel(n16(["5a6176", "636a80", "50576b"], 28), 0.25, dark=0.3)
    gear = ["......gggg......", "..gg.gggggg.gg..", "..gggggggggggg..", "...gggggggggg...", ".gggggkkkkggggg.", ".ggggkkookkgggg.", "..gggkoyyokggg..", "ggggkkoyyokkgggg",
            "ggggkkoyyokkgggg", "..gggkoyyokggg..", ".ggggkkookkgggg.", ".gggggkkkkggggg.", "...gggggggggg...", "..gggggggggggg..", "..gg.gggggg.gg..", "......gggg......"]
    T["motor"] = art(gear, {"g": "ffb02e", "k": "2b2e3b", "o": "ff7a1e", "y": "fff0a0"}, m)
    mt = np.array(m)
    for q in (3, 6, 9, 12):
        mt[2:14, q] = hx("2b2e3b")
        mt[2:14, q - 1] = hx("ff9a2e") if q % 6 == 0 else hx("8c95ab")
    T["motor_top"] = mt
    pi = np.array(T["stone"])
    pi[:5] = planks(["c08a4c", "b47e42"], "7d5228", 29, 8, 16, 4)[:5]
    pi[5] = hx("4c505b")
    pi[6:14, 6:10] = hx("d3d9e4")
    pi[6:14, 9] = hx("9aa3b6")
    T["piston"] = pi
    pt = planks(["c08a4c", "b47e42", "cc9758"], "7d5228", 30, 16, 16, 4)
    pt[4:12, 4:12] = hx("7fd84a")
    pt[5:11, 5:11] = hx("a6f070")
    T["piston_top"] = bevel(pt, 0.2, dark=0.3)
    ru = np.tile(hx("3a3d49"), (16, 16, 1)) * (0.92 + 0.16 * field(16, 16, 31, 0.3))[..., None]
    for a in range(16):
        for b in range(16):
            if (a + b) % 6 in (0, 1) and b < 8 or (a - b) % 6 in (0, 1) and b >= 8:
                ru[a, b] = hx("23252e")
    T["rubber"] = bevel(ru, 0.12, dark=0.3)
    mg = np.tile(hx("e2343c"), (16, 16, 1)) * (0.93 + 0.12 * field(16, 16, 32, 0.4))[..., None]
    mg[:, 6:10] = hx("5a6176")
    mg[10:, :6] = hx("e6ebf4")
    mg[10:, 10:] = hx("e6ebf4")
    T["magnet"] = bevel(mg, 0.3, dark=0.25)
    cl = n16(["ffffff", "f2f7ff", "e6effc"], 33, [5, 3, 1.6], 0.85)
    T["cloud"] = cl
    gl = np.tile(hx("bfeaff"), (16, 16, 1))
    gl[0] = gl[-1] = gl[:, 0] = gl[:, -1] = hx("f4fdff")
    for k in range(4):
        gl[3 + k, 7 - k] = gl[4 + k, 8 - k] = 255
        gl[9 + k, 12 - k] = 255
    T["glass"] = gl
    lb = np.tile(hx("ffd65a"), (16, 16, 1)) * (0.94 + 0.12 * field(16, 16, 34, 0.5))[..., None]
    lb[0] = lb[-1] = lb[:, 0] = lb[:, -1] = hx("b0752a")
    lb[7:9] = lb[:, 7:9] = hx("fff6c8")
    T["glow"] = lb
    # faces and other pictures for the ready karts
    ey = np.tile(np.array([250.0, 250, 252]), (16, 16, 1))
    ey[4:14, 5:13] = hx("1d2030")
    ey[5:8, 6:9] = 255
    T["eye"] = bevel(ey, 0.0, dark=0.12)
    st = np.array(p)
    st[:, 4:7] = hx("2a2e3e")
    st[:, 10:13] = hx("2a2e3e")
    T["stripe"] = st
    ch = np.array(p)
    for a in range(16):
        for b in range(16):
            if (a // 4 + b // 4) % 2:
                ch[a, b] = hx("23262f")
    T["checker"] = ch
    dm = bevel(n16(["4fe6e0", "62efe8", "3fd6d2"], 35, None, 0.6), 0.6, dark=0.22)
    dm[3:5, 3:8] = hx("d8fffc")
    dm[10:12, 9:12] = hx("b4fbf6")
    T["diamond"] = dm
    # ------------------------------------------------ what jumps, flies, pricks and shoots
    sp = np.tile(hx("2c3350"), (16, 16, 1))
    for r0, c in ((3, "ffd23a"), (6, "ffb01f"), (9, "ffd23a"), (12, "ffb01f")):  # coils
        for a in range(2, 14):
            y = r0 - (1 if a < 6 else 0 if a < 10 else -1)
            sp[y - 1:y + 1, a] = hx(c)
            sp[y - 1, a] = hx("fff0a0")
            sp[y, a] *= 0.86
    sp[:2] = sp[-2:] = hx("3ecf6a")
    sp[0] = hx("8df0a4")
    sp[-1] = hx("2a9a4c")
    T["spring"] = sp
    su = bevel(n16(["3ecf6a", "4bdc78", "36c060"], 40, None, 0.5), 0.5, dark=0.22)
    for a in range(4):  # an arrow up
        su[4 + a, 7 - a:9 + a] = hx("fffbe0")
    su[8:12, 6:10] = hx("fffbe0")
    T["spring_top"] = su
    pr = bevel(n16(["e8edf6", "f2f6fc", "dbe2ee"], 41, None, 0.5), 0.4, dark=0.2)
    pr[6:10] = hx("ff5a4a")
    pr[6] = hx("ff8a7a")
    pr[9] = hx("c83a30")
    T["prop"] = pr
    pt = np.array(bevel(n16(["e8edf6", "f2f6fc", "dbe2ee"], 41, None, 0.5), 0.4, dark=0.2))
    yy, xx = np.mgrid[0:16, 0:16] - 7.5
    ang, rad = np.arctan2(yy, xx), np.hypot(yy, xx)
    bl = (np.sin(ang * 3 + rad * 0.28) > 0.25) & (rad < 7.2)
    pt[rad < 7.4] = hx("35415f")
    pt[bl] = hx("ff5a4a")
    pt[bl & (np.sin(ang * 3 + rad * 0.28) > 0.85)] = hx("ff9a8a")
    pt[rad < 1.7] = hx("ffd23a")
    T["prop_top"] = pt
    sk = bevel(n16(["4a4f62", "535970", "414658"], 42, None, 0.4), 0.3, dark=0.3)
    for a in (1, 6, 11):
        for b in (1, 6, 11):
            for q in range(4):
                sk[b + q, a + 1 - q // 2:a + 3 + q // 2] = hx("dfe6f2") if q < 3 else hx("a8b2c6")
            sk[b, a + 1:a + 3] = hx("ff6a5a")
            sk[b + 1:b + 4, a + 2 + 1] = hx("8a93a8")
    T["spikes"] = sk
    cn = bevel(n16(["3a4058", "434a64", "323850"], 43, None, 0.4), 0.3, dark=0.3)
    cn[rad < 6.6] = hx("ffb02e")
    cn[rad < 5.4] = hx("8d95a8")
    cn[rad < 4.3] = hx("151824")
    cn[(rad < 4.3) & (yy < -1.5)] = hx("2a3044")
    T["cannon"] = cn
    ct = bevel(n16(["3a4058", "434a64", "323850"], 44, None, 0.4), 0.3, dark=0.3)
    ct[2:14, 5:11] = hx("5a6176")
    ct[2:14, 6] = hx("8d95a8")
    for q in (3, 8, 12):
        ct[q, 4:12] = hx("ffb02e")
    T["cannon_top"] = ct
    return T


# ================================================================================ FILES
def write_png(path, a):
    a = np.clip(np.round(a), 0, 255).astype(np.uint8)
    h, w, c = a.shape
    raw = b"".join(b"\0" + a[y].tobytes() for y in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[c], 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def atlas(T):
    img = np.zeros((256, 256, 3))
    for k, (name, t) in enumerate(T.items()):
        y, x = k // 8 * 32, k % 8 * 32
        img[y:y + 32, x:x + 32] = np.pad(t, ((8, 8), (8, 8), (0, 0)), mode="edge")
    return img


def cube_icon(side, top, n=144):
    """A cube seen from a corner: three faces with sharp pixels, transparent around."""
    out = np.zeros((n, n, 4))
    r = n * 0.47
    c = np.array([n / 2, n / 2 + 1])
    ax, ay, az = np.array([0.866 * r, 0.5 * r]), np.array([0, r]), np.array([-0.866 * r, 0.5 * r])  # right-down, down, left-down
    hub = c  # the corner that looks at us
    ss = 3
    q = (np.stack(np.meshgrid(np.arange(n * ss), np.arange(n * ss)), -1) + 0.5) / ss - hub
    acc = np.zeros((n * ss, n * ss, 4))
    for a, b, tile, k in ((-ax, -az, top, 1.12), (-ax, ay, side, 0.90), (-az, ay, side, 0.68)):
        m = np.linalg.inv(np.stack([a, b], 1))
        uv = q @ m.T
        ok = (uv >= 0).all(-1) & (uv < 1).all(-1)
        u, v = np.clip((uv[..., 0] * 16).astype(int), 0, 15), np.clip((uv[..., 1] * 16).astype(int), 0, 15)
        if tile is side and k > 0.8:
            u = 15 - u
        col = np.clip(tile[v, u] * k, 0, 255)
        acc[ok, :3] = col[ok]
        acc[ok, 3] = 255
        edge = ok & ((uv[..., 0] > 0.97) | (uv[..., 1] > 0.97) | (uv[..., 0] < 0.02) | (uv[..., 1] < 0.02))
        acc[edge, :3] *= 0.82
    a = acc.reshape(n, ss, n, ss, 4)
    al = a[..., 3:].sum((1, 3))
    out[..., :3] = np.where(al > 0, (a[..., :3] * (a[..., 3:] > 0)).sum((1, 3)) / np.maximum(al / 255, 1), 0)
    out[..., 3:] = al / ss / ss
    return out


def block_icons(T):
    """art/ui/icons/b_<id>.png for every block of src/data/blocks_db.lua and their lines in icons.atlas."""
    db = open(os.path.join(ROOT, "src", "data", "blocks_db.lua"), encoding="utf-8").read()
    names = []
    for m in re.finditer(r'\{ id = "(\w+)", code = "\w", tile = "(\w+)"(?:, top = "(\w+)")?', db):
        if m[1] == "panel2":
            continue
        t = np.asarray(T[m[2]], float)
        write_png(os.path.join(ROOT, "art", "ui", "icons", "b_%s.png" % m[1]), cube_icon(t, np.asarray(T[m[3] or m[2]], float)))
        names.append("b_" + m[1])
    p = os.path.join(ROOT, "art", "ui", "icons.atlas")
    s = open(p, encoding="utf-8").read()
    add = "".join('images {\n  image: "/art/ui/icons/%s.png"\n}\n' % n for n in names if "/%s.png" % n not in s)
    open(p, "w", encoding="utf-8", newline="\n").write(add + s)
    return len(names)


def main():
    G = ground()
    S, D = sides(G)
    T = tiles()
    assert len(T) <= 64
    for pre, d in (("t_", G), ("s_", S), ("d_", D)):
        for n, a in d.items():
            write_png(os.path.join(TEX, pre + n + ".png"), a)
    write_png(os.path.join(TEX, "blocks.png"), atlas(T))
    print(block_icons(T), "icons of blocks")
    lua = "-- created by tools/kart/pixels.py: place of a tile in art/textures/blocks.png\nreturn {\n" + "".join("\t%s = %d,\n" % (n, k) for k, n in enumerate(T)) + "}\n"
    open(os.path.join(ROOT, "src", "data", "gen", "tiles.lua"), "w", newline="\n").write(lua)
    print(len(G), "grounds,", len(S) + len(D), "sides,", len(T), "tiles")
    for a in sys.argv[1:]:
        if a.startswith("--sheet="):
            items = list(G.items()) + [("s_" + n, a_) for n, a_ in S.items()] + [("d_" + n, a_) for n, a_ in D.items()]
            sh = np.full((66 * 4 + 34 * 4, 66 * 12, 3), 30.0)
            for i, (n, q) in enumerate(items):
                q = np.tile(q, (2, 2, 1))[:64, :64]
                y, x = i // 12 * 66, i % 12 * 66
                sh[y:y + 64, x:x + 64] = np.tile(q, (2, 1, 1))[:64]
            for i, t in enumerate(T.values()):
                t = np.repeat(np.repeat(t, 2, 0), 2, 1)
                y, x = 66 * 4 + i // 23 * 34, i % 23 * 34
                sh[y:y + 32, x:x + 32] = t
            write_png(a[8:], np.repeat(np.repeat(sh, 2, 0), 2, 1))


main()
