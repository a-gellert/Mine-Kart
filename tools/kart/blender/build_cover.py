"""blender -b --factory-startup --python tools/kart/blender/build_cover.py -- [names] [--draft]
Store art made from the models of the game -> dist/store_raw/<name>.png; the logo is put on top by tools/kart/gen_store.js."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo  # noqa: E402

geo.FINE = 2
from geo import *  # noqa: E402,F403
import numpy as np  # noqa: E402
import bpy  # noqa: E402
import build_items as IT  # noqa: E402
import build_karts as BK  # noqa: E402
import drivers as DR  # noqa: E402
import karts as KA  # noqa: E402
import look  # noqa: E402
import props as PR  # noqa: E402

OUT = os.path.join(ROOT, "dist", "store_raw")
W1 = (1.0, 1.0, 1.0)
CACHE = {}


def packed(name, make, sharp=50):
    if name not in CACHE:
        g = make()
        CACHE[name] = g if isinstance(g, dict) else arrays(g.oriented(), sharp)
    return CACHE[name]


def textured(name, path, tile, tint=(1, 1, 1), rough=0.8, bump=0.0):
    """Ground: a texture of the game laid flat, tile in metres."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = rough
    co = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / tile,) * 3
    im = nt.nodes.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(path)
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs["Factor"].default_value = 1
    mx.inputs[7].default_value = (*tint, 1)
    nt.links.new(co.outputs["Position"], mp.inputs[0])
    nt.links.new(mp.outputs[0], im.inputs[0])
    nt.links.new(im.outputs[0], mx.inputs[6])
    nt.links.new(mx.outputs[2], bs.inputs["Base Color"])
    return m


def light_mat(name, color, power):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*[v ** 2.2 for v in color], 1)
    e.inputs[1].default_value = power
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def sheet_mesh(name, fn, nu, nv, mtl):
    """A bent sheet: fn(a, b) with a, b in 0..1 -> x, y, z."""
    v = []
    for j in range(nv + 1):
        for i in range(nu + 1):
            x, y, z = fn(i / nu, j / nv)
            v.append((x, -z, y))
    f = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    me.materials.append(mtl)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def bend(z):
    """The road comes out of a bend behind the karts."""
    q = max(0.0, -z - 6)
    return 0.012 * q * q


def rise(z):
    q = max(0.0, -z - 10)
    return 0.0016 * q * q


def ground(half=6.4):
    tex = lambda n: os.path.join(ROOT, "art", "textures", n)
    road = textured("road", tex("t_asphalt.png"), 5, (0.92, 0.94, 1.06), 0.62)
    sand = textured("sand", tex("t_sand.png"), 6, (1.10, 1.04, 0.94), 0.95)
    paint = look.material(name="paint")
    z = lambda b: 16 - b * 90
    sheet_mesh("road", lambda a, b: (bend(z(b)) + (a * 2 - 1) * half, rise(z(b)), z(b)), 4, 60, road)
    for s in (-1, 1):
        def side(a, b, s=s):
            u = half + 0.02 + a * a * 70
            y = -0.03 - 0.10 * min(1, a * 8) + (0.25 * math.sin(u * 0.5 + z(b) * 0.21) * min(1, a * 3)) - (max(0, u - 17) * 0.09 if s < 0 else -max(0, u - 9) * 0.10)
            return bend(z(b)) + s * u, rise(z(b)) + y, z(b)
        sheet_mesh("sand%d" % s, side, 40, 60, sand)
    sea = bpy.data.materials.new("sea")
    sea.use_nodes = True
    b = sea.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.01, 0.36, 0.60, 1)
    b.inputs["Roughness"].default_value = 0.12
    n = sea.node_tree.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 0.9
    bu = sea.node_tree.nodes.new("ShaderNodeBump")
    bu.inputs["Strength"].default_value = 0.35
    sea.node_tree.links.new(n.outputs[0], bu.inputs["Height"])
    sea.node_tree.links.new(bu.outputs[0], b.inputs["Normal"])
    sheet_mesh("sea", lambda a, c: (-12 - a * 400, -0.62, 30 - c * 500), 2, 2, sea)
    g = Geo()
    for i in range(24):  # red and white curbs, dashes
        for s in (-1, 1):
            for k in range(2):
                za = 14 - i * 3.0 - k * 1.5
                c = (rgb("f2333f"), rgb("ffffff"))[k]
                g += rbox((bend(za) + s * (half - 0.1), rise(za) + 0.03, za), (0.75, 0.16, 1.5), 0.05, c, 0 + SKIN)
    for i in range(12):
        za = 12 - i * 5.2
        g += rbox((bend(za), rise(za) + 0.005, za), (0.26, 0.02, 2.5), 0.005, rgb("ffd84a"), SKIN)
    look.obj("curbs", arrays(g.oriented(), 40), paint)


def scenery(tall=False):
    m = look.material(name="props")

    def put(name, make, x, y, z, yaw=0, s=1.0, sharp=50):
        look.obj(name, packed(name, make, sharp), m, mat(x, y, z, yaw, s))
    put("gate", lambda: PR.start_gate(7.6), bend(-27), rise(-27), -27, 12, 1.1)
    for i, (x, z, s, yaw) in enumerate(((-10.5, -3, 1.05, 20), (-13.5, -13, 1.25, 80), (-9.5, -22, 1.1, 160), (10.2, -4, 1.1, 200), (14.0, -10, 1.35, 250), (12.5, -21, 1.2, 310), (19, -26, 1.4, 20), (-16, -34, 1.3, 40), (25, -16, 1.4, 90))):
        put("palm%d" % (i % 4), lambda q=i % 4: PR.palm(7.5 + q * 0.6, 1.6, q + 1), x + bend(z) * 0.6, -0.2, z, yaw, s)
    for i, (x, z) in enumerate(((-8.8, 1.0), (9.0, 0.5), (11.5, -6.5), (-11, -8), (9.6, -13))):
        put("bush%d" % (i % 3), lambda q=i % 3: PR.bush(1.0, q + 1, flowers=(PR.PINK, PR.YEL, PR.WHITE_)), x, -0.1, z, i * 70, 0.9)
    for i in range(16):
        s = 1 if i % 2 else -1
        z = -6.5 - (i // 2) * 1.25
        put("fan%d" % (i % 8), lambda q=i: PR.fan(PR.GAY[q % 7], q), s * (7.9 + (i % 3) * 0.5) + bend(z), rise(z), z, -90 * s + s * 40, 1.25)
    put("umb1", lambda: PR.umbrella(), -9.6, -0.1, -5.5, 20, 1.1)
    put("umb2", lambda: PR.umbrella(PR.BLUE, PR.WHITE_), 10.8, -0.1, -1.8, 20, 1.1)
    put("surf", lambda: PR.surfboard(), -8.6, 0, -2.0, 30, 1.1)
    put("surf2", lambda: PR.surfboard(PR.PINK, PR.WHITE_), -8.0, 0, -3.0, 10, 1.0)
    put("light", lambda: PR.lighthouse(), 34, 3, -46, 0, 1.1)
    put("sail", lambda: PR.sailboat(), -30, -0.6, -34, 60, 1.3)
    put("sail2", lambda: PR.sailboat(PR.BLUE), -46, -0.6, -60, 100, 1.4)
    put("bal", lambda: PR.balloon(), -17, 15, -44, 0, 1.0)
    put("bal2", lambda: PR.balloon(PR.BLUE, PR.WHITE_, PR.YEL), 24, 22 if tall else 17, -58, 0, 1.0)
    put("isl", lambda: PR.island(), -80, -1, -150, 0, 1.0)
    for i, (x, y, z, s) in enumerate(((-34, 20, -90, 1.0), (30, 26, -100, 1.3), (-6, 32, -120, 1.2), (-70, 34, -130, 1.5), (64, 18, -110, 1.2), (8, 62, -130, 1.5), (-40, 58, -120, 1.2), (44, 52, -120, 1.3))):
        put("cl%d" % (i % 3), lambda q=i % 3: PR.cloud(q + 1), x, y, z, i * 40, s)


PACKS, GEOS, KIT = {}, {}, {}


def laughing_fox():
    d = DR.fox()
    red, pink = rgb("8c1c28"), rgb("ff8a94")
    d.head += DR.ellipsoid((0, 0.560, 0.330), (0.078, 0.056, 0.070), 14, 9, red, SKIN)
    d.head += DR.ellipsoid((0, 0.532, 0.345), (0.050, 0.030, 0.060), 12, 7, pink, SKIN)
    return d




def rider(driver, kart, x, y, z, yaw, pitch=0, roll=0, levels=(2, 2, 2, 2), s=1.0, boost=None, paint=None, steer=0):
    if kart not in GEOS:
        GEOS[kart] = dict(KA.LIST)[kart]().finish()
        PACKS[kart] = KA.pack(GEOS[kart])
    if driver not in PACKS:
        PACKS[driver] = (laughing_fox if driver == "fox" else dict(DR.LIST)[driver])().pack()
    if not KIT:
        KIT.update(KA.kits())
    p = paint or BK.PAINTS[kart]
    mt = look.material(rgb(p[0]), rgb(p[1]), "%s_%s" % (driver, kart))
    M = mat(x, y, z, yaw, s, pitch, roll)
    k = GEOS[kart]
    look.obj(kart, PACKS[kart], mt, M)
    for q, a, b, c, sx, sy, sz in k.kit_places(levels):
        front = q.startswith("wheel") and c > 0
        look.obj(q, KIT[q], mt, M @ mat(a, b, c, steer if front else 0, (sx, sy, sz)))
    seat = k.seat
    look.obj(driver, PACKS[driver], mt, M @ mat(0, seat[0], seat[1]))
    if boost:
        flame(M, k, boost)


def flame(M, k, kind):
    """Three shells of fire out of the back."""
    cols = dict(fire=(("ff5a14", 3.5, 1.0), ("ffb02a", 6, 0.68), ("fff6c0", 10, 0.38)), blue=(("1f7dff", 4, 1.0), ("58d0ff", 7, 0.68), ("f0fcff", 11, 0.38)), pink=(("ff2f9e", 4, 1.0), ("ff8fd8", 7, 0.68), ("fff0fa", 11, 0.38)))[kind]
    for s in (-0.30, 0.30):
        for c, p, q in cols:
            g = lathe([(0.0, 0.0), (0.17 * q, 0.10), (0.21 * q, 0.34), (0.15 * q, 0.80 * (0.4 + 0.6 * q)), (0.0, 1.7 * (0.35 + 0.65 * q))], 16, W1, SKIN).rot(rx=-90)
            look.obj("flame", arrays(g.oriented(), 60), light_mat("fl", rgb(c), p), M @ mat(s, 0.52, -1.25))


def sparks(x, y, z, n, c, seed, to=(-1, 0.6, -0.6), spread=0.9, size=1.0):
    rnd = np.random.default_rng(seed)
    g = Geo()
    for _ in range(n):
        t = rnd.uniform(0.15, 1.0) ** 0.7
        p = [t * 1.7 * to[i] + rnd.normal(0, 0.24 * spread) * (0.4 + t) for i in range(3)]
        r = rnd.uniform(0.014, 0.034) * size * (1.2 - 0.6 * t)
        d = Vector(p).normalized()
        a = Vector((x + p[0], max(0.04, y + p[1]), z + p[2]))
        g += tube([tuple(a - d * r * 3.2), tuple(a), tuple(a + d * r * 3.2)], [r * 0.1, r, r * 0.1], 5, W1, SKIN)
    look.obj("sparks", arrays(g.oriented(), 40), light_mat("sp", rgb(c), 9))


def smoke(x, y, z, n, seed, to=(-1, 0.2, -1), c="ffffff", size=1.0):
    rnd = np.random.default_rng(seed)
    g = Geo()
    for i in range(n):
        t = (i + 0.5) / n
        r = (0.16 + 0.34 * t) * rnd.uniform(0.8, 1.2) * size
        g += ellipsoid((x + to[0] * t * 2.4 + rnd.normal(0, 0.12), y + r * 0.7 + to[1] * t, z + to[2] * t * 2.4 + rnd.normal(0, 0.14)), (r, r * 0.86, r), 14, 9, rgb(c), MATTE)
    look.obj("smoke", arrays(g.oriented(), 70), look.material(name="smoke"))


def things(lst):
    m = look.material(name="items")
    for n, x, y, z, yaw, pitch, s in lst:
        a = packed("it_" + n, getattr(IT, n), 55)
        look.obj(n, a, m, mat(x, y, z, yaw, s, pitch))


def group_wide():
    rider("fox", "buggy", 0.35, 0.05, 0.5, -24, roll=-5, boost="blue", steer=26)
    sparks(1.30, 0.12, -0.35, 60, "5ad0ff", 1, (0.9, 0.55, -0.4))
    smoke(1.35, 0.0, -0.9, 9, 2, (0.8, 0.2, -0.8))
    rider("frog", "coco", -3.05, 0.0, -0.9, 14, roll=3, boost="fire", steer=-10)
    rider("shark", "truck", 3.55, 0.0, -2.6, -16, steer=8)
    rider("penguin", "bath", -1.75, 0.85, -5.0, 10, pitch=5, roll=7, boost="pink")
    rider("cat", "ufo", 1.55, 0.1, -6.2, -8)
    rider("panda", "bee", -5.0, 0.0, -6.0, 18)
    rider("bull", "hotrod", 5.4, 0.0, -7.6, -20)
    things([("rocket", -1.75, 1.75, -0.6, 24, -8, 0.42), ("coconut", 2.35, 1.75, 0.4, 0, 0, 0.42), ("coin", -1.9, 0.62, 1.7, 30, 0, 0.42), ("coin", -2.6, 0.62, 0.9, 50, 0, 0.42), ("coin", 2.9, 0.62, 1.2, -30, 0, 0.42)])


def group_square():
    rider("fox", "buggy", 0.25, 0.05, 0.7, -24, roll=-5, boost="blue", steer=26)
    sparks(1.20, 0.12, -0.15, 60, "5ad0ff", 1, (0.9, 0.55, -0.4))
    smoke(1.25, 0.0, -0.7, 8, 2, (0.8, 0.2, -0.8))
    rider("frog", "coco", -2.15, 0.0, -1.9, 16, roll=3, boost="fire", steer=-10)
    rider("shark", "truck", 2.55, 0.0, -3.2, -16, steer=8)
    rider("penguin", "bath", -0.75, 1.15, -5.4, 8, pitch=5, roll=7, boost="pink")
    rider("panda", "bee", -3.9, 0.0, -7.2, 14)
    rider("bull", "hotrod", 4.4, 0.0, -8.4, -16)
    things([("rocket", -1.35, 2.05, -0.9, 24, -8, 0.42), ("coin", -1.55, 0.62, 1.6, 30, 0, 0.42), ("coin", 2.05, 0.62, 1.3, -30, 0, 0.42)])


def group_tall():
    rider("fox", "buggy", 0.10, 0.05, 1.0, -24, roll=-5, boost="blue", steer=26)
    sparks(1.05, 0.12, 0.15, 60, "5ad0ff", 1, (0.8, 0.6, -0.4))
    smoke(1.10, 0.0, -0.4, 8, 2, (0.7, 0.25, -0.8))
    rider("frog", "coco", -1.55, 0.0, -2.0, 14, roll=3, boost="fire", steer=-10)
    rider("shark", "truck", 1.75, 0.0, -3.4, -14, steer=8)
    rider("penguin", "bath", -0.55, 2.15, -4.8, 8, pitch=6, roll=8, boost="pink")
    rider("panda", "bee", -2.9, 0.0, -7.6, 10)
    rider("bull", "hotrod", 3.2, 0.0, -8.6, -12)
    things([("rocket", -0.95, 2.35, -1.2, 24, -8, 0.42), ("coin", -1.05, 0.62, 2.0, 30, 0, 0.40), ("coin", 1.35, 0.62, 1.8, -30, 0, 0.40), ("coconut", 1.35, 2.15, -0.6, 0, 0, 0.42)])


SHOTS = dict(  # width, height, group, eye, target, field of view
    wide=(1920, 1080, group_wide, (-0.5, 1.35, 6.0), (0.15, 1.75, -1.0), 68),
    square=(1200, 1200, group_square, (-0.40, 1.35, 5.8), (0.05, 2.15, -1.0), 60),
    tall=(1080, 1920, group_tall, (-0.25, 1.25, 5.2), (0.0, 2.55, -1.0), 80),
)


def icon(draft):
    s = look.scene(1024, 1024, 24 if draft else 96, transparent=True, power=3.4)
    rider("fox", "buggy", 0, 0, 0, -22, roll=-4, levels=(0, 0, 2, 0), steer=26)
    look.camera(s, (-0.25, 1.35, 3.4), (0.02, 0.86, 0.0), 36)
    look.render(s, os.path.join(OUT, "icon.png"))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    draft = "--draft" in args
    want = [a for a in args if not a.startswith("--")] or [*SHOTS, "icon"]
    os.makedirs(OUT, exist_ok=True)
    for n in want:
        if n == "icon":
            icon(draft)
            continue
        w, h, group, eye, to, fov = SHOTS[n]
        sc = look.scene(w, h, 16 if draft else 96, sky=((0.02, 0.22, 0.86), (0.50, 0.84, 1.0)), sun=(-0.45, 0.62, 0.62), power=4.4, transparent=False)
        if draft:
            sc.render.resolution_percentage = 50
        ramp = [q for q in sc.world.node_tree.nodes if q.type == "VALTORGB"][0].color_ramp
        ramp.elements[2].position = 0.80
        ground()
        scenery(n == "tall")
        group()
        look.camera(sc, eye, to, fov)
        look.render(sc, os.path.join(OUT, n + ".png"))
        print("COVER", n, flush=True)


main()
