"""The two figures in the retargeting viewer: a person wearing the kit, and a humanoid robot.

Both share one skeleton so the same wrist path can drive either. Every part is modelled
around its own joint. Local frame: facing -Y, X to the figure's left, Z up. Metres.
"""
import sys

from kit import glasses, grip, kit_mats
from lib import *

# Skeleton (kept in step with js/figures.js)
HIP_Z = 0.93
HIP_X = 0.095
THIGH, SHIN = 0.42, 0.41
SHOULDER = (0.185, 0.0, 1.405)
UPPER, FORE = 0.285, 0.255
HAND = 0.085  # wrist to palm centre
NECK_Z = 1.475
HEAD_Z = 1.615


def limb(name, L, secs, mt, seg=28, cap=0.6):
    """Loft hanging down -Z from the joint."""
    o = loft(name, secs, mt, seg=seg, cap=cap)
    o.rotation_euler = (PI, 0, 0)
    return o


def person_parts(m, q=1.0):
    sg = lambda n: max(10, int(n * q))
    b = m["hold"]
    skin_ = b
    P = {}
    # torso: chest over a soft waist
    P["torso"] = [
        loft("chest", [(HIP_Z - 0.02, 0.150, 0.098, 2.3, 0, 0.006), (HIP_Z + 0.10, 0.128, 0.090, 2.3, 0, 0.004), (HIP_Z + 0.24, 0.140, 0.100, 2.4, 0, 0.0),
                       (HIP_Z + 0.36, 0.160, 0.108, 2.5, 0, 0.002), (HIP_Z + 0.45, 0.158, 0.094, 2.5, 0, 0.006), (HIP_Z + 0.500, 0.118, 0.070, 2.3, 0, 0.010)], b, seg=sg(48), cap=0.35),
        capsule("shl", (0.120, 0.006, 1.402), (0.180, 0.004, 1.396), 0.062, 0.060, b, seg=sg(28), n=6),
        capsule("shr", (-0.120, 0.006, 1.402), (-0.180, 0.004, 1.396), 0.062, 0.060, b, seg=sg(28), n=6),
        capsule("neck", (0, 0.012, 1.42), (0, 0.000, 1.54), 0.060, 0.054, b, seg=sg(28), n=4),
    ]
    P["pelvis"] = [loft("pel", [(HIP_Z - 0.10, 0.140, 0.095, 2.4, 0, 0.004), (HIP_Z - 0.02, 0.152, 0.100, 2.4, 0, 0.006), (HIP_Z + 0.03, 0.146, 0.096, 2.4, 0, 0.006)], b, seg=sg(40), cap=0.5)]
    # head, origin at the skull centre
    head = loft("skull", [(-0.094, 0.047, 0.056, 2.3, 0, -0.020), (-0.060, 0.066, 0.080, 2.3, 0, -0.010), (-0.020, 0.079, 0.096, 2.2, 0, -0.001), (0.030, 0.083, 0.102, 2.15, 0, 0.004), (0.072, 0.074, 0.091, 2.1, 0, 0.006)], b, seg=sg(40), cap=0.62)
    nose = capsule("nose", (0, -0.088, -0.014), (0, -0.100, -0.036), 0.009, 0.013, b, seg=sg(16), n=4)
    ears = [loft("ear", [(0, 0.008, 0.019, 2.0), (0.008, 0.006, 0.016, 2.0)], b, seg=sg(18), cap=0.8, a=(s * 0.074, 0.006, -0.014), b=(s * 1.0, 0.1, 0.0)) for s in (-1, 1)]
    g = glasses(m)
    ge = empty("ge")
    for x in g:
        x.parent = ge
    ge.location = (0, -0.054, 0.006)
    ge.scale = (1.12, 1.06, 1.10)
    P["head"] = [head, nose, *ears, *g]
    P["upperL"] = P["upperR"] = [limb("ua", UPPER, [(0.0, 0.052, 0.054, 2.1), (0.10, 0.049, 0.052, 2.2), (0.20, 0.043, 0.045, 2.1), (UPPER, 0.039, 0.040, 2.1)], b, sg(26), 0.9)]
    P["foreL"] = P["foreR"] = [
        limb("fa", FORE, [(0.0, 0.040, 0.041, 2.1), (0.07, 0.042, 0.043, 2.2), (0.17, 0.034, 0.034, 2.1), (FORE - 0.01, 0.027, 0.025, 2.2)], b, sg(26), 0.9),
    ]
    # fist around the grip's handle; the grip points down the tool axis (-Z here)
    gp = grip(m, opening=0.001)
    grp = empty("grp")
    keep, jaws = [], []
    for x in gp:
        x.parent = grp
        (jaws if x.name[:2] in ("f0", "f1", "f2") else keep).append(x)
    fist = [
        box("palm", (0.070, 0.050, 0.082), (0.0, 0.0, 0.0), b, 0.020, 4),
    ]
    for i in range(4):
        z = 0.028 - i * 0.0205
        fist.append(capsule("fi", (0.022, -0.030, z), (-0.022, -0.032, z), 0.0118, 0.0112, b, seg=sg(16), n=4))
        fist.append(capsule("fj", (0.024, -0.030, z), (0.028, 0.004, z), 0.0118, 0.0120, b, seg=sg(16), n=4))
    fist.append(capsule("th", (-0.026, 0.010, 0.036), (-0.020, -0.034, 0.044), 0.0135, 0.0115, b, seg=sg(16), n=4))
    P["_grip"] = keep
    P["_fist"] = fist
    P["thighL"] = P["thighR"] = [limb("th", THIGH, [(0.0, 0.078, 0.082, 2.2), (0.12, 0.076, 0.080, 2.3), (0.30, 0.060, 0.063, 2.2), (THIGH, 0.052, 0.054, 2.1)], b, sg(28), 0.7)]
    P["shinL"] = P["shinR"] = [
        limb("sh", SHIN, [(0.0, 0.052, 0.054, 2.1), (0.10, 0.052, 0.058, 2.2), (0.25, 0.043, 0.046, 2.2), (SHIN - 0.02, 0.036, 0.040, 2.2)], b, sg(28), 0.7),
        loft("shoe", [(0, 0.044, 0.104, 2.6, 0, -0.044), (0.024, 0.044, 0.104, 2.6, 0, -0.044), (0.050, 0.038, 0.078, 2.4, 0, -0.024), (0.074, 0.034, 0.050, 2.2, 0, -0.002)], m["shell"], seg=sg(36), cap=0.18),
        loft("sole", [(0, 0.046, 0.107, 2.6, 0, -0.044), (0.012, 0.046, 0.107, 2.6, 0, -0.044)], m["dark"], seg=sg(36), cap=0.05),
    ]
    P["shinL"][1].location = (0, 0, -SHIN - 0.074)
    P["shinL"][2].location = (0, 0, -SHIN - 0.092)
    return P


def humanoid_parts(m, q=1.0):
    sg = lambda n: max(10, int(n * q))
    w, d, k = m["shell"], m["dark"], m["black"]
    P = {}
    P["torso"] = [
        loft("belly", [(HIP_Z + 0.03, 0.082, 0.070, 2.6), (HIP_Z + 0.20, 0.086, 0.074, 2.6)], d, seg=sg(36), cap=0.2),
        loft("chest", [(HIP_Z + 0.150, 0.120, 0.086, 3.0, 0, 0.0), (HIP_Z + 0.235, 0.148, 0.106, 3.1, 0, 0.0), (HIP_Z + 0.36, 0.164, 0.114, 3.2, 0, 0.002), (HIP_Z + 0.45, 0.150, 0.098, 3.0, 0, 0.006), (HIP_Z + 0.498, 0.104, 0.074, 2.7, 0, 0.008)], w, seg=sg(52), cap=0.30),
        loft("plate", [(0, 0.052, 0.034, 3.4), (0.010, 0.050, 0.032, 3.4)], d, seg=sg(36), cap=0.12, a=(0, -0.106, HIP_Z + 0.345), b=(0, -1.2, HIP_Z + 0.40)),
        cyl("led", 0.0095, (0, -0.119, HIP_Z + 0.345), (0, -0.1215, HIP_Z + 0.345), m["hold"], 0.001, seg=sg(24), n=2),
        cyl("nk", 0.036, (0, 0.004, 1.42), (0, -0.002, 1.53), d, 0.004, seg=sg(28), n=2),
        cyl("sL", 0.052, (0.125, 0.004, 1.405), (0.163, 0.002, 1.405), d, 0.006, seg=sg(32), n=2),
        cyl("sR", 0.052, (-0.125, 0.004, 1.405), (-0.163, 0.002, 1.405), d, 0.006, seg=sg(32), n=2),
    ]
    P["pelvis"] = [
        loft("pel", [(HIP_Z - 0.085, 0.092, 0.070, 3.0), (HIP_Z - 0.02, 0.122, 0.088, 3.2), (HIP_Z + 0.045, 0.108, 0.080, 3.0)], w, seg=sg(44), cap=0.35),
        cyl("hL", 0.050, (0.06, 0, HIP_Z - 0.045), (0.150, 0, HIP_Z - 0.045), d, 0.008, seg=sg(32), n=2),
        cyl("hR", 0.050, (-0.06, 0, HIP_Z - 0.045), (-0.150, 0, HIP_Z - 0.045), d, 0.008, seg=sg(32), n=2),
    ]
    P["head"] = [
        loft("skull", [(-0.098, 0.050, 0.060, 2.8, 0, -0.006), (-0.055, 0.074, 0.088, 2.9, 0, -0.002), (0.010, 0.083, 0.099, 2.8, 0, 0.0), (0.062, 0.076, 0.090, 2.7, 0, 0.004)], w, seg=sg(48), cap=0.55),
        loft("face", [(-0.066, 0.052, 0.052, 3.0, 0, -0.050), (-0.030, 0.066, 0.060, 3.0, 0, -0.0475), (0.020, 0.070, 0.062, 3.0, 0, -0.046), (0.050, 0.058, 0.052, 3.0, 0, -0.044)], k, seg=sg(44), cap=0.30),
    ]
    for s in (-1, 1):
        P["head"] += lens_eye(m, (s * 0.030, -0.1080, 0.004), sg)
        P["head"].append(cyl("ear", 0.030, (s * 0.074, 0.004, -0.004), (s * 0.090, 0.004, -0.004), d, 0.005, seg=sg(28), n=2))
    # shoulder cap + upper arm
    P["upperL"] = [
        capsule("cap", (0.0, 0, 0.004), (0.0, 0, -0.020), 0.058, 0.055, w, seg=sg(34), n=7),
        limb("ua", UPPER, [(0.075, 0.040, 0.042, 2.6), (0.12, 0.044, 0.046, 2.8), (0.20, 0.041, 0.043, 2.8), (UPPER - 0.045, 0.036, 0.038, 2.6)], w, sg(30), 0.35),
        cyl("ur", 0.036, (0, 0, -0.055), (0, 0, -0.080), d, 0.003, seg=sg(28), n=2),
        cyl("el", 0.040, (-0.040, 0, -UPPER), (0.040, 0, -UPPER), d, 0.007, seg=sg(32), n=2),
    ]
    P["upperR"] = P["upperL"]
    P["foreL"] = [
        limb("fa", FORE, [(0.030, 0.036, 0.040, 2.7), (0.08, 0.041, 0.043, 2.8), (0.16, 0.036, 0.037, 2.7), (FORE - 0.040, 0.029, 0.030, 2.6)], w, sg(30), 0.35),
        cyl("wr", 0.025, (0, 0, -FORE + 0.036), (0, 0, -FORE + 0.004), d, 0.004, seg=sg(26), n=2),
    ]
    P["foreR"] = P["foreL"]
    # hand: palm, three hinged finger rows, thumb. js/figures.js curls the rows.
    for tag, objs in robot_hand(m, sg).items():
        P[tag] = objs
    P["thighL"] = [
        limb("th", THIGH, [(0.040, 0.062, 0.068, 2.8), (0.12, 0.068, 0.074, 2.9), (0.28, 0.056, 0.062, 2.8), (THIGH - 0.055, 0.046, 0.050, 2.7)], w, sg(34), 0.35),
        cyl("kn", 0.046, (-0.048, 0, -THIGH), (0.048, 0, -THIGH), d, 0.008, seg=sg(34), n=2),
    ]
    P["thighR"] = P["thighL"]
    P["shinL"] = [
        limb("sh", SHIN, [(0.036, 0.042, 0.048, 2.8), (0.10, 0.047, 0.054, 2.9), (0.24, 0.040, 0.044, 2.8), (SHIN - 0.055, 0.032, 0.034, 2.6)], w, sg(34), 0.35),
        cyl("an", 0.029, (-0.030, 0, -SHIN + 0.004), (0.030, 0, -SHIN + 0.004), d, 0.005, seg=sg(28), n=2),
        loft("foot", [(0, 0.046, 0.108, 3.0, 0, -0.040), (0.026, 0.046, 0.106, 3.0, 0, -0.040), (0.052, 0.038, 0.066, 2.7, 0, -0.012)], w, seg=sg(40), cap=0.22),
        loft("sole", [(0, 0.047, 0.110, 3.0, 0, -0.040), (0.012, 0.047, 0.110, 3.0, 0, -0.040)], d, seg=sg(40), cap=0.05),
    ]
    P["shinL"][2].location = (0, 0, -SHIN - 0.070)
    P["shinL"][3].location = (0, 0, -SHIN - 0.092)
    P["shinR"] = P["shinL"]
    return P


def lens_eye(m, loc, sg):
    a = V(loc)
    return [cyl("eye", 0.0095, a, a + V((0, -0.0035, 0)), m["dark"], 0.001, seg=sg(24), n=2), cyl("eye2", 0.0060, a + V((0, -0.003, 0)), a + V((0, -0.0046, 0)), m["hold"], 0.0008, seg=sg(20), n=2)]


ROWS = ((0.036, 0.0092), (0.028, 0.0086), (0.022, 0.0080))


def robot_hand(m, sg):
    """Right hand, palm facing -X, fingers along -Z when open. Palm origin at the wrist, rows at their knuckles."""
    w, d = m["shell"], m["dark"]
    out = {"palm": [box("palm", (0.030, 0.080, 0.080), (0, 0, -0.048), w, 0.011, 3), box("pad", (0.006, 0.062, 0.058), (-0.0145, 0, -0.050), d, 0.0028, 2)]}
    for j, (ln, r) in enumerate(ROWS):
        out["row%d" % j] = [capsule("fg", (0, -0.030 + i * 0.0200, 0), (0, -0.030 + i * 0.0200, -ln), r, r * 0.95, w if j == 1 else d, seg=sg(18), n=4) for i in range(4)]
    out["thumb"] = [capsule("t0", (-0.004, -0.036, -0.018), (-0.038, -0.034, -0.006), 0.0115, 0.0100, d, seg=sg(18), n=4), capsule("t1", (-0.038, -0.034, -0.006), (-0.074, -0.026, -0.009), 0.0098, 0.0086, w, seg=sg(18), n=4)]
    return out


def compile_parts(P, prefix, q):
    """Join each part list; parts shared between sides are only built once."""
    done, out = {}, {}
    for name, objs in P.items():
        key = id(objs)
        if key in done:
            continue
        done[key] = name
        o = join(objs, prefix + name)
        o.location = (0, 0, 0)
        out[name] = o
    return out


def tidy():
    for o in list(bpy.context.scene.objects):
        if o.type == "EMPTY" and not o.children:
            bpy.data.objects.remove(o)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "sheet":
        # turnaround for checking proportions
        reset()
        m = kit_mats()
        floor(20, m["ground"])
        for fig, x in (("person", -0.55), ("humanoid", 0.55)):
            P = person_parts(m) if fig == "person" else humanoid_parts(m)
            parts = compile_parts(P, fig + "_", 1)
            place = {"torso": (0, 0, 0), "pelvis": (0, 0, 0), "head": (0, 0, HEAD_Z), "upperL": None, "foreL": None, "thighL": None, "shinL": None}
            for n, o in parts.items():
                if n in ("torso", "pelvis"):
                    o.location = (x, 0, 0)
                elif n == "head":
                    o.location = (x, -0.012, HEAD_Z)
                elif n.startswith("upper"):
                    for s in (-1, 1):
                        c = o if s > 0 else link(o.copy())
                        c.location = (x + s * SHOULDER[0], 0, SHOULDER[2])
                        c.rotation_euler = (0, rad(-8 * s), 0)
                elif n.startswith("fore"):
                    for s in (-1, 1):
                        c = o if s > 0 else link(o.copy())
                        c.location = (x + s * (SHOULDER[0] + UPPER * math.sin(rad(8))), 0, SHOULDER[2] - UPPER * math.cos(rad(8)))
                        c.rotation_euler = (rad(-28), rad(-4 * s), 0)
                elif n.startswith("thigh"):
                    for s in (-1, 1):
                        c = o if s > 0 else link(o.copy())
                        c.location = (x + s * HIP_X, 0, HIP_Z - 0.03)
                elif n.startswith("shin"):
                    for s in (-1, 1):
                        c = o if s > 0 else link(o.copy())
                        c.location = (x + s * HIP_X, 0, HIP_Z - 0.03 - THIGH)
                elif n == "handO":
                    o.location = (x + 0.95, -0.2, 1.2)
                elif n == "handC":
                    o.location = (x + 0.75, -0.2, 1.2)
                elif n == "_grip":
                    o.location = (x - 0.6, -0.2, 1.2)
                elif n == "_fist":
                    o.location = (x - 0.6, -0.2, 0.9)
        world("#DDE1E6", 0.6, top="#FFFFFF")
        area((-2.2, -3.0, 3.6), (0, 0, 1), 170, 1.6)
        area((2.6, -0.6, 2.0), (0, 0, 1), 50, 1.8, "#DDE6FF")
        camera((1.2, -5.2, 1.75), (0.05, 0, 0.90), lens=70)
        render(sys.argv[2], 1100, 900, samples=20, pct=80)
