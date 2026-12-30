#!/usr/bin/env python3
"""
Всё, что зависит от списка готовых трасс (папки art/tracks/<id>):

  python -B tools/kart/tracks.py

- app/tracks/<id>.collection: трасса и её музыка. Коллекции, кроме первой (beach), собираются в отдельные
  пакеты packs/<id>.z и докачиваются, когда нужны (src/view/packs.lua, tools/kart/build.py);
- app/tracks.go: загрузчики этих коллекций и небо;
- src/data/tracks.lua: геометрия для правил гонки;
- src/data/vis.lua: таблицы видимости (tools/kart/cull.js).
"""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ORDER = ["beach", "jungle", "candy", "snow", "mine", "neon", "desert", "farm", "castle", "sky"]
BASE = "beach"


def save(path, text):
    path = os.path.join(ROOT, *path.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old != text:
        open(path, "w", encoding="utf-8", newline="\n").write(text)


def ready():
    return [t for t in ORDER if os.path.exists(os.path.join(ROOT, "art", "tracks", t, t + ".go"))]


def main():
    ids = ready()
    go = ""
    for t in ids:
        parts = open(os.path.join(ROOT, "art", "tracks", t, t + ".go"), encoding="utf-8").read()
        parts += 'components {\n  id: "music"\n  component: "/art/audio/music_%s.sound"\n}\n' % t
        parts += 'components {\n  id: "ready"\n  component: "/app/track.script"\n}\n'
        save("app/tracks/%s.go" % t, parts)
        save("app/tracks/%s.collection" % t,
             'name: "track_%s"\ninstances {\n  id: "track"\n  prototype: "/app/tracks/%s.go"\n}\nscale_along_z: 0\n' % (t, t))
        go += 'embedded_components {\n  id: "%s"\n  type: "collectionproxy"\n  data: "collection: \\"/app/tracks/%s.collection\\"\\n"\n%s  ""\n}\n' % (
            t, t, "" if t == BASE else '  "exclude: true\\n"\n')
    go += 'embedded_components {\n  id: "dome"\n  type: "factory"\n  data: "prototype: \\"/app/sky.go\\"\\n"\n  "load_dynamically: false\\n"\n  ""\n}\n'
    save("app/tracks.go", go)
    save("src/data/tracks.lua", "-- Geometry of the tracks. Made by tools/kart/tracks.py: Bob packs only modules named in a plain require.\nreturn {\n"
         + "".join('\t%s = require("src.data.gen.track_%s"),\n' % (t, t) for t in ids) + "}\n")
    save("src/data/vis.lua", "-- What can be seen from where, made by tools/kart/cull.js. The names are written out for the builder (tools/kart/tracks.py).\nreturn {\n"
         + "".join('\t%s = require("src.data.gen.vis_%s"),\n' % (t, t) for t in ids if os.path.exists(os.path.join(ROOT, "src", "data", "gen", "vis_%s.lua" % t))) + "}\n")
    print("трассы:", ", ".join(ids))


if __name__ == "__main__":
    main()
