"""blender -b --factory-startup --python tools/kart/blender/build_karts.py -- [names]
Drivers and wheels -> art/models/drivers, art/models/kits. The karts themselves are built of blocks in the game: src/view/block_mesh.lua."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import *  # noqa: E402,F403
import drivers as DR  # noqa: E402
import wheels as WH  # noqa: E402

ART = os.path.join(ROOT, "art", "models")


def model_file(path, glb, material):
    open(path, "w", newline="\n").write('mesh: "%s"\nname: "{{NAME}}"\nmaterials {\n  name: "default"\n  material: "%s"\n}\n' % (glb, material))


def main():
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    things = [("drivers", n, fn().pack()) for n, fn in DR.LIST] + [("kits", n, a) for n, a in WH.kits().items()]
    for kind, name, a in things:
        if only and name not in only:
            continue
        os.makedirs(os.path.join(ART, kind), exist_ok=True)
        write_glb(os.path.join(ART, kind, name + ".glb"), [(name, dict(pos=a["pos"], nrm=a["nrm"], col=a["col"], uv=a["uv"], uv1=a["uv1"], tri=a["tri"]))], step=1 / 1024)
        model_file(os.path.join(ART, kind, name + ".model"), "/art/models/%s/%s.glb" % (kind, name), "/art/materials/kart.material")
        print("MODEL %s: %d verts, %d tris" % (name, len(a["pos"]), len(a["tri"])), flush=True)


if __name__ == "__main__":
    main()
