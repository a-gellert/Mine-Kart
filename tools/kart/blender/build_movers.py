"""blender -b --factory-startup --python tools/kart/blender/build_movers.py [-- names] [--preview=file]
Moving obstacles of the tracks: every movers_<track>.py has MOVERS = { name: function -> Geo } -> art/models/movers/*.glb + .model
The model looks along +Z, stands on y = 0 (style "roll": the origin is the middle of the ball). Then run tools/kart/objects.py."""
import glob
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import *  # noqa: E402,F403
from karts import tagged  # noqa: E402
from vox import cubes  # noqa: E402

SIZE = dict(boulder=0.28, snowball=0.28, sweetball=0.27, fireball=0.22, pengsled=0.14)
OUT = os.path.join(ROOT, "art", "models", "movers")


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    want = [a for a in args if not a.startswith("--")]
    os.makedirs(OUT, exist_ok=True)
    shown = {}
    for p in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "movers_*.py"))):
        for name, fn in importlib.import_module(os.path.basename(p)[:-3]).MOVERS.items():
            if want and name not in want:
                continue
            g = fn()
            g.oriented()
            a = tagged(cubes(g, SIZE.get(name, 0.2), ao=0.30))
            write_glb(os.path.join(OUT, name + ".glb"), [(name, {k: a[k] for k in ("pos", "tri", "col", "nrm", "uv", "uv1")})], step=1 / 1024)
            open(os.path.join(OUT, name + ".model"), "w", newline="\n").write(
                'mesh: "/art/models/movers/%s.glb"\nname: "{{NAME}}"\nmaterials {\n  name: "default"\n  material: "/art/materials/kart.material"\n}\n' % name)
            print("MOVER %s: %d verts" % (name, len(a["pos"])))
            shown[name] = a
    for q in args:
        if q.startswith("--preview="):
            import look
            sc = look.scene(1400, 520, 24, transparent=False)
            mt = look.material((1.0, 1.0, 1.0), (1.0, 1.0, 1.0))
            for i, n in enumerate(shown):
                look.obj(n, shown[n], mt, mat((i - (len(shown) - 1) / 2) * 3.4, 0, 0, 30, 1.0))
            look.camera(sc, (0, 3, 12), (0, 1.0, 0), ortho=max(5, 3.6 * len(shown)))
            look.render(sc, q.split("=", 1)[1])


main()
