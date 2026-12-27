"""Packs the person, the humanoid and the worktop for the retargeting viewer."""
import sys

from figures import *

DECIMATE = {"head": 0.14, "_grip": 0.16, "torso": 0.7, "_fist": 0.45}


def export(fig, path):
    reset()
    m = kit_mats()
    P = person_parts(m, 0.62) if fig == "person" else humanoid_parts(m, 0.62)
    parts = compile_parts(P, "", 1)
    objs = []
    for n, o in parts.items():
        o.name = o.data.name = n.lstrip("_")
        r = DECIMATE.get(n, 1) if fig == "person" else 1
        if r < 1:
            d = o.modifiers.new("d", "DECIMATE")
            d.ratio = r
            apply_all(o)
        objs.append(o)
    for i, o in enumerate(objs):
        o.location = (i * 4, 0, 0)
    bpy.context.view_layer.update()
    bake_ao(objs, 48, 0.12)
    for o in objs:
        o.location = (0, 0, 0)
    bpy.context.view_layer.update()
    pack(path, objs, 0.9)


if __name__ == "__main__":
    export(sys.argv[1], sys.argv[2])
