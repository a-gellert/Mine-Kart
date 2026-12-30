"""blender -b --factory-startup --python tools/kart/blender/build_cover.py -- [names] [--draft]
Store art made from the models of the game -> dist/store_raw/<name>.png; the logo is put on top by tools/kart/gen_store.js."""
import math
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import *  # noqa: E402,F403
import numpy as np  # noqa: E402
import bpy  # noqa: E402
import blk  # noqa: E402
import blockkart as BLK  # noqa: E402
import build_items as IT  # noqa: E402
import look  # noqa: E402
import props as PR  # noqa: E402
import vox  # noqa: E402
from blk import Cells  # noqa: E402

OUT = os.path.join(ROOT, "dist", "store_raw")
CACHE = {}
HALF = 6  # half of the road in blocks


def packed(name, make, size=0.0):
    """size: edge of the cubes for the models that are drawn smooth."""
    if name not in CACHE:
        g = make()
        CACHE[name] = g if isinstance(g, dict) else vox.cubes(g.oriented(), size) if size else arrays(g.oriented(), 40)
    return CACHE[name]


def picture(name, file, rough=0.9):
    """Material of the ground: the pixel texture of the game times the vertex colour."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = rough
    im = nt.nodes.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(os.path.join(ROOT, "art", "textures", file))
    im.interpolation = "Closest"
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs["Factor"].default_value = 1
    nt.links.new(im.outputs[0], mx.inputs[6])
    nt.links.new(at.outputs["Color"], mx.inputs[7])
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


class Quads:
    """Faces with a texture: 16 pixels in a metre."""

    def __init__(self):
        self.p, self.t, self.c = [], [], []

    def add(self, pts, uv, k):
        self.p += pts
        self.t += uv
        self.c += [k] * 4

    def top(self, x, y, z, k):
        self.add([(x, y, z), (x, y, z + 1), (x + 1, y, z + 1), (x + 1, y, z)], [(x / 2, z / 2), (x / 2, (z + 1) / 2), ((x + 1) / 2, (z + 1) / 2), ((x + 1) / 2, z / 2)], k)

    def side(self, a, b, y, h, k):
        """a, b: lower corners as seen from outside, left to right."""
        u = (a[0] + a[1]) / 2
        self.add([(a[0], y, a[1]), (b[0], y, b[1]), (b[0], y + h, b[1]), (a[0], y + h, a[1])], [(u, 1 - h), (u + 0.5, 1 - h), (u + 0.5, 1), (u, 1)], k)

    def obj(self, name, mtl):
        if not self.p:
            return
        me = bpy.data.meshes.new(name)
        n = len(self.p) // 4
        me.from_pydata([(x, -z, y) for x, y, z in self.p], [], [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)])
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(self.t, np.float32).ravel())
        c = np.ones((len(self.p), 4), np.float32)
        c[:, :3] = np.array(self.c, np.float32)[:, None]
        me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())
        me.materials.append(mtl)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, me))


def bend(z):
    """The road comes out of a bend behind the karts."""
    q = max(0.0, -z - 6)
    return 0.012 * q * q


def wave(x, z):
    return math.sin(x * 0.31 + 1.7) * math.cos(z * 0.23) + 0.6 * math.sin(x * 0.13 - z * 0.17)


def height(x, z):
    """Block (x, z) -> its top in metres, what it is made of."""
    u = x - round(bend(z))
    if -HALF <= u < HALF:
        return 0.0, "road"
    if u in (-HALF - 1, HALF):
        return 0.25, "curb"
    if u < 0:
        d = -u - HALF - 1
        return (0.0 if d < 9 + wave(x, z) else -1.0 if d < 12 + wave(z, x) else -2.0), "sand"
    d = u - HALF
    if d < 4 + 0.7 * wave(x, z):
        return 0.0, "sand"
    return float(min(9, 1 + int((d - 4) * 0.42 + 0.9 * wave(x, z)))), "grass"


def ground():
    kinds = dict(road=("t_asphalt.png", "t_asphalt.png"), sand=("t_sand.png", "s_sand.png"), grass=("t_grass.png", "s_grass.png"), dirt=(None, "d_beach.png"))
    T, W = {k: Quads() for k in kinds}, {k: Quads() for k in kinds}
    curb = Geo()
    rnd = random.Random(4)
    H = {}
    for z in range(-84, 16):
        for x in range(-34, 66):
            H[x, z] = height(x, z)
    for (x, z), (y, kind) in H.items():
        k = 1 + rnd.uniform(-0.05, 0.05)
        if kind == "curb":
            c = (rgb("f2333f"), rgb("ffffff"))[(z // 2) % 2]
            curb += box((x + 0.5, y - 0.25, z + 0.5), (1, 0.5, 1), tuple(v * k for v in c), SKIN)
            continue
        T[kind].top(x, y, z, k)
        for dx, dz, a, b in ((0, 1, (x, z + 1), (x + 1, z + 1)), (1, 0, (x + 1, z + 1), (x + 1, z)), (-1, 0, (x, z), (x, z + 1)), (0, -1, (x + 1, z), (x, z))):
            q = H.get((x + dx, z + dz))
            if q is None or q[0] >= y:
                continue
            t, first = y, True
            while t > q[0] + 0.01:
                h = min(1.0, t - q[0])
                W[kind if first or kind == "sand" else "dirt"].side(a, b, t - h, h, k)
                t, first = t - h, False
    for k, (a, b) in kinds.items():
        if a:
            T[k].obj("top_" + k, picture("top_" + k, a, 0.7 if k == "road" else 0.95))
        W[k].obj("side_" + k, picture("side_" + k, b))
    paint = look.material(name="paint")
    look.obj("curbs", arrays(curb.oriented(), 40), paint)
    g = Geo()
    for i in range(12):
        za = 12 - i * 5
        g += box((round(bend(za) * 4) / 4, 0.005, za), (0.25, 0.02, 2.5), rgb("ffd84a"), SKIN)
    look.obj("dashes", arrays(g.oriented(), 40), paint)
    sea = Geo()
    for z in range(-90, 9):  # near the shore it is made of plates, far away of one sheet
        for x in range(-60, -12):
            t = rnd.random()
            c = rgb("2ec4e6") if t < 0.62 else rgb("49d6f0") if t < 0.93 else rgb("c8f8ff")
            sea += box((x * 2 + 38.0, -0.62 - 0.03 * rnd.random(), z * 2 + 20.0), (2, 0.1, 2), c, SKIN)
    look.obj("sea", arrays(sea.oriented(), 40), look.material(name="sea"))
    far = Geo()
    far += box((-300, -0.9, -200), (700, 0.1, 700), rgb("2ab4e0"), SKIN)
    look.obj("far", arrays(far.oriented(), 40), look.material(name="far"))


def box(c, size, color, code=MATTE):
    x, y, z = (v / 2 for v in size)
    return blk.box(c[0] - x, c[0] + x, c[1] - y, c[1] + y, c[2] - z, c[2] + z, color, code, skip="")


def scenery(tall=False):
    m = look.material(name="props")

    def put(name, make, x, y, z, yaw=0, s=1.0, size=0.0):
        look.obj(name, packed(name, make, size), m, mat(x, y, z, yaw, s))

    def on(x, z):
        return height(math.floor(x), math.floor(z))[0]
    put("gate", lambda: PR.start_gate(7.6), bend(-27), 0, -27, 12, 1.1)
    for i, (x, z, s, yaw) in enumerate(((-10.5, -3, 1.05, 20), (-13.5, -13, 1.25, 80), (-9.5, -22, 1.1, 160), (10.6, -4, 1.1, 200), (14.0, -10, 1.35, 250), (12.5, -21, 1.2, 310), (19, -26, 1.4, 20), (-14, -34, 1.3, 40), (25, -16, 1.4, 90))):
        X = x + bend(z) * 0.6
        put("palm%d" % (i % 4), lambda q=i % 4: PR.palm(7.5 + q * 0.6, 1.6, q + 1), X, on(X, z) - 0.1, z, yaw, s)
    for i, (x, z) in enumerate(((-8.8, 1.0), (9.0, 0.5), (11.5, -6.5), (-11, -8), (9.6, -13))):
        put("bush%d" % (i % 3), lambda q=i % 3: PR.bush(1.0, q + 1, flowers=(PR.PINK, PR.YEL, PR.WHITE_)), x, on(x, z) - 0.05, z, i * 70, 0.9)
    for i in range(16):
        s = 1 if i % 2 else -1
        z = -6.5 - (i // 2) * 1.35
        put("fan%d" % (i % 8), lambda q=i: PR.fan(PR.GAY[q % 7], q), s * (8.4 + (i % 3) * 0.5) + bend(z), 0, z, -90 * s + s * 40, 1.25)
    put("umb1", lambda: PR.umbrella(), -9.8, 0, -5.5, 0, 1.1, 0.2)
    put("umb2", lambda: PR.umbrella(PR.BLUE, PR.WHITE_), 10.4, 0, -1.8, 0, 1.1, 0.2)
    put("light", lambda: PR.lighthouse(), 34, 8, -46, 0, 1.1, 0.5)
    put("sail", lambda: PR.sailboat(), -30, -0.6, -34, 60, 1.3, 0.3)
    put("sail2", lambda: PR.sailboat(PR.BLUE), -46, -0.6, -60, 100, 1.4, 0.3)
    put("bal", lambda: PR.balloon(), -17, 15, -44, 0, 1.0, 0.5)
    put("bal2", lambda: PR.balloon(PR.BLUE, PR.WHITE_, PR.YEL), 24, 24 if tall else 18, -58, 0, 1.0, 0.5)
    put("isl", lambda: PR.island(), -80, -1, -150, 0, 1.0)
    for i, (x, y, z, s) in enumerate(((-34, 20, -90, 1.0), (30, 28, -100, 1.3), (-6, 34, -120, 1.2), (-70, 36, -130, 1.5), (64, 22, -110, 1.2), (8, 66, -130, 1.5), (-40, 60, -120, 1.2), (44, 54, -120, 1.3))):
        put("cl%d" % (i % 3), lambda q=i % 3: PR.cloud(q + 1), x, y, z, 0, s)


BRIGHT = {}


def glow(c, p):
    if (c, p) not in BRIGHT:
        BRIGHT[c, p] = light_mat("glow", rgb(c), p)
    return BRIGHT[c, p]


def cube(p, a, c=None, turn=(0, 0, 0), mtl=None, color=(1, 1, 1), code=SKIN):
    look.obj("cube", arrays(box((0, 0, 0), (a, a, a), color, code).oriented(), 40), mtl or glow(*c), mat(*p, turn[0], 1.0, turn[1], turn[2]))


def rider(driver, kart, x, y, z, yaw, pitch=0, roll=0, levels=(2, 2), boost=None, paint=None, steer=0):
    M = mat(x, y, z, yaw, 1.0, pitch, roll)
    m = look.material(name=kart)
    for a, _, w in BLK.parts(kart, driver, M, levels, paint, steer):
        look.obj(kart, a, m, w)
    if boost:
        flame(M, boost, BLK.db()[kart + str(levels[0])])


def flame(M, kind, d):
    """Fire of cubes out of the back: white in the middle, then yellow, then red."""
    cols = dict(fire=(("fff6c0", 9), ("ffb02a", 5), ("ff5a14", 3.2)), blue=(("f0fcff", 9), ("58d0ff", 5.5), ("1f7dff", 3.6)), pink=(("fff0fa", 9), ("ff8fd8", 5.5), ("ff2f9e", 3.6)))[kind]
    rnd = random.Random(7)
    z0 = float(np.array(d["pos"], np.float32).reshape(-1, 3)[:, 2].min())
    for s in (-0.3, 0.3):
        for i in range(26):
            t = (i / 26) ** 0.9
            r = 0.15 * (1 - t) + 0.05
            c = cols[0 if t < 0.25 else 1 if t < 0.6 else 2]
            p = M @ mat(s + rnd.uniform(-r, r), 0.55 + rnd.uniform(-r, r) + t * 0.1, z0 - 0.05 - t * 1.5, rnd.uniform(0, 90) * t)
            a = 0.24 * (1 - t) + 0.07
            look.obj("fire", arrays(box((0, 0, 0), (a, a, a), (1, 1, 1), SKIN).oriented(), 40), glow(*c), p)


def sparks(x, y, z, n, c, seed, to=(-1, 0.6, -0.6), spread=0.9, size=1.0):
    rnd = np.random.default_rng(seed)
    for _ in range(n):
        t = rnd.uniform(0.15, 1.0) ** 0.7
        p = [t * 1.7 * to[i] + rnd.normal(0, 0.24 * spread) * (0.4 + t) for i in range(3)]
        cube((x + p[0], max(0.05, y + p[1]), z + p[2]), rnd.uniform(0.035, 0.085) * size * (1.2 - 0.6 * t), (c, 7), (rnd.uniform(0, 90), rnd.uniform(0, 90), 0))


def smoke(x, y, z, n, seed, to=(-1, 0.2, -1), size=1.0):
    rnd = np.random.default_rng(seed)
    m = look.material(name="smoke")
    for i in range(n * 3):
        t = (i / 3 + 0.5) / n
        a = (0.16 + 0.34 * t) * rnd.uniform(0.7, 1.2) * size
        g = 0.86 + rnd.uniform(0, 0.14)
        cube((x + to[0] * t * 2.4 + rnd.normal(0, 0.2), y + a * 0.5 + to[1] * t + abs(rnd.normal(0, 0.12)), z + to[2] * t * 2.4 + rnd.normal(0, 0.2)), a, None, (rnd.uniform(0, 90), 0, 0), m, (g, g, min(1, g + 0.03)), MATTE)


def tiles():
    t = open(os.path.join(ROOT, "src", "data", "gen", "tiles.lua"), encoding="utf-8").read()
    return {n: (int(i) % 8 * 32 + 8, int(i) // 8 * 32 + 8) for n, i in re.findall(r"(\w+) = (\d+)", t)}


def bricks(lst):
    """Blocks of the workshop: (name, x, y, z, size, yaw, pitch, roll)."""
    T, px = tiles(), BLK.db()["#"]
    m = look.material(name="bricks")
    for name, x, y, z, a, yaw, pitch, roll in lst:
        g = Geo()
        M = mat(x, y, z, yaw, 1.0, pitch, roll)
        c = Cells(a / 16)
        for f, tile in enumerate((name, name, name, name, name + "_top", name + "_top")):
            tx, ty = T.get(tile) or T[name]
            for i in range(16):
                for j in range(16):
                    col = tuple(float(v) for v in px[255 - ty - (15 - j), tx + i])
                    q = ((i, j, 15), (15, j, 15 - i), (15 - i, j, 0), (0, j, i), (i, 15, 15 - j), (i, 0, j))[f]
                    c.put(*q, col, GLOW if name in ("glow", "spark") else SKIN)
        look.obj(name, arrays(c.geo((-8 * a / 16,) * 3, low=-99), 40), m, M)


def blast(x, y, z, seed, n=26, cols=("2f6fe0", "fdfdff", "ff8a2a")):
    """A hit: blocks of a kart fly around, fire in the middle."""
    rnd = np.random.default_rng(seed)
    m = look.material(name="blast")
    for i in range(n):
        d = rnd.normal(0, 1, 3)
        d /= np.linalg.norm(d)
        r = rnd.uniform(0.9, 2.3)
        cube((x + d[0] * r, y + abs(d[1]) * r * 1.2 + 0.1, z + d[2] * r), 0.25, None, tuple(rnd.uniform(0, 90, 3)), m, rgb(cols[i % len(cols)]), SKIN)
    for i in range(46):
        d = rnd.normal(0, 0.55, 3)
        q = np.linalg.norm(d)
        cube((x + d[0], max(0.2, y + d[1]), z + d[2]), rnd.uniform(0.18, 0.42), (("fff6c0", 8) if q < 0.55 else ("ffb02a", 5) if q < 1.0 else ("ff5a14", 3)), (rnd.uniform(0, 90), 0, 0))


def things(lst):
    m = look.material(name="items")
    for n, x, y, z, yaw, pitch, s in lst:
        look.obj(n, packed("it_" + n, lambda: getattr(IT, n)(), IT.CUBE.get(n, 0)), m, mat(x, y, z, yaw, s, pitch))


def group_wide():
    rider("fox", "buggy", 0.45, 0.02, 0.3, -30, roll=-4, boost="blue", steer=26)
    sparks(1.55, 0.12, -0.75, 40, "5ad0ff", 1, (0.9, 0.55, -0.4))
    smoke(1.6, 0.0, -1.3, 8, 2, (0.8, 0.2, -0.8))
    rider("frog", "coco", -2.75, 0.0, -1.7, 16, roll=2, boost="fire", steer=-10)
    rider("shark", "truck", 4.75, 0.60, -4.3, -30, pitch=-10, roll=14, steer=8)
    blast(3.95, 0.5, -4.1, 5)
    rider("penguin", "bath", -1.55, 0.95, -6.0, 10, pitch=5, roll=7, boost="pink")
    rider("cat", "ufo", 1.6, 0.1, -8.4, -8)
    rider("panda", "bee", -5.0, 0.0, -6.6, 18)
    rider("bull", "hotrod", 5.6, 0.0, -9.6, -20)
    things([("rocket", 2.05, 1.95, -2.2, 72, -4, 0.46), ("coin", -4.0, 0.62, 0.6, 40, 0, 0.42)])
    bricks([("dynamite", -1.35, 0.42, 1.65, 0.42, 28, 14, 8), ("gold", -2.15, 0.36, 0.95, 0.36, -20, 10, -8), ("diamond", 2.65, 0.42, 1.05, 0.38, 24, 12, 10), ("slime", 3.7, 0.4, -0.4, 0.38, -30, 10, 6), ("glow", -0.35, 2.35, -1.6, 0.36, 40, 24, 12)])


def group_square():
    rider("fox", "buggy", 0.30, 0.02, 0.5, -30, roll=-4, boost="blue", steer=26)
    sparks(1.40, 0.12, -0.55, 40, "5ad0ff", 1, (0.9, 0.55, -0.4))
    smoke(1.45, 0.0, -1.1, 8, 2, (0.8, 0.2, -0.8))
    rider("frog", "coco", -2.05, 0.0, -2.4, 16, roll=2, boost="fire", steer=-10)
    rider("shark", "truck", 3.0, 0.6, -4.4, -30, pitch=-10, roll=14, steer=8)
    blast(2.2, 0.5, -4.1, 5)
    rider("penguin", "bath", -0.75, 1.25, -6.2, 8, pitch=5, roll=7, boost="pink")
    rider("panda", "bee", -3.9, 0.0, -7.8, 14)
    rider("bull", "hotrod", 4.6, 0.0, -9.6, -16)
    things([("rocket", 1.25, 2.15, -2.6, 72, -4, 0.44)])
    bricks([("dynamite", -1.25, 0.42, 1.75, 0.42, 28, 14, 8), ("gold", -1.75, 0.36, 0.75, 0.36, -20, 10, -8), ("diamond", 1.95, 0.42, 1.35, 0.38, 24, 12, 10), ("glow", -0.65, 2.45, -1.6, 0.36, 40, 24, 12)])


def group_tall():
    rider("fox", "buggy", 0.12, 0.02, 0.8, -30, roll=-4, boost="blue", steer=26)
    sparks(1.15, 0.12, -0.25, 40, "5ad0ff", 1, (0.8, 0.6, -0.4))
    smoke(1.20, 0.0, -0.8, 8, 2, (0.7, 0.25, -0.8))
    rider("frog", "coco", -1.55, 0.0, -2.5, 14, roll=2, boost="fire", steer=-10)
    rider("shark", "truck", 2.1, 0.7, -4.6, -28, pitch=-10, roll=14, steer=8)
    blast(1.45, 0.6, -4.3, 5)
    rider("penguin", "bath", -0.65, 2.25, -5.6, 8, pitch=6, roll=8, boost="pink")
    rider("panda", "bee", -2.9, 0.0, -8.2, 10)
    rider("bull", "hotrod", 3.4, 0.0, -9.6, -12)
    things([("rocket", 0.80, 2.35, -2.5, 72, -4, 0.42), ("coconut", -1.35, 2.75, -1.6, 0, 0, 0.42)])
    bricks([("dynamite", -0.95, 0.42, 2.05, 0.40, 28, 14, 8), ("diamond", 1.30, 0.42, 1.85, 0.36, 24, 12, 10), ("glow", -0.55, 2.55, -0.9, 0.34, 40, 24, 12)])


SHOTS = dict(  # width, height, group, eye, target, field of view
    wide=(1920, 1080, group_wide, (-0.5, 1.35, 6.0), (0.15, 1.75, -1.0), 68),
    square=(1200, 1200, group_square, (-0.40, 1.35, 5.8), (0.05, 2.15, -1.0), 60),
    tall=(1080, 1920, group_tall, (-0.25, 1.25, 5.2), (0.0, 2.55, -1.0), 80),
)


def icon(draft):
    s = look.scene(1024, 1024, 24 if draft else 96, transparent=True, power=3.4)
    rider("fox", "buggy", 0, 0, 0, -22, roll=-4, levels=(1, 1), steer=26)
    look.camera(s, (-0.25, 1.45, 4.3), (0.02, 0.80, 0.0), 36)
    look.render(s, os.path.join(OUT, "icon.png"))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    draft = "--draft" in args
    want = [a for a in args if not a.startswith("--")] or [*SHOTS, "icon"]
    os.makedirs(OUT, exist_ok=True)
    for n in want:
        BRIGHT.clear()  # the materials go away with the scene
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
