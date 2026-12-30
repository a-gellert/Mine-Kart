"""Block karts of the shop for pictures: the mesh comes from the game (tools/kart/dump_karts.lua), every pixel of a block is a small square."""
import json
import os
import subprocess
import tempfile

import bpy
import numpy as np

import drivers as DR
import wheels as WH
from geo import *  # noqa: F403

_db, _kit, _drv, _body = {}, {}, {}, {}


def db():
    if not _db:
        f = os.path.join(tempfile.gettempdir(), "karts_dump.json")
        subprocess.run([os.path.join(ROOT, "..", "_tools", "luajit", "luajit-64.exe"), "tools/kart/dump_karts.lua", f], cwd=ROOT, check=True)
        _db.update(json.load(open(f)))
        im = bpy.data.images.load(os.path.join(ROOT, "art", "textures", "blocks.png"))
        w, h = im.size
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        _db["#"] = a.reshape(h, w, 4)[:, :, :3]  # the first row is the lowest one, as in the uv of the game
    return _db


def body(name, stage=0):
    key = "%s%d" % (name, stage)
    if key not in _body:
        d, px = db()[key], db()["#"]
        n = 16
        p = np.array(d["pos"], np.float32).reshape(-1, 6, 3)
        t = np.array(d["uv"], np.float32).reshape(-1, 6, 2)
        e = np.array(d["ex"], np.float32).reshape(-1, 6, 2)
        lo = t.min(1, keepdims=True)
        c = np.round((t - lo) * 256 / 16).astype(int)  # corner of every vertex: 0 or 1 along u and v
        F = len(p)
        cor, sh = np.zeros((F, 2, 2, 3), np.float32), np.ones((F, 2, 2), np.float32)
        for j in range(6):
            cor[np.arange(F), c[:, j, 0], c[:, j, 1]] = p[:, j]
            sh[np.arange(F), c[:, j, 0], c[:, j, 1]] = e[:, j, 0]
        g = np.arange(n + 1) / n
        a, b = np.meshgrid(g, g, indexing="ij")
        w = np.stack([(1 - a) * (1 - b), (1 - a) * b, a * (1 - b), a * b], -1)  # n+1 x n+1 x 4
        P = np.einsum("abk,fkx->fabx", w, cor.reshape(F, 4, 3))
        am = (np.arange(n) + 0.5) / n
        a, b = np.meshgrid(am, am, indexing="ij")
        w = np.stack([(1 - a) * (1 - b), (1 - a) * b, a * (1 - b), a * b], -1)
        A = np.einsum("abk,fk->fab", w, sh.reshape(F, 4))
        x0, y0 = np.round(lo[:, 0, 0] * 256).astype(int), np.round(lo[:, 0, 1] * 256).astype(int)
        k = np.arange(n)
        C = px[(y0[:, None, None] + k[None, None, :]), (x0[:, None, None] + k[None, :, None])] * A[..., None]
        nr = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        nr /= np.linalg.norm(nr, axis=1, keepdims=True)
        q = np.stack([P[:, :-1, :-1], P[:, 1:, :-1], P[:, 1:, 1:], P[:, :-1, 1:]], 3).reshape(-1, 4, 3)
        m = len(q)
        flip = (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * np.repeat(nr, n * n, 0)).sum(1) < 0
        q[flip] = q[flip][:, ::-1]
        col = np.ones((m, 4, 4), np.float32)
        col[:, :, :3] = C.reshape(-1, 1, 3)
        col[:, :, 3] = np.repeat(e[:, 0, 1], n * n)[:, None] / 7.0
        base = np.arange(m)[:, None] * 4
        _body[key] = dict(pos=q.reshape(-1, 3), nrm=np.repeat(np.repeat(nr, n * n, 0), 4, 0), col=col.reshape(-1, 4),
                          tri=np.concatenate([base + np.array((0, 1, 2)), base + np.array((0, 2, 3))], 1).reshape(-1, 3))
    return _body[key]


def painted(a, c, code=6):
    """The colours of the kart go into the vertices, the blocks get a satin surface."""
    a = dict(a)
    col = a["col"].copy()
    k = np.round(col[:, 3] * 7)
    for i in (1, 2):
        col[k == i, :3] *= np.array(c[i - 1])
        col[k == i, 3] = code / 7.0
    a["col"] = col
    return a


def parts(kart, driver=None, M=None, levels=(0, 0), paint=None, steer=0.0, spin=0.0):
    """[(arrays, colours, matrix)] of a kart that stands at the matrix M. levels: stages of the engine and of the wheels, 0..2."""
    M = mat(0, 0, 0) if M is None else M
    d = db()[kart + str(levels[0])]
    c = tuple(rgb(q) for q in (paint or d["paint"]))
    if not _kit:
        _kit.update(WH.kits())
    out = [(painted(body(kart, levels[0]), c), None, M)]
    for front, (x, z, r, w) in ((True, d["front"]), (False, d["rear"])):
        for s in (1, -1):
            if d["hover"]:
                out.append((_kit["disc%d" % levels[1]], None, M @ mat(s * x, 0.22, z, 0, (r / 0.40, 1, r / 0.40))))
            else:
                k = (w / 0.38 * (1 + 0.08 * levels[1]), r / 0.40, r / 0.40)
                out.append((_kit["wheel%d" % levels[1]], None, M @ mat(s * x, r, z, (steer if front else 0) + (0 if s > 0 else 180), k)))
    if driver:
        if driver not in _drv:
            _drv[driver] = dict(DR.LIST)[driver]().pack()
        out.append((_drv[driver], None, M @ mat(*d["seat"])))
    return out
