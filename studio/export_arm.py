"""Packs the arm and mug for the browser."""
import sys
from lib import *
from arm import arm_parts, mug

reset()
parts = arm_parts(q=0.5)
objs = [parts[k] for k in ("base", "turret", "upper", "forearm", "wrist", "palm", "fingerL", "fingerR")]
g = mug(q=0.5, material=mat("white", "#FFFFFF"))  # tinted per instance in the browser
objs.append(g)
for i, o in enumerate(objs):
    apply_all(o)
    o.location.x = i * 3  # bake each part on its own
bpy.context.view_layer.update()
bake_ao(objs, 64, 0.08)
for o in objs:
    o.location.x = 0
bpy.context.view_layer.update()
pack(sys.argv[1], objs, 0.9)
