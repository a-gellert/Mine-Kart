"""blender -b --factory-startup --python tools/kart/trailer/captions.py [-- 5 6] -> dist/trailer/cap_<lang>_<n>.png
Captions of the trailer: words out of cubes on a clear background."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
from geo import *  # noqa: E402,F403
import look  # noqa: E402
from letters import FIRE, MINT, ROSE, SEA, SUN, word  # noqa: E402

WORDS = {
    "en": [("BUILD IT", SUN), ("RACE IT", SEA), ("SMASH IT", FIRE), ("WIN IT", MINT), ("KNOCKOUT", SUN), ("2 PLAYERS", ROSE)],
    "ru": [("СОБЕРИ", SUN), ("ГОНЯЙ", SEA), ("КРУШИ", FIRE), ("ПОБЕДИ", MINT), ("НА ВЫЛЕТ", SUN), ("ВДВОЁМ", ROSE)],
}
out = os.path.join(ROOT, "dist", "trailer")
os.makedirs(out, exist_ok=True)
only = [int(a) for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else None
for lang, words in WORDS.items():
    for i, (text, colors) in enumerate(words):
        if only and i + 1 not in only:
            continue
        sc = look.scene(1440, 400, 40, sun=(-0.35, 0.85, 0.75), power=3.0)
        g, w = word(text, colors, i + 5)
        look.obj("w", arrays(g, 40), look.material(name="cap"), mat(0, 0, 0, 0, 1, 0, 3))
        look.camera(sc, (4, 9.5, 60), (0, 3.0, 0), 30, ortho=max(44, w + 6))
        look.render(sc, os.path.join(out, "cap_%s_%d.png" % (lang, i + 1)))
