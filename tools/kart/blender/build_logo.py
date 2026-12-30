"""blender -b --factory-startup --python tools/kart/blender/build_logo.py -> art/ui/ui/logo_ru.png, logo_en.png
The name of the game out of cubes, every cell is a block with its own shade."""
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import *  # noqa: E402,F403
import look  # noqa: E402
from letters import SEA, SUN, word  # noqa: E402

def logo(name, a, b):
    sc = look.scene(1640, 760, 64, sun=(-0.35, 0.85, 0.75), power=3.0)
    m = look.material(name="logo")
    ga, wa = word(a, SUN, 1)
    gb, wb = word(b, SEA, 2)
    k = 34.0 / max(wa, 30)
    look.obj("a", arrays(ga, 40), m, mat(-1.2, 8.3, 0, 0, min(1.2, k), 0, 4))
    look.obj("b", arrays(gb, 40), m, mat(0.9, -1.4, 0.6, 0, min(1.05, 40.0 / wb), 0, 4))
    look.camera(sc, (5, 13.5, 60), (0, 7.0, 0), 30, ortho=47.5)
    look.render(sc, os.path.join(ROOT, "dist", name + ".png"))


logo("logo_ru", "ЛАПЫ", "НА РУЛЬ")
logo("logo_en", "TURBO", "PAWS")
for n in ("logo_ru", "logo_en"):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(ROOT, "dist", n + ".png"), "-vf", "scale=820:380:flags=area", os.path.join(ROOT, "art", "ui", "ui", n + ".png")], check=True)
