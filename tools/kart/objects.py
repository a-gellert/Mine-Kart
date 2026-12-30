"""One game object per model and one object with factories for all of them: python -B tools/kart/objects.py
-> art/objects/*.go, app/objects.go (factory ids = names of the models)"""
import glob
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
os.makedirs(os.path.join(ROOT, "art", "objects"), exist_ok=True)
names = []
for kind in ("karts", "drivers", "kits", "items", "movers"):
    for p in sorted(glob.glob(os.path.join(ROOT, "art", "models", kind, "*.model"))):
        n = os.path.basename(p)[:-6]
        n = {"karts": "kart_", "drivers": "driver_"}.get(kind, "") + n
        names.append(n)
        open(os.path.join(ROOT, "art", "objects", n + ".go"), "w", newline="\n").write('components {\n  id: "m"\n  component: "/art/models/%s/%s"\n}\n' % (kind, os.path.basename(p)))
open(os.path.join(ROOT, "art", "objects", "node.go"), "w", newline="\n").write("")
names += ["node", "block"]  # block.go: the mesh of a kart, src/view/block_mesh.lua
s = "".join('embedded_components {\n  id: "%s"\n  type: "factory"\n  data: "prototype: \\"/art/objects/%s.go\\"\\n"\n  ""\n}\n' % (n, n) for n in names)
open(os.path.join(ROOT, "app", "objects.go"), "w", newline="\n").write(s)
print(len(names), "objects")
