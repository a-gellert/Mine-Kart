"""Cycles pictures of the vertex coloured models: previews, icons, store art."""
import math
import os

import bpy
import numpy as np
from geo import *  # noqa: F403


def material(paint1=(1, 1, 1), paint2=(1, 1, 1), name="m"):
    """One material for all surface codes, driven by the vertex attributes Col and Code."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    col = N("ShaderNodeAttribute")
    col.attribute_name = "Col"
    code = N("ShaderNodeAttribute")
    code.attribute_name = "Code"
    out = N("ShaderNodeOutputMaterial")
    bs = N("ShaderNodeBsdfPrincipled")

    def is_code(k):
        a = N("ShaderNodeMath")
        a.operation = "COMPARE"
        a.inputs[1].default_value, a.inputs[2].default_value = k, 0.4
        L(code.outputs["Fac"], a.inputs[0])
        return a.outputs[0]

    def mixc(f, a, b):
        x = N("ShaderNodeMix")
        x.data_type = "RGBA"
        L(f, x.inputs["Factor"])
        for v, s in ((a, x.inputs[6]), (b, x.inputs[7])):
            if isinstance(v, tuple):
                s.default_value = (*v, 1)
            else:
                L(v, s)
        return x.outputs[2]

    def mul(a, c):
        x = N("ShaderNodeMix")
        x.data_type = "RGBA"
        x.blend_type = "MULTIPLY"
        x.inputs["Factor"].default_value = 1
        L(a, x.inputs[6])
        x.inputs[7].default_value = (*[v ** 2.2 for v in c], 1)
        return x.outputs[2]

    c = col.outputs["Color"]
    c1 = mixc(is_code(1), c, mul(c, paint1))
    c1 = mixc(is_code(2), c1, mul(c, paint2))
    c1 = mixc(is_code(3), c1, mul(c, tuple(v * 0.6 for v in paint1)))
    L(c1, bs.inputs["Base Color"])

    def pick(vals, default):
        prev = None
        for k, v in vals.items():
            x = N("ShaderNodeMix")
            x.data_type = "FLOAT"
            L(is_code(k), x.inputs["Factor"])
            if prev is None:
                x.inputs[2].default_value = default
            else:
                L(prev, x.inputs[2])
            x.inputs[3].default_value = v
            prev = x.outputs[0]
        return prev
    L(pick({1: 0.22, 2: 0.22, 3: 0.25, 4: 0.05, 5: 0.22, 6: 0.42}, 0.6), bs.inputs["Roughness"])
    L(pick({5: 0.92}, 0.0), bs.inputs["Metallic"])
    L(pick({1: 1.0, 2: 1.0, 3: 1.0, 6: 0.15}, 0.0), bs.inputs["Coat Weight"])
    bs.inputs["Coat Roughness"].default_value = 0.06
    L(c, bs.inputs["Emission Color"])
    L(pick({0: 2.2}, 0.0), bs.inputs["Emission Strength"])
    L(bs.outputs[0], out.inputs["Surface"])
    return m


def obj(name, a, mtl, m=None, keep=None):
    """Arrays in game space -> object; keep: a mask of triangles."""
    tri = a["tri"] if keep is None else a["tri"][keep]
    p = a["pos"]
    if m is not None:
        p = p @ m[:3, :3].T + m[:3, 3]
        nr = a["nrm"] @ np.linalg.inv(m[:3, :3])
        if np.linalg.det(m[:3, :3]) < 0:
            tri = tri[:, ::-1]
    else:
        nr = a["nrm"]
    v = np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1).astype(np.float32)
    nr = np.stack([nr[:, 0], -nr[:, 2], nr[:, 1]], 1)
    nr = nr / np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], tri.tolist())
    c = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    q = np.ones((len(p), 4), np.float32)
    q[:, :3] = np.power(np.clip(a["col"][:, :3], 0, 1), 2.2)
    c.data.foreach_set("color", q.ravel())
    k = me.attributes.new("Code", "FLOAT", "POINT")
    k.data.foreach_set("value", np.round(a["col"][:, 3] * 7).astype(np.float32))
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.normals_split_custom_set_from_vertices(nr.tolist())
    me.materials.append(mtl)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def kart(name, packs, kit, k, mtl, m, levels=(0, 0, 0, 0)):
    """A kart with its wheels and upgrades at the matrix m."""
    obj(name, packs[name], mtl, m)
    for q, x, y, z, sx, sy, sz in k.kit_places(levels):
        obj(q, kit[q], mtl, m @ mat(x, y, z, 0, (sx, sy, sz)))


def scene(w, h, samples=48, sky=((0.35, 0.62, 1.0), (1.0, 0.98, 0.95)), sun=(-0.5, 0.75, 0.55), power=3.6, transparent=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.render.threads_mode = "FIXED"
    sc.render.threads = int(os.environ.get("KART_THREADS", 10))
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.film_transparent = transparent
    sc.view_settings.view_transform = "Standard"
    d = Vector(g2b(sun)).normalized()
    L = bpy.data.lights.new("sun", "SUN")
    L.energy, L.angle, L.color = power, math.radians(6), (1.0, 0.95, 0.85)
    o = bpy.data.objects.new("sun", L)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    sc.collection.objects.link(o)
    wd = bpy.data.worlds.new("w")
    sc.world = wd
    wd.use_nodes = True
    nt = wd.node_tree
    nt.nodes.clear()
    g = nt.nodes.new("ShaderNodeTexCoord")
    s = nt.nodes.new("ShaderNodeSeparateXYZ")
    r = nt.nodes.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.40, (0.55, 0.50, 0.45, 1)
    e[1].position, e[1].color = 0.52, (*sky[1], 1)
    e.new(0.90).color = (*sky[0], 1)
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs["From Min"].default_value = -1
    b = nt.nodes.new("ShaderNodeBackground")
    ou = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(g.outputs["Generated"], s.inputs[0])
    nt.links.new(s.outputs["Z"], mp.inputs["Value"])
    nt.links.new(mp.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], b.inputs[0])
    b.inputs[1].default_value = 0.95
    nt.links.new(b.outputs[0], ou.inputs[0])
    return sc


def camera(sc, eye, target, fov=30, ortho=None):
    c = bpy.data.cameras.new("cam")
    c.angle = math.radians(fov)
    if ortho:
        c.type, c.ortho_scale = "ORTHO", ortho
    o = bpy.data.objects.new("cam", c)
    e, t = Vector(g2b(eye)), Vector(g2b(target))
    o.location = e
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (e - t).to_track_quat("Z", "Y")
    sc.collection.objects.link(o)
    sc.camera = o
    return o


def render(sc, path):
    sc.render.filepath = path
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA" if sc.render.film_transparent else "RGB"
    bpy.ops.render.render(write_still=True)


def sheet(path, packs, kit, geo, order, paints, angle=32, level=0):
    """Pairs driver + kart in two rows."""
    todo = [(d, k) for d, k in order if d in packs or k in packs]
    cols = min(4, len(todo))
    rows = (len(todo) + cols - 1) // cols
    sc = scene(460 * cols, 400 * rows, 24, transparent=False)
    lv = (level,) * 4
    for i, (d, k) in enumerate(todo):
        x, z = (i % cols - (cols - 1) / 2) * 3.1, 0
        y = -(i // cols) * 2.75
        p = paints[k]
        mt = material(rgb(p[0]), rgb(p[1]), k)
        M = mat(-x, y, z, angle)
        if k in packs:
            kart(k, packs, kit, geo[k], mt, M, lv)
        if d in packs:
            s = geo[k].seat if k in geo else (0.4, -0.1)
            obj(d, packs[d], mt, M @ mat(0, s[0], s[1]))
    camera(sc, (0, 3.2 - (rows - 1) * 1.37, 12), (0, 0.62 - (rows - 1) * 1.37, 0), ortho=3.1 * cols)
    render(sc, path)
