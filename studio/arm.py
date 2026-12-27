"""The six-axis arm. Used on its own (hero), in pairs, and in every room scene.

Local frame: base at the origin, reaching along +X. Each link is modelled at the
zero pose with its joint at the object's origin, so the same parts can be posed
here and in the browser.
"""
import math

import bpy
from lib import *

# Link lengths shared with js/arm.js. Keep the two in step.
SHOULDER_Z = 0.27
L1 = 0.40
L2 = 0.36
WRIST = 0.236  # wrist axis to fingertip
OFF = 0.095  # upper arm sits beside the forearm
GS = 1.28  # the gripper is drawn a little oversize so it reads at small sizes
GRIP_SCALE = Matrix.Translation((0.074, 0, 0)) @ Matrix.Diagonal((GS, GS, GS, 1)) @ Matrix.Translation((-0.074, 0, 0))


def arm_parts(q=1.0):
    """Returns {name: object}. q scales tessellation (1 = render, 0.5 = web)."""
    m = std()
    sg = lambda n: max(12, int(n * q))
    parts = {}

    # base: bolted foot, column
    p = [
        cyl("b0", 0.125, (0, 0, 0), (0, 0, 0.022), m["dark"], 0.006, seg=sg(48), n=2),
        cyl("b1", 0.096, (0, 0, 0.020), (0, 0, 0.115), m["shell"], 0.016, r1=0.088, seg=sg(48), n=sg(4) // 4 or 2),
        cyl("b2", 0.080, (0, 0, 0.108), (0, 0, 0.128), m["dark"], 0.002, seg=sg(48), n=1),
    ]
    parts["base"] = join(p, "base")

    # turret: turns about Z, carries the shoulder axis (Y)
    p = [
        cyl("t0", 0.088, (0, 0, 0.124), (0, 0, SHOULDER_Z + 0.055), m["shell"], 0.034, r1=0.080, seg=sg(48), n=5),
        cyl("t1", 0.077, (0, -0.078, SHOULDER_Z), (0, 0.044, SHOULDER_Z), m["shell"], 0.018, seg=sg(48), n=4),
        cyl("t2", 0.056, (0, -0.084, SHOULDER_Z), (0, -0.070, SHOULDER_Z), m["dark"], 0.004, seg=sg(40), n=2),
        cyl("t3", 0.066, (0, 0.040, SHOULDER_Z), (0, 0.052, SHOULDER_Z), m["dark"], 0.001, seg=sg(40), n=1),
    ]
    parts["turret"] = join(p, "turret")

    # upper arm: origin at the shoulder axis, runs along +X to the elbow
    y = OFF
    p = [
        cyl("u0", 0.078, (0, 0.050, 0), (0, y + 0.050, 0), m["shell"], 0.018, seg=sg(48), n=4),
        cyl("u1", 0.055, (0, y + 0.046, 0), (0, y + 0.057, 0), m["dark"], 0.004, seg=sg(40), n=2),
        loft("u2", [(0.03, 0.050, 0.044, 2.7), (0.12, 0.053, 0.045, 2.8), (0.26, 0.047, 0.041, 2.7), (L1 - 0.03, 0.044, 0.040, 2.6)],
             m["shell"], seg=sg(32), a=(0, y, 0), b=(1, y, 0)),
        cyl("u3", 0.066, (L1, 0.048, 0), (L1, y + 0.046, 0), m["shell"], 0.016, seg=sg(44), n=4),
        cyl("u4", 0.046, (L1, y + 0.042, 0), (L1, y + 0.052, 0), m["dark"], 0.004, seg=sg(36), n=2),
    ]
    parts["upper"] = join(p, "upper")

    # forearm: origin at the elbow axis
    p = [
        cyl("f0", 0.064, (0, -0.046, 0), (0, 0.040, 0), m["shell"], 0.018, seg=sg(44), n=4),
        cyl("f1", 0.056, (0, 0.036, 0), (0, 0.050, 0), m["dark"], 0.001, seg=sg(36), n=1),
        cyl("f2", 0.044, (0, -0.052, 0), (0, -0.040, 0), m["dark"], 0.004, seg=sg(36), n=2),
        loft("f3", [(0.02, 0.045, 0.040, 2.6), (0.10, 0.046, 0.040, 2.8), (0.24, 0.036, 0.034, 2.6), (L2 - 0.045, 0.032, 0.031, 2.4)],
             m["shell"], seg=sg(32), a=(0, 0, 0), b=(1, 0, 0)),
        cyl("f4", 0.035, (L2 - 0.066, 0, 0), (L2 - 0.052, 0, 0), m["dark"], 0.001, seg=sg(32), n=1),
        cyl("f5", 0.043, (L2, -0.042, 0), (L2, 0.042, 0), m["shell"], 0.012, seg=sg(40), n=3),
        cyl("f6", 0.030, (L2, -0.047, 0), (L2, 0.047, 0), m["dark"], 0.003, seg=sg(32), n=2),
    ]
    parts["forearm"] = join(p, "forearm")

    # wrist: origin at the wrist axis, tool runs along +X
    p = [
        cyl("w0", 0.037, (0.018, 0, 0), (0.066, 0, 0), m["shell"], 0.010, seg=sg(36), n=3),
        cyl("w1", 0.040, (0.064, 0, 0), (0.074, 0, 0), m["dark"], 0.002, seg=sg(36), n=1),
    ]
    parts["wrist"] = join(p, "wrist")

    # palm: rolls about the tool axis; jaws open along Y
    p = [
        box("p0", (0.050, 0.150, 0.056), (0.099, 0, 0), m["shell"], 0.014, seg=3),
        box("p1", (0.012, 0.132, 0.040), (0.128, 0, 0), m["dark"], 0.003, seg=1),
        cyl("p2", 0.011, (0.100, 0, 0.026), (0.100, 0, 0.040), m["dark"], 0.003, seg=sg(20), n=2),
        cyl("p3", 0.0065, (0.100, 0, 0.040), (0.100, 0, 0.0415), m["black"], 0.0005, seg=sg(16), n=1),
    ]
    parts["palm"] = join(p, "palm")
    parts["palm"].data.transform(GRIP_SCALE)

    # one finger, origin on the jaw rail; mirrored for the other side
    for side, sgn in (("fingerL", 1), ("fingerR", -1)):
        p = [
            box("k0", (0.022, 0.020, 0.040), (0.140, sgn * 0.010, 0), m["dark"], 0.004, seg=2),
            box("k1", (0.060, 0.013, 0.032), (0.172, sgn * 0.0065, 0), m["dark"], 0.004, seg=2),
            box("k2", (0.040, 0.006, 0.030), (0.184, sgn * -0.0015, 0), m["hold"], 0.002, seg=1),
        ]
        parts[side] = join(p, side)
        parts[side].data.transform(GRIP_SCALE)
    return parts


def ik(x, y, z, pitch=-90.0):
    """Joint angles (radians) that put the fingertip at x, y, z with the tool at `pitch` degrees."""
    yaw = math.atan2(y, x)
    r = math.hypot(x, y)
    p = rad(pitch)
    wr = r - WRIST * math.cos(p)
    wz = z - SHOULDER_Z - WRIST * math.sin(p)
    d = min(math.hypot(wr, wz), L1 + L2 - 1e-4)
    base = math.atan2(wz, wr)
    a = math.acos(max(-1, min(1, (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d))))
    b = math.acos(max(-1, min(1, (L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2))))
    sh = base + a
    el = b - PI
    wrst = p - sh - el
    return yaw, sh, el, wrst


def build_arm(loc=(0, 0, 0), heading=0.0, target=(0.45, 0, 0.12), pitch=-90.0, roll=0.0, grip=0.075, q=1.0, protos=None, base_z=0.0):
    """Pose an arm so the fingertip centre reaches `target` (arm-local)."""
    parts = protos or arm_parts(q)
    copies = {}
    for k, o in parts.items():
        c = o.copy() if protos else o
        if protos:
            link(c)
            c.hide_render = False
        c.rotation_mode = "XYZ"
        copies[k] = c
    yaw, sh, el, wr = ik(*target, pitch)
    root = empty("arm", (loc[0], loc[1], loc[2] + base_z))
    root.rotation_euler = (0, 0, rad(heading))
    j_yaw = empty("jy", (0, 0, 0), root)
    j_yaw.rotation_euler = (0, 0, yaw)
    j_sh = empty("js", (0, 0, SHOULDER_Z), j_yaw)
    j_sh.rotation_euler = (0, -sh, 0)
    j_el = empty("je", (L1, 0, 0), j_sh)
    j_el.rotation_euler = (0, -el, 0)
    j_wr = empty("jw", (L2, 0, 0), j_el)
    j_wr.rotation_euler = (0, -wr, 0)
    j_ro = empty("jr", (0, 0, 0), j_wr)
    j_ro.rotation_euler = (rad(roll), 0, 0)
    for k, par in (("base", root), ("turret", j_yaw), ("upper", j_sh), ("forearm", j_el), ("wrist", j_wr), ("palm", j_ro), ("fingerL", j_ro), ("fingerR", j_ro)):
        copies[k].parent = par
        copies[k].location = (0, 0, 0)
    copies["fingerL"].location = (0, grip / 2, 0)
    copies["fingerR"].location = (0, -grip / 2, 0)
    return root, copies


def mug(loc=(0, 0, 0), yaw=0.0, tilt=(0, 0), material=None, h=0.128, r=0.054, q=1.0, inner=None):
    """A plain straight-sided mug with a D handle."""
    m = std()
    material = material or m["miss"]
    seg = max(16, int(48 * q))
    t = 0.0045
    prof = [(0, 0.0), (r - 0.010, 0.0)]
    for i in range(1, 5):
        a = i / 4 * PI / 2
        prof.append((r - 0.010 + 0.010 * math.sin(a), 0.010 - 0.010 * math.cos(a)))
    prof += [(r, h - t / 2)]
    for i in range(1, 5):
        a = i / 4 * PI
        prof.append((r - t / 2 + t / 2 * math.cos(a), h - t / 2 + t / 2 * math.sin(a)))
    prof += [(r - t, 0.012), (r - t - 0.006, 0.006), (0, 0.006)]
    body = lathe("mug", prof, seg, material, sharp=50)
    R = 0.034
    pts = []
    for i in range(9):
        a = rad(-78 + 156 * i / 8)
        pts.append((r - 0.004 + R * 0.98 * math.cos(a), 0, h * 0.5 + R * 1.18 * math.sin(a)))
    pts = [(r - 0.006, 0, pts[0][2])] + pts + [(r - 0.006, 0, pts[-1][2])]
    hd = sweep("handle", pts, 0.0082, material, seg=max(8, int(16 * q)), res=max(3, int(8 * q)))
    o = join([body, hd], "mug")
    o.location = loc
    o.rotation_euler = (rad(tilt[0]), rad(tilt[1]), rad(yaw))
    return o


if __name__ == "__main__":
    import sys

    out = sys.argv[1]
    reset()
    m = std()
    floor(40, m["ground"])
    build_arm((0, 0, 0), 0, (0.50, 0.0, 0.055), pitch=-90, grip=0.090)
    mug((0.50, 0.0, 0), yaw=70)
    build_arm((0.2, 0.95, 0), -20, (0.42, 0.10, 0.32), pitch=-52, grip=0.12)
    mug((0.72, 0.62, 0), yaw=-30, material=m["hold"])
    world("#DDE1E6", 0.75, top="#FFFFFF")
    area((1.6, -2.2, 3.2), (0.3, 0.2, 0.2), 95, 1.8)
    area((-2.4, -0.6, 1.8), (0.3, 0.2, 0.3), 26, 2.2, "#DDE6FF")
    camera((2.35, -2.15, 1.45), (0.30, 0.28, 0.25), lens=62)
    render(out, 1200, 800, samples=40)
