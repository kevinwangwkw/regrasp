"""The variation sheet: one recovery, re-rendered with one thing changed at a time.

    python variants.py out_dir [percent] [samples] [first] [last]

Writes one PNG per frame plus variants.json, which holds the exact change made to each
frame. The site's captions come from that file.
"""
import json
import random
import sys

from arm import arm_parts, build_arm, mug
from lib import *

YELLOW = "#FFC21A"


# ---------------------------------------------------------------- surfaces


def surface(kind):
    n = "surf_" + kind
    if n in _S:
        return _S[n]
    base = dict(laminate="#EEEFEB", oak="#D9B27C", stone="#24272D", tile="#2B4BFF", terrazzo="#ECEBE6", steel="#AEB3B9", gingham="#F4F4F0", walnut="#7A4B2C")[kind]
    m = mat(n, base, dict(steel=0.32, stone=0.35, tile=0.22, oak=0.5, walnut=0.45).get(kind, 0.6), metal=1.0 if kind == "steel" else 0.0)
    nt, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    N = lambda t: nt.nodes.new("ShaderNode" + t)
    tc, mp = N("TexCoord"), N("Mapping")
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    def ramp(src, stops):
        r = N("ValToRGB")
        cr = r.color_ramp
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p
            e.color = lin(c)
        nt.links.new(src, r.inputs[0])
        return r.outputs[0]

    if kind in ("oak", "walnut"):
        mp.inputs["Scale"].default_value = (1.3, 13, 13)
        t = N("TexNoise")
        t.inputs["Scale"].default_value = 3.2
        t.inputs["Detail"].default_value = 7
        t.inputs["Distortion"].default_value = 0.9
        nt.links.new(mp.outputs[0], t.inputs["Vector"])
        c = [(0.30, "#B98B52"), (0.50, "#DDB680"), (0.72, "#EACB9C")] if kind == "oak" else [(0.30, "#4A2A18"), (0.50, "#7A4B2C"), (0.72, "#93623E")]
        nt.links.new(ramp(t.outputs[0], c), b.inputs["Base Color"])
    elif kind == "stone":
        t = N("TexNoise")
        t.inputs["Scale"].default_value = 85
        t.inputs["Detail"].default_value = 4
        nt.links.new(tc.outputs["Object"], t.inputs["Vector"])
        nt.links.new(ramp(t.outputs[0], [(0.42, "#1B1D22"), (0.60, "#30343B"), (0.72, "#8C9199")]), b.inputs["Base Color"])
    elif kind == "tile":
        t = N("TexBrick")
        t.offset = 0.0
        t.inputs["Scale"].default_value = 1.0
        t.inputs["Brick Width"].default_value = 0.135
        t.inputs["Row Height"].default_value = 0.135
        t.inputs["Mortar Size"].default_value = 0.0028
        t.inputs["Color1"].default_value = lin("#1F3DFF")
        t.inputs["Color2"].default_value = lin("#3553FF")
        t.inputs["Mortar"].default_value = lin("#E8EAF2")
        nt.links.new(tc.outputs["Object"], t.inputs["Vector"])
        nt.links.new(t.outputs[0], b.inputs["Base Color"])
    elif kind == "terrazzo":
        t = N("TexVoronoi")
        t.inputs["Scale"].default_value = 26
        nt.links.new(tc.outputs["Object"], t.inputs["Vector"])
        chip = ramp(t.outputs["Distance"], [(0.30, "#FFFFFF"), (0.34, "#000000")])
        sep = N("SeparateColor")
        nt.links.new(t.outputs["Color"], sep.inputs[0])
        r = N("ValToRGB")
        r.color_ramp.interpolation = "CONSTANT"
        stops = [(0.0, "#ECEBE6"), (0.34, "#FF4A1C"), (0.50, "#1F3DFF"), (0.62, "#FFC21A"), (0.74, "#14161B"), (0.86, "#B9BDC2")]
        while len(r.color_ramp.elements) < len(stops):
            r.color_ramp.elements.new(0.5)
        for e, (p, c) in zip(r.color_ramp.elements, stops):
            e.position, e.color = p, lin(c)
        nt.links.new(sep.outputs[0], r.inputs[0])
        mx = N("Mix")
        mx.data_type = "RGBA"
        ci = [i for i in mx.inputs if i.type == "RGBA"]
        ci[0].default_value = lin("#ECEBE6")
        nt.links.new(r.outputs[0], ci[1])
        nt.links.new(chip, mx.inputs["Factor"])
        nt.links.new([o for o in mx.outputs if o.type == "RGBA"][0], b.inputs["Base Color"])
    elif kind == "steel":
        mp.inputs["Scale"].default_value = (2, 160, 160)
        t = N("TexNoise")
        t.inputs["Scale"].default_value = 5
        nt.links.new(mp.outputs[0], t.inputs["Vector"])
        nt.links.new(ramp(t.outputs[0], [(0.3, "#4A4A4A"), (0.7, "#8A8A8A")]), b.inputs["Roughness"])
    elif kind == "gingham":
        outs = []
        for ax in ("X", "Y"):
            t = N("TexWave")
            t.bands_direction = ax
            t.wave_profile = "SIN"
            t.inputs["Scale"].default_value = 3.1
            nt.links.new(tc.outputs["Object"], t.inputs["Vector"])
            outs.append(ramp(t.outputs[0], [(0.49, "#F6F6F2"), (0.51, "#FF7A57")]))
        mx = N("Mix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1
        ci = [i for i in mx.inputs if i.type == "RGBA"]
        nt.links.new(outs[0], ci[0])
        nt.links.new(outs[1], ci[1])
        nt.links.new([o for o in mx.outputs if o.type == "RGBA"][0], b.inputs["Base Color"])
    _S[n] = m
    return m


_S = {}

# ---------------------------------------------------------------- what changes

LIGHTS = {
    # name: (sun elevation from vertical, azimuth, energy, softness, colour, world colour, world strength)
    "studio": (36, -30, 3.0, 9, "#FFFFFF", "#EDEFF3", 0.75),
    "low sun from the left": (74, -82, 4.6, 1.2, "#FFC98A", "#A9BEE8", 0.34),
    "low sun from behind": (70, 165, 5.2, 1.5, "#FFE0B8", "#C4D0E8", 0.42),
    "overcast": (10, 0, 0.5, 60, "#EAF1FF", "#D8E2F2", 1.05),
    "one warm lamp": (34, 62, 3.0, 12, "#FFC08A", "#4A4238", 0.34),
    "lights nearly off": (40, -50, 0.42, 30, "#9FB6FF", "#5B6FB8", 0.16),
}

BASE = dict(light="studio", surface="laminate", mug=dict(color=YELLOW, h=0.128, r=0.054), at=(0.0, 0.0), turn=4.0, clutter=0, cam=(0.0, 0.0, 1.0), seed=1)


def V_(**k):
    d = dict(BASE)
    d.update(k)
    return d


MUG = lambda c, h=0.128, r=0.054: dict(color=c, h=h, r=r)

ROWS = [
    ("light", [("Low sun from the left", V_(light="low sun from the left")), ("Low sun from behind", V_(light="low sun from behind")), ("Overcast", V_(light="overcast")), ("One warm lamp", V_(light="one warm lamp")), ("Lights nearly off", V_(light="lights nearly off"))]),
    ("surface", [("Oak", V_(surface="oak")), ("Dark stone", V_(surface="stone")), ("Blue tile", V_(surface="tile")), ("Brushed steel", V_(surface="steel")), ("Gingham cloth", V_(surface="gingham"))]),
    ("object", [("White, same size", V_(mug=MUG("#F2F3EF"))), ("28% taller", V_(mug=MUG("#1F3DFF", 0.164))), ("30% shorter", V_(mug=MUG("#FF4A1C", 0.090))), ("Dark, 17% wider", V_(mug=MUG("#23262C", 0.120, 0.063))), ("22% narrower", V_(mug=MUG(YELLOW, 0.140, 0.042)))]),
    ("position", [("4 cm nearer the arm", V_(at=(-0.040, 0.0))), ("5 cm to the left", V_(at=(0.0, 0.050))), ("6 cm to the right", V_(at=(0.0, -0.060))), ("5 cm further away", V_(at=(0.050, 0.010))), ("Handle turned 80°", V_(turn=-76.0))]),
    ("clutter", [("2 extra objects", V_(clutter=2, seed=4)), ("4 extra objects", V_(clutter=4, seed=8)), ("6 extra objects", V_(clutter=6, seed=3)), ("8 extra objects", V_(clutter=8, seed=12)), ("10 extra objects", V_(clutter=10, seed=5))]),
    ("camera", [("Turned 22° left", V_(cam=(-22, 0, 1.0))), ("Turned 24° right", V_(cam=(24, 0, 1.0))), ("Raised 24°", V_(cam=(0, 24, 1.05))), ("Lowered 15°", V_(cam=(0, -15, 1.0))), ("Closer by a quarter", V_(cam=(4, 3, 0.75)))]),
    ("everything", [
        ("Low sun, walnut, blue mug, 4 objects", V_(light="low sun from the left", surface="walnut", mug=MUG("#1F3DFF", 0.150), clutter=4, seed=21, cam=(-16, 5, 0.95), at=(0.02, 0.03))),
        ("Warm lamp, dark stone, 3 cm nearer", V_(light="one warm lamp", surface="stone", mug=MUG(YELLOW, 0.110, 0.060), clutter=3, seed=22, cam=(18, 8, 1.0), at=(-0.03, 0.0))),
        ("Overcast, terrazzo, red mug, 6 objects", V_(light="overcast", surface="terrazzo", mug=MUG("#FF4A1C", 0.128), clutter=6, seed=23, cam=(10, 14, 1.0), turn=40)),
        ("Backlit, oak, narrow mug, 5 objects", V_(light="low sun from behind", surface="oak", mug=MUG("#F2F3EF", 0.150, 0.044), clutter=5, seed=24, cam=(-20, -8, 0.92), at=(0.0, -0.04))),
        ("Nearly dark, blue tile, 6 cm right", V_(light="lights nearly off", surface="tile", mug=MUG(YELLOW, 0.128), clutter=2, seed=25, cam=(20, 2, 0.9), at=(0.01, -0.06))),
    ]),
]


def frames():
    yield dict(row="recorded", label="As recorded", v=BASE)
    for row, items in ROWS:
        for label, v in items:
            yield dict(row=row, label=label, v=v)


# ---------------------------------------------------------------- scene


def clutter(n, seed, keep, m):
    r = random.Random(seed)
    made, spots = [], [(keep[0], keep[1], 0.125)]
    cols = ["#F2F3EF", "#1F3DFF", "#FF4A1C", YELLOW, "#23262C", "#C9D0FF"]
    tries = 0
    while len(made) < n and tries < 900:
        tries += 1
        x, y = r.uniform(-0.18, 0.36), r.uniform(-0.17, 0.42)
        kind = r.choice(["bowl", "plates", "bottle", "block", "tin", "mug", "block", "glass"])
        rad_ = dict(bowl=0.075, plates=0.095, bottle=0.036, block=0.042, tin=0.044, mug=0.075, glass=0.036)[kind]
        if any(math.hypot(x - a, y - b) < rad_ + c for a, b, c in spots):
            continue
        # leave the arm's corridor clear
        if x < 0.06 and abs(y - keep[1]) < rad_ + 0.105:
            continue
        # nothing tall between the camera and the mug
        if y < -0.03 and kind in ("bottle", "mug", "glass"):
            continue
        spots.append((x, y, rad_ + 0.006))
        mt = lambda: mat("cl" + (c := r.choice(cols)), c, 0.42, coat=0.15)
        q = mt()
        if kind == "bowl":
            o = lathe("bowl", [(0, 0), (0.030, 0), (0.034, 0.006), (0.058, 0.026), (0.073, 0.058), (0.071, 0.059), (0.055, 0.030), (0.030, 0.012), (0, 0.010)], 48, q, sharp=60)
        elif kind == "plates":
            o = join([lathe("pl", [(0, z), (0.055, z), (0.092, z + 0.013), (0.091, z + 0.016), (0.054, z + 0.005), (0, z + 0.005)], 56, q, sharp=60) for z in (0.0, 0.008, 0.016, 0.024)], "plates")
        elif kind == "bottle":
            o = join([lathe("bt", [(0, 0), (0.030, 0), (0.034, 0.005), (0.034, 0.125), (0.030, 0.142), (0.013, 0.160), (0.012, 0.185), (0, 0.186)], 40, q, sharp=50), cyl("cap", 0.0145, (0, 0, 0.180), (0, 0, 0.204), m["dark"], 0.003)], "bottle")
        elif kind == "block":
            o = box("block", (0.056, 0.056, 0.056), (0, 0, 0.028), q, 0.006, 3)
            o = join([o], "block")
        elif kind == "tin":
            o = join([cyl("tin", 0.040, (0, 0, 0), (0, 0, 0.104), m["steel"], 0.003), cyl("lab", 0.0406, (0, 0, 0.014), (0, 0, 0.090), q, 0.0005)], "tin")
        elif kind == "glass":
            o = lathe("glass", [(0, 0), (0.030, 0), (0.034, 0.105), (0.0325, 0.105), (0.0285, 0.007), (0, 0.007)], 40, mat("gl", "#F4F8FA", 0.02, trans=1.0, ior=1.45), sharp=50)
        else:
            o = mug((0, 0, 0), 0, material=q, h=r.uniform(0.09, 0.12), r=r.uniform(0.044, 0.054))
        o.location = (x, y, 0)
        o.rotation_euler = (0, 0, r.uniform(0, 6.28))
        made.append(o)
    assert len(made) == n, (seed, len(made), n)  # captions quote this number
    return made


def build(v, m, protos, keep):
    for o in list(bpy.context.scene.objects):
        if o.name not in keep:
            bpy.data.objects.remove(o)
    el, az, en, soft, col, wc, ws = LIGHTS[v["light"]]
    s = sun((0, 0, 0), en, soft, col)
    s.rotation_mode = "XYZ"
    s.rotation_euler = (rad(el), 0, rad(az))
    world(wc, ws)
    t = box("table", (3.2, 2.2, 0.05), (0.2, 0.15, -0.025), surface(v["surface"]), 0.0)
    ax, ay = v["at"]
    mg = v["mug"]
    mug((ax, ay, 0), yaw=v["turn"], material=mat("mug" + mg["color"], mg["color"], 0.38, coat=0.25), h=mg["h"], r=mg["r"])
    # tape cross where the mug stood when it was recorded
    for a in (45, 135):
        box("x", (0.15, 0.015, 0.0012), (0, 0, 0.0006), mat("tape", MISS, 0.7), 0.0, rot=(0, 0, a))
    # the arm re-solves for wherever the mug is now
    bx, by = -0.60, 0.10
    dx, dy = ax - bx, ay - by
    build_arm((bx, by, 0), 0, (dx, dy, max(0.045, mg["h"] * 0.54)), pitch=-6, grip=mg["r"] * 2 + 0.030, protos=protos)
    clutter(v["clutter"], v["seed"], (ax, ay), m)
    yaw, pitch, dist = v["cam"]
    c0 = V((-0.045, 0.02, 0.105))
    d, a, e = 1.02 * dist, rad(-58 + yaw), rad(24 + pitch)
    camera(c0 + V((d * math.cos(a) * math.cos(e), d * math.sin(a) * math.cos(e), d * math.sin(e))), c0, lens=46, dof=(ax, ay, 0.07), fstop=7)


if __name__ == "__main__":
    out = sys.argv[1]
    pct = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    sm = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    lo = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    hi = int(sys.argv[5]) if len(sys.argv) > 5 else 999
    reset()
    m = std()
    protos = arm_parts(0.8)
    for o in protos.values():
        o.hide_render = True
    keep = {o.name for o in bpy.context.scene.objects}
    meta = []
    for i, f in enumerate(frames()):
        meta.append(dict(n=i, row=f["row"], label=f["label"]))
        if not lo <= i <= hi:
            continue
        build(f["v"], m, protos, keep)
        render(os.path.join(out, "v%02d.png" % i), 640, 480, samples=sm, pct=pct, bounces=5)
    with open(os.path.join(out, "variants.json"), "w") as fh:
        json.dump(meta, fh, indent=1)
