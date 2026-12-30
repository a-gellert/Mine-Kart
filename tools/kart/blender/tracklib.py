"""Track builder. One description gives everything: the meshes with baked light and the Lua data of the simulation.

A track is a closed centre line sampled about every 2 m. At a sample: position, tilt, half width to the left and to the
right, shoulder width and the height of its outer edge, what stands on the edge. u is the offset from the centre line,
positive to the right of the driving direction. Game space: Y up, right = (-fz, fx) in x, z.
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import *  # noqa: E402,F403
import geo as G  # noqa: E402

ART = os.path.join(ROOT, "art")
STEP = 2.0
WALL, OPEN = 1, 0


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lin(c):
    return np.power(np.clip(np.asarray(c, np.float64), 0, 1), 2.2)


class Noise2:
    """Smooth value noise for the relief, -1..1."""

    def __init__(self, seed):
        self.t = np.random.default_rng(seed).random((256, 256)) * 2 - 1

    def __call__(self, x, z, scale, octaves=1):
        x, z = np.asarray(x, float) / scale, np.asarray(z, float) / scale
        out, amp, tot = 0.0, 1.0, 0.0
        for o in range(octaves):
            xi, zi = np.floor(x).astype(int), np.floor(z).astype(int)
            fx, fz = x - xi, z - zi
            fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
            g = lambda a, b: self.t[(zi + b) & 255, (xi + a) & 255]
            out = out + amp * ((g(0, 0) * (1 - fx) + g(1, 0) * fx) * (1 - fz) + (g(0, 1) * (1 - fx) + g(1, 1) * fx) * fz)
            tot += amp
            amp *= 0.5
            x, z = x * 2.03 + 17.1, z * 2.03 + 5.7
        return out / tot


def spline(pts, closed=True, n=24):
    """Centripetal Catmull-Rom through rows of numbers, dense polyline."""
    p = np.asarray(pts, float)
    m = len(p)
    out = []
    for i in range(m if closed else m - 1):
        idx = [(i - 1) % m, i, (i + 1) % m, (i + 2) % m] if closed else [max(i - 1, 0), i, i + 1, min(i + 2, m - 1)]
        q = p[idx]
        t = [0.0]
        for k in range(3):
            t.append(t[-1] + max(np.linalg.norm(q[k + 1, :2] - q[k, :2]) ** 0.5, 1e-3))
        for u in np.linspace(t[1], t[2], n, endpoint=False):
            a1 = (t[1] - u) / (t[1] - t[0]) * q[0] + (u - t[0]) / (t[1] - t[0]) * q[1]
            a2 = (t[2] - u) / (t[2] - t[1]) * q[1] + (u - t[1]) / (t[2] - t[1]) * q[2]
            a3 = (t[3] - u) / (t[3] - t[2]) * q[2] + (u - t[2]) / (t[3] - t[2]) * q[3]
            b1 = (t[2] - u) / (t[2] - t[0]) * a1 + (u - t[0]) / (t[2] - t[0]) * a2
            b2 = (t[3] - u) / (t[3] - t[1]) * a2 + (u - t[1]) / (t[3] - t[1]) * a3
            out.append((t[2] - u) / (t[2] - t[1]) * b1 + (u - t[1]) / (t[2] - t[1]) * b2)
    if not closed:
        out.append(p[-1])
    return np.array(out)


def wrap_smooth(a, k):
    """Moving average over 2k+1 samples of a closed line."""
    w = np.hanning(2 * k + 3)[1:-1]
    w /= w.sum()
    return sum(np.roll(a, i - k, 0) * w[i] for i in range(2 * k + 1))


def round_off(d, rmin):
    """Cuts tight bends of a closed line (x, z, ...) until no radius is less than rmin. The order of the rows, and so the control points, stay."""
    q = np.column_stack([d, np.arange(len(d), dtype=float)])
    n0 = len(q)
    for step in range(400):
        c = np.vstack([q, q[:1]])
        c[-1, -1] = n0
        l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))])
        n = int(l[-1])
        q = np.column_stack([np.interp(np.arange(n) * l[-1] / n, l, c[:, i]) for i in range(c.shape[1])])
        a = np.unwrap(np.arctan2(*(np.roll(q[:, :2], -3, 0) - q[:, :2]).T))
        k = np.abs(np.roll(a, 3) - a)
        k = np.minimum(k, 2 * np.pi - k) / 3.0
        m = (k > 1.0 / rmin).astype(float)
        if not m.any():
            break
        m = np.clip(wrap_smooth(m, 10) * 3.0, 0, 1)[:, None]
        for _ in range(20):
            q[:, :2] += 0.5 * m * ((np.roll(q[:, :2], 1, 0) + np.roll(q[:, :2], -1, 0)) / 2 - q[:, :2])
    idx = np.concatenate([q[:, -1] - n0, q[:, -1], q[:, -1] + n0])
    return np.column_stack([np.interp(np.arange(n0), idx, np.tile(q[:, i], 3)) for i in range(q.shape[1] - 1)])


class Ribbon:
    """Samples of a road. Columns of pts: x, z, y, half width [, tilt in degrees or None = automatic]."""

    def __init__(self, pts, closed=True, scale=1.0, shoulder=5.0, bank=1.0, smooth_y=5, rmin=0):
        p = np.array([[a[0] * scale, a[1] * scale, a[2], a[3]] for a in pts], float)
        d = spline(p, closed)
        if rmin:
            d = round_off(d, rmin)
        q = np.vstack([d, d[:1]]) if closed else d
        ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))])
        self.length = ln[-1]
        self.closed = closed
        n = int(round(self.length / STEP))
        self.n = n if closed else n + 1
        self.step = self.length / n
        s = np.arange(self.n) * self.step
        self.s = s
        f = [np.interp(s, ln, q[:, i]) for i in range(4)]
        self.x, self.z, self.y, self.w = f
        if closed:
            self.x, self.z = wrap_smooth(self.x, 2), wrap_smooth(self.z, 2)
            self.y, self.w = wrap_smooth(self.y, smooth_y), wrap_smooth(self.w, 4)
        self.pt_s = [ln[min(i * 24, len(ln) - 1)] for i in range(len(pts))]
        self.frame()
        k = self.curv
        k = wrap_smooth(k, 6) if closed else k
        self.tilt = np.clip(k * 9.0 * bank, -0.20, 0.20) * -1.0
        if closed:
            self.tilt = wrap_smooth(self.tilt, 6)
        self.wl, self.wr = self.w.copy(), self.w.copy()
        self.sl, self.sr = np.full(self.n, float(shoulder)), np.full(self.n, float(shoulder))
        self.drop = np.full(self.n, 0.25)
        self.el, self.er = np.full(self.n, WALL), np.full(self.n, WALL)
        self.bridge = np.zeros(self.n, bool)
        self.gap = np.zeros(self.n, bool)
        self.surf = np.zeros(self.n, int)
        self.tunnel = np.zeros(self.n, bool)

    def frame(self):
        if self.closed:
            dx, dz = np.roll(self.x, -1) - np.roll(self.x, 1), np.roll(self.z, -1) - np.roll(self.z, 1)
        else:
            dx, dz = np.gradient(self.x), np.gradient(self.z)
        l = np.hypot(dx, dz)
        self.fx, self.fz = dx / l, dz / l
        self.rx, self.rz = -self.fz, self.fx
        a = np.unwrap(np.arctan2(self.fx, self.fz))
        if self.closed:
            a2 = np.concatenate([a, [a[0] + round((a[-1] - a[0]) / (2 * np.pi)) * 2 * np.pi]])
            self.curv = (np.roll(np.diff(a2), 0) + np.roll(np.diff(a2), 1)) / 2 / self.step
        else:
            self.curv = np.gradient(a) / self.step
        # curv > 0: yaw grows, the road turns left

    def i(self, s):
        return int(round(s / self.step)) % self.n

    def at(self, k, off=0.0):
        """Distance along the road of control point k plus an offset in metres."""
        return (self.pt_s[k] + off) % self.length

    def span(self, s0, s1):
        i0, i1 = int(round(s0 / self.step)), int(round(s1 / self.step))
        if i1 < i0:
            i1 += self.n
        return np.arange(i0, i1 + 1) % self.n

    def height(self, i, u):
        """Surface height at a sample index (array) and offset."""
        wl, wr = self.wl[i], self.wr[i]
        y = self.y[i] + np.clip(u, -wl, wr) * self.tilt[i]
        out = np.maximum(np.maximum(-u - wl, u - wr), 0)
        sw = np.where(u < 0, self.sl[i], self.sr[i])
        return y - self.drop[i] * np.clip(out / np.maximum(sw, 0.01), 0, 1.5)

    def point(self, s, u, up=0.0):
        """World point, yaw in degrees."""
        f = (s / self.step) % self.n if self.closed else min(max(s / self.step, 0), self.n - 1.001)
        a, t = int(f) % self.n, f - int(f)
        b = (a + 1) % self.n
        L = lambda v: v[a] + (v[b] - v[a]) * t
        x, z = L(self.x) + L(self.rx) * u, L(self.z) + L(self.rz) * u
        y = float(self.height(np.array([a]), np.array([u]))[0]) * (1 - t) + float(self.height(np.array([b]), np.array([u]))[0]) * t
        return x, y + up, z, math.degrees(math.atan2(L(self.fx), L(self.fz)))


# =========================================================================== SCENE
def reset(sun=(0.4, 0.8, 0.4), sun_power=4.0, sun_color=(1, 0.95, 0.85), sun_size=1.2, sky_top=(0.3, 0.55, 1.0), sky_low=(0.9, 0.95, 1.0),
          sky_power=1.0, ground=(0.5, 0.45, 0.35)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 11
    sc.view_settings.view_transform = "Raw"
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 3
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.cycles.sample_clamp_indirect = 4.0
    d = Vector(g2b(sun)).normalized()
    L = bpy.data.lights.new("sun", "SUN")
    L.energy, L.color, L.angle = sun_power, sun_color, math.radians(sun_size)
    ob = bpy.data.objects.new("sun", L)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("Z", "Y")
    sc.collection.objects.link(ob)
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs["From Min"].default_value, mp.inputs["From Max"].default_value = -1, 1
    bg = nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.44, (*ground, 1)
    e[1].position, e[1].color = 0.52, (*sky_low, 1)
    e.new(0.92).color = (*sky_top, 1)
    # Incoming of the world points towards the viewer: the direction is its opposite
    neg = nt.nodes.new("ShaderNodeVectorMath")
    neg.operation = "SCALE"
    neg.inputs["Scale"].default_value = -1
    nt.links.new(geo.outputs["Incoming"], neg.inputs[0])
    nt.links.new(neg.outputs[0], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mp.inputs["Value"])
    nt.links.new(mp.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = sky_power
    nt.links.new(bg.outputs[0], out.inputs[0])
    return sc


def prop_material(glow=2.0):
    """Vertex colour in sRGB; code 0 in alpha glows."""
    m = bpy.data.materials.new("props")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    g = nt.nodes.new("ShaderNodeGamma")
    g.inputs["Gamma"].default_value = 2.2
    d = nt.nodes.new("ShaderNodeBsdfDiffuse")
    em = nt.nodes.new("ShaderNodeEmission")
    lp = nt.nodes.new("ShaderNodeLightPath")
    st = nt.nodes.new("ShaderNodeMapRange")  # seen directly the glow keeps its colour, but it lights the world stronger
    st.inputs["To Min"].default_value, st.inputs["To Max"].default_value = glow, 1.0
    lt = nt.nodes.new("ShaderNodeMath")
    lt.operation = "LESS_THAN"
    lt.inputs[1].default_value = 0.05
    mx = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(vc.outputs["Color"], g.inputs["Color"])
    nt.links.new(g.outputs[0], d.inputs["Color"])
    nt.links.new(g.outputs[0], em.inputs["Color"])
    nt.links.new(lp.outputs["Is Diffuse Ray"], st.inputs["Value"])
    st.inputs["To Min"].default_value, st.inputs["To Max"].default_value = 1.0, glow
    nt.links.new(st.outputs[0], em.inputs["Strength"])
    nt.links.new(vc.outputs["Alpha"], lt.inputs[0])
    nt.links.new(lt.outputs[0], mx.inputs[0])
    nt.links.new(d.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    return m


def ground_material(mean_a, mean_b):
    """White for the camera (the picture is the light itself), its own colour for the bounced light."""
    m = bpy.data.materials.new("ground")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    g = nt.nodes.new("ShaderNodeGamma")
    g.inputs["Gamma"].default_value = 2.2
    ab = nt.nodes.new("ShaderNodeMix")
    ab.data_type = "RGBA"
    ab.inputs["A"].default_value = (*lin(mean_a), 1)
    ab.inputs["B"].default_value = (*lin(mean_b), 1)
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs["Factor"].default_value = 1
    lp = nt.nodes.new("ShaderNodeLightPath")
    cam = nt.nodes.new("ShaderNodeMix")
    cam.data_type = "RGBA"
    cam.inputs["B"].default_value = (1, 1, 1, 1)
    d = nt.nodes.new("ShaderNodeBsdfDiffuse")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(vc.outputs["Alpha"], ab.inputs["Factor"])
    nt.links.new(vc.outputs["Color"], g.inputs["Color"])
    nt.links.new(g.outputs[0], mul.inputs["A"])
    nt.links.new(ab.outputs["Result"], mul.inputs["B"])
    nt.links.new(lp.outputs["Is Camera Ray"], cam.inputs["Factor"])
    nt.links.new(mul.outputs["Result"], cam.inputs["A"])
    nt.links.new(cam.outputs["Result"], d.inputs["Color"])
    nt.links.new(d.outputs[0], out.inputs[0])
    return m


_mean = {}


def mean_color(name, pre="t_"):
    name = pre + name
    if name not in _mean:
        im = bpy.data.images.load(os.path.join(ART, "textures", name + ".png"))
        a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
        im.pixels.foreach_get(a)
        _mean[name] = a.reshape(-1, 4)[:, :3].mean(0)
        bpy.data.images.remove(im)
    return _mean[name]


def render_light(sc, box, size, samples, hide):
    """Light map of everything seen from straight above: linear rgb, the first row is the smallest z."""
    x0, z0, w = box
    cam = bpy.data.cameras.new("top")
    cam.type, cam.ortho_scale, cam.clip_end = "ORTHO", w, 2000
    ob = bpy.data.objects.new("top", cam)
    ob.location = (x0 + w / 2, -(z0 + w / 2), 900)
    sc.collection.objects.link(ob)
    sc.camera = ob
    for h in hide:
        h.visible_camera = False
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.render.film_transparent = True
    path = os.path.join(bpy.app.tempdir, "light.exr")
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_depth = "16"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"
    a = np.empty(size * size * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(size, size, 4)[::-1]
    bpy.data.images.remove(im)
    for h in hide:
        h.visible_camera = True
    rgb, al = a[..., :3].copy(), a[..., 3]
    rgb[al < 0.5] = np.median(rgb[al > 0.5], axis=0) if (al > 0.5).any() else 1
    return rgb


def bake_vertices(sc, ob, samples, light=False):
    """Final colour of the props: linear rgb per vertex. light: only what falls on it."""
    me = ob.data
    me.color_attributes.active_color = me.color_attributes["Bake"]
    for o in sc.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.render.bake.target = "VERTEX_COLORS"
    if light:
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, target="VERTEX_COLORS")
    else:
        bpy.ops.object.bake(type="COMBINED", pass_filter={"DIRECT", "INDIRECT", "DIFFUSE", "EMIT"}, target="VERTEX_COLORS")
    a = np.empty(len(me.vertices) * 4, np.float32)
    me.color_attributes["Bake"].data.foreach_get("color", a)
    return a.reshape(-1, 4)[:, :3]


def tone(c, exposure=1.0, sat=1.08):
    """Linear light -> screen colour: soft highlights, slightly richer colours."""
    c = np.maximum(c, 0) * exposure
    l = c.max(axis=-1, keepdims=True)
    k = np.where(l > 0.7, (0.7 + 0.3 * (1 - np.exp(-(l - 0.7) / 0.3))) / np.maximum(l, 1e-6), 1.0)
    c = c * k
    g = c.mean(axis=-1, keepdims=True)
    return np.power(np.clip(g + (c - g) * sat, 0, 1), 1 / 2.2)


# ========================================================================= TERRAIN
class Land:
    """Relief around the roads: the edge of the shoulder is followed exactly, further away it turns into natural()."""

    def __init__(self, ribbons, natural, blend=16.0):
        self.ribbons, self.natural, self.blend = ribbons, natural, blend
        P = []
        for r in ribbons:
            for i in range(r.n):
                if not (r.bridge[i] or r.gap[i]):
                    for side in (-1, 1):
                        w = (r.wl[i] + r.sl[i]) if side < 0 else (r.wr[i] + r.sr[i])
                        P.append((r.x[i] + r.rx[i] * side * w, r.z[i] + r.rz[i] * side * w, float(r.height(np.array([i]), np.array([side * w]))[0]), r.x[i], r.z[i], w))
        self.P = np.array(P)
        self.B = np.array([(r.x[i], r.z[i], r.w[i] + 2.5, r.y[i] - 1.3) for r in ribbons for i in range(r.n) if (r.bridge[i] or r.gap[i]) and not r.tunnel[i]])
        q = ribbons[0]
        self.poly = np.stack([q.x, q.z], 1)

    def edge(self, x, z):
        """Distance to the nearest shoulder edge (negative inside the corridor) and the height there."""
        x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
        dist, hh = np.empty(len(x)), np.empty(len(x))
        for a in range(0, len(x), 4000):
            b = slice(a, a + 4000)
            dx, dz = x[b][:, None] - self.P[:, 0], z[b][:, None] - self.P[:, 1]
            d2 = dx * dx + dz * dz
            w = 1 / (d2 + 0.05) ** 2
            hh[b] = (w * self.P[:, 2]).sum(1) / w.sum(1)
            c = np.sqrt((x[b][:, None] - self.P[:, 3]) ** 2 + (z[b][:, None] - self.P[:, 4]) ** 2) - self.P[:, 5]
            dist[b] = c.min(1)
        return dist, hh

    def inside(self, x, z):
        x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
        px, pz = self.poly[:, 0], self.poly[:, 1]
        qx, qz = np.roll(px, -1), np.roll(pz, -1)
        res = np.zeros(len(x), bool)
        for i in range(len(px)):
            c = ((pz[i] > z) != (qz[i] > z)) & (x < (qx[i] - px[i]) * (z - pz[i]) / (qz[i] - pz[i] + 1e-12) + px[i])
            res ^= c
        return res

    def height(self, x, z):
        d, h = self.edge(x, z)
        nat = self.natural(np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float)), d, self.inside(x, z))
        y = h + (nat - h) * sm(0.0, self.blend, d)
        if len(self.B):  # nothing grows through the bridges
            x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
            for a in range(0, len(x), 4000):
                b = slice(a, a + 4000)
                q = np.sqrt((x[b][:, None] - self.B[:, 0]) ** 2 + (z[b][:, None] - self.B[:, 1]) ** 2) - self.B[:, 2]
                cap = (self.B[:, 3] + np.maximum(q, 0) * 0.8 + np.where(q > 12, 99, 0)).min(1)
                y[b] = np.minimum(y[b], cap)
        return y


def land_mesh(land, box, fine=5.0, coarse=14.0, near=55.0, seed=3):
    """Triangles between the shoulders and the border of the box."""
    x0, z0, w = box
    rng = np.random.default_rng(seed)
    pts = []
    for step, lo, hi in ((fine, 1.2, near), (coarse, near, 1e9)):
        n = int(w / step)
        gx, gz = np.meshgrid(np.arange(n + 1) / n * w + x0, np.arange(n + 1) / n * w + z0)
        gx = gx + (np.arange(n + 1)[:, None] % 2) * step * 0.5
        gx, gz = gx.ravel(), gz.ravel()
        rim = (gx <= x0 + 0.1) | (gx >= x0 + w - 0.1) | (gz <= z0 + 0.1) | (gz >= z0 + w - 0.1)
        jit = np.where(rim, 0, 1) * step * 0.18
        gx, gz = gx + (rng.random(len(gx)) - 0.5) * 2 * jit, gz + (rng.random(len(gz)) - 0.5) * 2 * jit
        gx = np.clip(gx, x0, x0 + w)
        d, _ = land.edge(gx, gz)
        keep = (d > lo + (step * 0.35 if step == fine else 0)) & (d <= hi)
        pts.append(np.stack([gx[keep], gz[keep]], 1))
    verts = [Vector(p) for p in np.vstack(pts)]
    edges, fixed = [], {}
    for r in land.ribbons:
        ok = ~(r.bridge | r.gap)
        for side in (-1, 1):
            first = len(verts)
            ids = []
            for i in range(r.n):
                wd = (r.wl[i] + r.sl[i]) if side < 0 else (r.wr[i] + r.sr[i])
                if ok[i] or ok[(i + 1) % r.n] or ok[i - 1]:
                    ids.append(len(verts))
                    fixed[len(verts)] = float(r.height(np.array([i]), np.array([side * wd]))[0]) if ok[i] else None
                    verts.append(Vector((r.x[i] + r.rx[i] * side * wd, r.z[i] + r.rz[i] * side * wd)))
                else:
                    ids.append(None)
            for i in range(r.n if r.closed else r.n - 1):
                a, b = ids[i], ids[(i + 1) % r.n]
                if a is not None and b is not None and ok[i] and ok[(i + 1) % r.n]:
                    edges.append((a, b))
    vo, _, fo, orig, _, _ = delaunay_2d_cdt(verts, edges, [], 0, 1e-4)
    p = np.array([(v.x, v.y) for v in vo])
    f = np.array([t for t in fo if len(t) == 3], np.int32)
    c = p[f].mean(1)
    keep = ~in_corridor(land.ribbons, c[:, 0], c[:, 1])
    f = f[keep]
    y = land.height(p[:, 0], p[:, 1])
    for k, o in enumerate(orig):
        for q in o:
            if fixed.get(q) is not None:
                y[k] = fixed[q]
    # counter-clockwise seen from above
    a, b, cc = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]
    area = (b[:, 0] - a[:, 0]) * (cc[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (cc[:, 0] - a[:, 0])
    f = np.where((area > 0)[:, None], f[:, ::-1], f)
    used = np.unique(f)
    mp = np.zeros(len(p), np.int32)
    mp[used] = np.arange(len(used))
    pos = np.stack([p[:, 0], y, p[:, 1]], 1)[used].astype(np.float32)
    f = mp[f]
    return dict(pos=pos, tri=f, nrm=mesh_normals(pos, f))


def in_corridor(ribbons, x, z, grow=0.0):
    res = np.zeros(len(x), bool)
    for r in ribbons:
        ok = ~(r.bridge | r.gap)
        for a in range(0, len(x), 4000):
            b = slice(a, a + 4000)
            dx, dz = x[b][:, None] - r.x, z[b][:, None] - r.z
            j = (dx * dx + dz * dz).argmin(1)
            k = np.arange(len(j))
            u = dx[k, j] * r.rx[j] + dz[k, j] * r.rz[j]
            t = dx[k, j] * r.fx[j] + dz[k, j] * r.fz[j]
            res[b] |= ok[j] & (u > -(r.wl[j] + r.sl[j]) - grow) & (u < r.wr[j] + r.sr[j] + grow) & (np.abs(t) < r.step * 1.5)
    return res


def mesh_normals(pos, tri):
    a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
    n = np.cross(b - a, c - a)
    out = np.zeros_like(pos)
    for k in range(3):
        np.add.at(out, tri[:, k], n)
    return (out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)).astype(np.float32)


# ============================================================================ ROAD
def strip(r, us, idx, uv_tile=4.0, lift=0.0, close=None):
    """Surface along the road: us(i) -> offsets, the same number everywhere."""
    close = (r.closed and len(idx) == r.n) if close is None else close
    rows = [np.asarray(us(i), float) for i in idx]
    m = len(rows[0])
    pos, uv = [], []
    s = 0.0
    seq = list(idx) + ([idx[0]] if close else [])
    rows = rows + ([rows[0]] if close else [])
    for k, i in enumerate(seq):
        u = rows[k]
        ii = np.full(m, i)
        y = r.height(ii, u) + lift
        pos.append(np.stack([r.x[i] + r.rx[i] * u, y, r.z[i] + r.rz[i] * u], 1))
        uv.append(np.stack([u / uv_tile, np.full(m, k * r.step / uv_tile)], 1))
    pos, uv = np.concatenate(pos), np.concatenate(uv)
    tri = []
    for k in range(len(seq) - 1):
        for j in range(m - 1):
            a, b = k * m + j, k * m + j + 1
            c, d = a + m, b + m
            tri += [(a, b, d), (a, d, c)]
    tri = np.array(tri, np.int32)
    # u to the right, s forward: up is right x forward
    return dict(pos=pos.astype(np.float32), uv=uv.astype(np.float32), tri=tri, nrm=mesh_normals(pos.astype(np.float32), tri), col=np.ones((len(pos), 4), np.float32))


def fix_winding(a, up=True):
    p, t = a["pos"], a["tri"]
    n = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    if (n[:, 1].sum() < 0) == up:
        a["tri"] = t[:, ::-1]
        a["nrm"] = mesh_normals(p, a["tri"])
    return a


def split_by(a, key, names=None):
    """One mesh -> pieces by an integer per triangle."""
    out = []
    for k in np.unique(key):
        t = a["tri"][key == k]
        used = np.unique(t)
        mp = np.zeros(len(a["pos"]), np.int32)
        mp[used] = np.arange(len(used))
        out.append((int(k), {n: (v[used] if n != "tri" else mp[t]) for n, v in a.items() if v is not None}))
    return out


# =========================================================================== EXPORT
def lua_num(v):
    s = "%.2f" % v
    s = s.rstrip("0").rstrip(".") if "." in s else s
    return "0" if s in ("-0", "") else s


def lua_arr(a):
    return "{" + ",".join(lua_num(float(x)) for x in a) + "}"


def lua_rows(rows):
    """Rows of plain numbers and strings."""
    f = lambda v: '"%s"' % v if isinstance(v, str) else lua_num(float(v))
    return "{" + ",".join("{" + ",".join(f(v) for v in r) + "}" for r in rows) + "}"


def ribbon_lua(r, line=None):
    f = dict(x=r.x, y=r.y, z=r.z, tilt=r.tilt * 10, wl=r.wl, wr=r.wr, sl=r.sl, sr=r.sr, drop=r.drop, el=r.el, er=r.er, gap=r.gap.astype(int), surf=r.surf)
    if line is not None:
        f["line"] = line
    body = ",\n".join("%s=%s" % (k, lua_arr(v)) for k, v in f.items())
    return "{n=%d,step=%.5f,closed=%s,\n%s}" % (r.n, r.step, "true" if r.closed else "false", body)


def racing_line(r, rounds=420, margin=2.2):
    """Offsets that straighten the bends inside the road."""
    u = np.zeros(r.n)
    lo, hi = -(r.wl - margin), r.wr - margin
    for _ in range(rounds):
        x, z = r.x + r.rx * u, r.z + r.rz * u
        for k, g in ((1, 0.25), (6, 0.35), (14, 0.35)):
            mx, mz = (np.roll(x, k) + np.roll(x, -k)) / 2 - x, (np.roll(z, k) + np.roll(z, -k)) / 2 - z
            u = u + (mx * r.rx + mz * r.rz) * g
        u = np.clip(wrap_smooth(u, 3), lo, hi)
    return u
