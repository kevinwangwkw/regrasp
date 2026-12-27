"""Poses the person or the humanoid for still renders (the browser does the same in js/viewer.js).

Figure frame: feet at the origin, facing -Y, X to the figure's left.
"""
from arm import arm_parts
from figures import FORE, HEAD_Z, SHOULDER, THIGH, UPPER, compile_parts, humanoid_parts, person_parts
from lib import *

HELD = 0.1085


def basis(hinge, frm, to):
    z = (frm - to).normalized()
    x = hinge.normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = frm
    return m


def figure(kind, m, loc=(0, 0, 0), heading=0.0, right=None, left=None, look=(0.42, 0.0), twist=0.0, legs=True, q=1.0, body=True):
    """right/left are (x, y, z, pitch, grip) for the point between the fingertips, in the figure frame.

    heading turns the figure about Z in degrees; look is (nod, turn) in radians.
    """
    isbot = kind == "humanoid"
    P = humanoid_parts(m, q) if isbot else person_parts(m, q)
    T = compile_parts(P, kind + "_", 1)
    # the grip's own jaws stay behind at the origin; the posed fingers replace them
    for o in list(bpy.context.scene.objects):
        if o.type == "MESH" and o.parent and o.parent.name.startswith("grp"):
            bpy.data.objects.remove(o)
    root = empty("fig", loc)
    root.rotation_euler = (0, 0, rad(heading))
    out = []

    def put(o, mx, copy=False):
        o = link(o.copy()) if copy else o
        o.parent = root
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = mx
        out.append(o)
        return o

    I = Matrix.Identity(4)
    tw = Matrix.Rotation(twist, 4, "Z")
    if body:
        put(T["torso"], tw)
        put(T["pelvis"], I)
        put(T["head"], tw @ Matrix.Translation((0, -0.012, HEAD_Z)) @ Matrix.Rotation(look[1], 4, "Z") @ Matrix.Rotation(look[0], 4, "X"))
    else:
        for n in ("torso", "pelvis", "head"):
            bpy.data.objects.remove(T[n])
    for s in (1, -1):
        if legs and body:
            put(T["thighL"], Matrix.Translation((s * 0.095, 0, 0.90)), s < 0)
            put(T["shinL"], Matrix.Translation((s * 0.095, 0, 0.48)), s < 0)
    if not (legs and body):
        for n in ("thighL", "shinL"):
            bpy.data.objects.remove(T[n])
    fingers = None if isbot else {k: v for k, v in arm_parts(q).items()}
    if fingers:
        for k in list(fingers):
            if not k.startswith("finger"):
                bpy.data.objects.remove(fingers.pop(k))

    for s, tgt in ((1, left), (-1, right)):
        x, y, z, pitch, grip = tgt
        R = Matrix.Rotation(-rad(pitch), 4, "X")
        K = V((x, y, z))
        if isbot:
            off = V((-s * 0.0715, -0.076, 0))
            wrist = K - (R @ off)
            hand = Matrix.Translation(wrist) @ R
        else:
            wrist = K - (R @ V((0, -0.192, 0.060)))
            hand = Matrix.Translation(K - (R @ V((0, -0.142, 0)))) @ R
        S = tw @ V((s * SHOULDER[0], 0, SHOULDER[2]))
        pole = V((s * 0.55, 0.45, -1))
        D = wrist - S
        d = D.length
        if d > UPPER + FORE - 0.002:
            D *= (UPPER + FORE - 0.002) / d
            d = UPPER + FORE - 0.002
            wrist = S + D
        dr = D.normalized()
        h = (UPPER**2 - FORE**2 + d * d) / (2 * d)
        k = math.sqrt(max(0, UPPER**2 - h * h))
        hinge = D.cross(pole).normalized()
        e = hinge.cross(dr).normalized()
        if e.dot(pole) < 0:
            e.negate()
        el = S + dr * h + e * k
        first = s > 0
        put(T["upperL"], basis(hinge, S, el), not first)
        put(T["foreL"], basis(hinge, el, wrist), not first)
        if isbot:
            c = max(0.0, min(1.25, (0.155 - grip) / (0.155 - HELD)))
            mix = lambda a, b: a + (b - a) * c
            inner = hand @ Matrix.Diagonal((s, 1, 1, 1)) @ Matrix.Rotation(-PI / 2, 4, "X")
            r0 = inner @ Matrix.Translation((0.001, 0, -0.088)) @ Matrix.Rotation(mix(0.02, 0.21), 4, "Y")
            r1 = r0 @ Matrix.Translation((0, 0, -0.036)) @ Matrix.Rotation(mix(0.12, 0.84), 4, "Y")
            r2 = r1 @ Matrix.Translation((0, 0, -0.028)) @ Matrix.Rotation(mix(0.10, 0.87), 4, "Y")
            for n, mx in (("palm", inner), ("row0", r0), ("row1", r1), ("row2", r2), ("thumb", inner @ Matrix.Rotation(mix(0.35, 0), 4, "X"))):
                put(T[n], mx, not first)
        else:
            put(T["_grip"], hand, not first)
            put(T["_fist"], hand, not first)
            for n, sg in (("fingerL", 1), ("fingerR", -1)):
                f = hand @ Matrix.Translation((sg * grip / 2, 0.082, 0)) @ Matrix.Rotation(-PI / 2, 4, "Z") @ Matrix.Scale(0.92, 4)
                put(fingers[n], f, not first)
    return root, out


if __name__ == "__main__":
    # check: both figures at a worktop holding a mug
    import sys

    from arm import mug
    from kit import kit_mats

    reset()
    m = kit_mats()
    floor(20, m["ground"])
    R = (-0.20, -0.50, 1.235, -5, HELD)
    L = (0.33, -0.27, 1.13, -14, 0.08)
    for k, x in (("person", -0.7), ("humanoid", 0.7)):
        figure(k, m, (x, 0, 0), 0, R, L)
        mug((x + R[0], R[1], R[2] - 0.066), yaw=-60, material=mat("mug", "#FFC21A", 0.38, coat=0.2))
        box("top", (1.08, 0.52, 0.045), (x + 0.02, -0.5, 0.9775), m["shell"], 0.006)
    world("#DDE1E6", 0.6, top="#FFFFFF")
    area((-2.2, -3.0, 3.6), (0, 0, 1), 170, 1.6)
    camera((-1.4, -4.6, 2.1), (0, -0.2, 1.15), lens=70)
    render(sys.argv[1], 1100, 600, samples=12, pct=70)
