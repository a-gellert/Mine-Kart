"""Instanced materials of everything that moves: python -B tools/kart/materials.py -> art/materials/{kart,shadow,glass,flame}.material"""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "art", "materials"))
VEC = {
    "time": (0, 1, 0, 0), "sun_dir": (-0.55, 0.62, 0.46, 0), "sun_color": (1, 0.92, 0.74, 1), "fog_color": (0.66, 0.89, 1, 1), "fog_sun": (1, 0.95, 0.82, 1),
    "fog_params": (70, 760, 0.86, 0.9), "sky_top": (0.05, 0.38, 0.93, 1), "sky_mid": (0.33, 0.72, 1, 1), "amb_sky": (0.62, 0.78, 1, 1), "amb_ground": (0.66, 0.56, 0.42, 1),
}


def const(kind, name):
    if name in ("mtx_view", "mtx_proj"):
        return '%s_constants {\n  name: "%s"\n  type: CONSTANT_TYPE_%s\n}\n' % (kind, name, name[4:].upper().replace("PROJ", "PROJECTION"))
    v = VEC[name]
    return '%s_constants {\n  name: "%s"\n  type: CONSTANT_TYPE_USER\n  value {\n    x: %g\n    y: %g\n    z: %g\n    w: %g\n  }\n}\n' % ((kind, name) + tuple(v))


def attr(name, v):
    return ('attributes {\n  name: "%s"\n  semantic_type: SEMANTIC_TYPE_NONE\n  double_values {\n%s  }\n  data_type: TYPE_FLOAT\n  vector_type: VECTOR_TYPE_VEC4\n'
            '  step_function: VERTEX_STEP_FUNCTION_INSTANCE\n}\n') % (name, "".join("    v: %g\n" % q for q in v))


def material(name, tag, vs, fs, attrs, vp=None):
    s = 'name: "%s"\ntags: "%s"\nvertex_program: "/art/materials/%s.vp"\nfragment_program: "/art/materials/%s.fp"\nvertex_space: VERTEX_SPACE_LOCAL\n' % (name, tag, vp or name, name)
    s += "".join(const("vertex", n) for n in vs) + "".join(const("fragment", n) for n in fs) + "".join(attr(n, v) for n, v in attrs)
    open(os.path.join(ROOT, name + ".material"), "w", newline="\n").write(s)


HAZE = ["sun_dir", "fog_color", "fog_sun", "fog_params"]
material("kart", "model", ["mtx_view", "mtx_proj", "time"] + HAZE, ["sun_dir", "sun_color", "sky_top", "sky_mid", "fog_color", "amb_sky", "amb_ground"],
         [("paint1", (1, 1, 1, 1)), ("paint2", (1, 1, 1, 1)), ("tint", (1, 1, 1, 0)), ("anim", (0, 0, 0, 0))])
material("shadow", "shadow", ["mtx_view", "mtx_proj"], [], [("tint", (0.05, 0.08, 0.2, 0.6))])
material("glass", "glow", ["mtx_view", "mtx_proj", "time"], ["sun_dir", "sun_color", "sky_mid", "time"], [("tint", (1, 1, 1, 1)), ("anim", (0, 0, 0, 0))])
material("flame", "glow", ["mtx_view", "mtx_proj", "time"], ["time"], [("tint", (1, 1, 1, 1)), ("anim", (0, 0, 0, 0))])
