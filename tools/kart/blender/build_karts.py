"""blender -b --factory-startup --python tools/kart/blender/build_karts.py -- [names] [--preview=file.png] [--angle=deg]
Karts and drivers -> art/models/karts, art/models/drivers, src/data/gen/kart_geo.lua. The preview is a Cycles picture of all of them."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import *  # noqa: E402,F403
import drivers as DR  # noqa: E402
import karts as KA  # noqa: E402

ART = os.path.join(ROOT, "art", "models")
PAINTS = {  # default colours: first, second
    "buggy": ("ff5a2c", "ffd23a"), "coco": ("3fc75a", "ff7fa8"), "bath": ("38b6ff", "ffd23a"), "hotrod": ("e3202e", "ffb01f"),
    "bee": ("ffc61a", "ff8a1f"), "truck": ("2f6fe8", "ff7a1a"), "ufo": ("8a5cf0", "4fe0d0"), "dragster": ("f0337a", "fff3f8"),
}
ORDER = [("fox", "buggy"), ("frog", "coco"), ("penguin", "bath"), ("bull", "hotrod"), ("panda", "bee"), ("shark", "truck"), ("cat", "ufo"), ("robot", "dragster")]


def model_file(path, glb, material):
    open(path, "w", newline="\n").write('mesh: "%s"\nname: "{{NAME}}"\nmaterials {\n  name: "default"\n  material: "%s"\n}\n' % (glb, material))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in args if a.startswith("--"))
    only = [a for a in args if not a.startswith("--")]
    packs, geo = {}, {}
    for kind, lst in (("karts", KA.LIST), ("drivers", DR.LIST)):
        os.makedirs(os.path.join(ART, kind), exist_ok=True)
        for name, fn in lst:
            if only and name not in only:
                continue
            if kind == "karts":
                k = fn().finish()
                a = KA.pack(k)
                geo[name] = k
            else:
                a = fn().pack()
            packs[name] = a
            write_glb(os.path.join(ART, kind, name + ".glb"), [(name, dict(pos=a["pos"], nrm=a["nrm"], col=a["col"], uv=a["uv"], uv1=a["uv1"], tri=a["tri"]))], step=1 / 1024)
            model_file(os.path.join(ART, kind, name + ".model"), "/art/models/%s/%s.glb" % (kind, name), "/art/materials/kart.material")
            print("MODEL %s: %d verts, %d tris" % (name, len(a["pos"]), len(a["tri"])), flush=True)
    kit = KA.kits()
    if not only:
        os.makedirs(os.path.join(ART, "kits"), exist_ok=True)
        for name, a in kit.items():
            write_glb(os.path.join(ART, "kits", name + ".glb"), [(name, dict(pos=a["pos"], nrm=a["nrm"], col=a["col"], uv=a["uv"], uv1=a["uv1"], tri=a["tri"]))], step=1 / 1024)
            model_file(os.path.join(ART, "kits", name + ".model"), "/art/models/kits/%s.glb" % name, "/art/materials/kart.material")
            print("MODEL %s: %d verts" % (name, len(a["pos"])))
        s = "-- created by tools/kart/blender/build_karts.py\nreturn {\n"
        for name, k in geo.items():
            f = lambda t: "{" + ",".join("%g" % v for v in t) + "}"
            p = PAINTS[name]
            s += "%s={seat={0,%g,%g},front=%s,rear=%s,engine=%s,side=%s,wing=%s,wing_w=%g,hover=%s,paint={%s,%s}},\n" % (
                name, k.seat[0], k.seat[1], f(k.front), f(k.rear), f(k.engine), f(k.side), f(k.wing), k.wing_w, "true" if k.hover else "false",
                f(rgb(p[0])), f(rgb(p[1])))
        s += "}\n"
        open(os.path.join(ROOT, "src", "data", "gen", "kart_geo.lua"), "w", newline="\n").write(s)
    if "preview" in opt:
        import look
        for q in opt["preview"].split(","):  # file:angle:level
            f, angle, level = q.rsplit(":", 2)
            look.sheet(f, packs, kit, geo, ORDER, PAINTS, float(angle), int(level))


if __name__ == "__main__":
    main()
