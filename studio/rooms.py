"""The test rooms: four furnished sets in a row, seen square-on so each room is exactly a quarter of the picture.

    python rooms.py out.png [percent] [samples]
"""
import random
import sys

from arm import arm_parts, build_arm, mug
from kit import kit_mats, lens_cam
from lib import *
from pose import HELD, figure

W, D, H, T = 2.5, 2.3, 2.22, 0.06
YELLOW = "#FFC21A"


def wall_mats():
    return dict(
        yellow=mat("wy", YELLOW, 0.7), blue=mat("wb", HOLD, 0.7), red=mat("wr", MISS, 0.7), ink=mat("wi", "#1A1D23", 0.7),
        white=mat("white", "#F6F7F4", 0.55), tile=mat("tile", "#DCDFE2", 0.4), kraft=mat("kraft", "#D3A56B", 0.8),
        obj=mat("obj", YELLOW, 0.38, coat=0.2), oak=mat("oak", "#E2C79E", 0.55), concrete=mat("conc", "#C3C7CB", 0.8), leaf=mat("leaf", "#1E7A4C", 0.6),
        lilac=mat("lilac", "#C9D0FF", 0.6),
    )


def room(i, wall, floor_mat, c):
    x = i * W
    box("floor", (W, D, 0.12), (x + W / 2, D / 2, -0.06), floor_mat, 0.0)
    box("lip", (W, 0.03, 0.12), (x + W / 2, -0.015, -0.06), c["white"], 0.0)
    box("back", (W, T, H), (x + W / 2, D + T / 2, H / 2), wall, 0.0)
    box("cap", (W, T + 0.02, 0.02), (x + W / 2, D + T / 2, H + 0.01), c["white"], 0.0)


def side(x, c):
    box("side", (T, D + T + 0.02, H + 0.03), (x, (D + T) / 2, (H + 0.03) / 2), c["white"], 0.0)
    box("sidefoot", (T + 0.004, 0.04, 0.128), (x, -0.016, -0.060), c["white"], 0.0)


def cross(x, y, z, m, s=0.10, rot=0, t=0.012):
    for a in (45, 135):
        box("x", (s, t, 0.0016), (x, y, z + 0.0008), m, 0.0, rot=(0, 0, a + rot))


def tray(x, y, z, w, d, h, m, c):
    """Open storage tote."""
    t = 0.012
    p = [box("t", (w, d, t), (x, y, z + t / 2), m, 0.004, 2)]
    p += [box("t", (w, t, h), (x, y + s * (d / 2 - t / 2), z + h / 2), m, 0.004, 2) for s in (-1, 1)]
    p += [box("t", (t, d, h), (x + s * (w / 2 - t / 2), y, z + h / 2), m, 0.004, 2) for s in (-1, 1)]
    p += [box("t", (w + 0.02, 0.018, 0.022), (x, y - d / 2, z + h - 0.011), m, 0.004, 2), box("lab", (w * 0.34, 0.004, h * 0.32), (x, y - d / 2 - 0.001, z + h * 0.42), c["white"], 0.001, 1)]
    return p


def carton(x, y, z, w, d, h, c, rot=0, m=None):
    box("carton", (w, d, h), (x, y, z + h / 2), m or c["kraft"], 0.004, 2, rot=(0, 0, rot))
    o = box("tape", (w * 0.16, d + 0.003, h + 0.003), (x, y, z + h / 2), c["white"], 0.004, 2, rot=(0, 0, rot))
    return o


def towels(x, y, z, cols, w=0.30, d=0.22, t=0.045, seed=1):
    r = random.Random(seed)
    for k, m in enumerate(cols):
        box("towel", (w + r.uniform(-0.01, 0.01), d, t), (x + r.uniform(-0.006, 0.006), y, z + t * (k + 0.5)), m, t * 0.46, 4, rot=(0, 0, r.uniform(-3, 3)))


def hanging(x, y, z, w, h, m):
    """Cloth held at one point."""
    bm = bmesh.new()
    nu, nv = 56, 40
    g = []
    for j in range(nv + 1):
        v = j / nv
        row = []
        for i in range(nu + 1):
            u = i / nu * 2 - 1
            spread = 0.10 + 0.90 * (v ** 0.62)
            px = u * w / 2 * spread
            py = 0.040 * math.sin(u * 7.5 + v * 1.1) * (0.35 + v) + 0.016 * math.sin(u * 15 + 2) * v
            pz = -v * h * (1 - 0.13 * u * u) - 0.02 * math.sin(u * 5) * v
            row.append(bm.verts.new((px, py, pz)))
        g.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
    o = from_bm("cloth", bm, m, sharp=180)
    s = o.modifiers.new("s", "SOLIDIFY")
    s.thickness = 0.005
    subsurf(o, 1)
    o.location = (x, y, z)
    return o


def heap(x, y, z, r, m, seed=3, sq=0.55):
    """Crumpled laundry."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
    rn = random.Random(seed)
    ks = [(V((rn.uniform(-1, 1), rn.uniform(-1, 1), rn.uniform(-1, 1))).normalized(), rn.uniform(3, 9), rn.uniform(0, 6)) for _ in range(9)]
    for v in bm.verts:
        n = v.co.normalized()
        a = sum(abs(math.sin(n.dot(k) * f + p)) / f for k, f, p in ks)
        v.co = n * (0.72 + 0.34 * a)
    bmesh.ops.scale(bm, vec=(r, r * 0.8, r * sq), verts=bm.verts)
    o = from_bm("heap", bm, m, sharp=180)
    o.location = (x, y, z)
    return o


def rail_cam(x, y, z, look, m):
    """One of the fixed room cameras."""
    a = V((x, y, z))
    d = (V(look) - a).normalized()
    b = box("cam", (0.075, 0.13, 0.075), a, m["dark"], 0.018, 3)
    b.rotation_mode = "QUATERNION"
    b.rotation_quaternion = d.to_track_quat("-Y", "Z")
    lens_cam("l", a + d * 0.066, d, 0.034, m, ring=mat("ringy", YELLOW, 0.4), depth=0.012)
    sweep("arm", [tuple(a), (x, y + 0.04, z + 0.05), (x, D, z + 0.09)], 0.011, m["dark"])


def table(x, y, w, d, z, top, leg, bev=0.006):
    box("top", (w, d, 0.045), (x, y, z - 0.0225), top, bev)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box("leg", (0.04, 0.04, z - 0.045), (x + sx * (w / 2 - 0.05), y + sy * (d / 2 - 0.05), (z - 0.045) / 2), leg, 0.004, 1)


# ---------------------------------------------------------------- the four rooms


def kitchen(x, m, c):
    room(0, c["yellow"], c["white"], c)
    for i in range(6):
        for j in range(5):
            if (i + j) % 2:
                box("t", (W / 6, D / 5, 0.002), (x + (i + 0.5) * W / 6, (j + 0.5) * D / 5, 0.001), c["tile"], 0.0)
    y = D - 0.31
    for k in range(3):
        cx = x + 0.12 + 0.55 * (k + 0.5)
        box("base", (0.545, 0.60, 0.74), (cx, y, 0.49), c["white"], 0.006, 2)
        box("bar", (0.20, 0.012, 0.012), (cx, y - 0.312, 0.78), m["dark"], 0.004, 2)
    box("kick", (1.65, 0.52, 0.12), (x + 0.945, y + 0.03, 0.06), m["dark"], 0.0)
    box("ctop", (1.67, 0.63, 0.036), (x + 0.945, y - 0.005, 0.878), m["dark"], 0.004, 2)
    box("sink", (0.44, 0.34, 0.004), (x + 0.42, y - 0.02, 0.898), m["steel"], 0.002, 1)
    box("sink2", (0.40, 0.30, 0.004), (x + 0.42, y - 0.02, 0.900), m["black"], 0.002, 1)
    sweep("tap", [(x + 0.42, y + 0.20, 0.89), (x + 0.42, y + 0.20, 1.12), (x + 0.42, y + 0.19, 1.24), (x + 0.42, y + 0.08, 1.25), (x + 0.42, y + 0.02, 1.20), (x + 0.42, y + 0.02, 1.15)], 0.013, m["steel"])
    for k in range(3):
        cyl("pl", 0.105, (x + 0.98, y + 0.05, 0.896 + k * 0.016), (x + 0.98, y + 0.05, 0.908 + k * 0.016), c["white"], 0.004)
    # upper cabinets with an open shelf between
    box("up", (0.545, 0.34, 0.56), (x + 0.395, D - 0.17, 1.80), c["white"], 0.006, 2)
    box("up", (0.545, 0.34, 0.56), (x + 1.495, D - 0.17, 1.80), c["white"], 0.006, 2)
    box("sh", (0.555, 0.26, 0.026), (x + 0.945, D - 0.13, 1.60), c["white"], 0.003, 1)
    for k, mm in enumerate((c["white"], m["hold"], c["white"])):
        mug((x + 0.80 + k * 0.145, D - 0.13, 1.613), yaw=-50 - k * 20, material=mm)
    # fridge
    box("fr", (0.60, 0.62, 1.86), (x + 2.10, D - 0.32, 0.95), c["white"], 0.02, 3)
    box("gap", (0.602, 0.60, 0.010), (x + 2.10, D - 0.335, 0.70), m["dark"], 0.0)
    for z0, z1 in ((0.42, 0.64), (0.78, 1.24)):
        cyl("h", 0.011, (x + 1.86, D - 0.655, z0), (x + 1.86, D - 0.655, z1), m["steel"], 0.004)
    # island
    top = 0.93
    box("isl", (1.42, 0.46, top - 0.045), (x + 1.24, 0.52, (top - 0.045) / 2), c["blue"], 0.006, 2)
    box("ist", (1.56, 0.58, 0.045), (x + 1.24, 0.52, top - 0.0225), c["white"], 0.008, 2)
    fx, fy = x + 1.20, 1.02
    R = (-0.27, -0.44, top + 0.215, -4, HELD)
    L = (0.33, -0.33, top + 0.13, -12, 0.12)
    figure("humanoid", m, (fx, fy, 0), 0, R, L, look=(0.40, -0.30), twist=-0.06)
    mug((fx + R[0], fy + R[1], R[2] - 0.066), yaw=-40, material=c["obj"])
    cross(fx + R[0], fy + R[1], top, m["miss"])
    for dx, dy, yw in ((-0.02, -0.55, -100), (0.24, -0.40, -20), (0.47, -0.56, -70)):
        cross(fx + dx, fy + dy, top, m["miss"])
        mug((fx + dx + (0.045 if dx > 0.4 else 0), fy + dy, top), yaw=yw, material=c["obj"] if dx < 0.4 else c["white"])
    rail_cam(x + 2.28, D - 0.30, 2.06, (fx, fy, 1.0), m)


def laundry(x, m, c):
    room(1, c["blue"], c["lilac"], c)
    for k in range(2):
        cx, y = x + 1.02 + 0.68 * k, D - 0.33
        box("wm", (0.62, 0.60, 0.88), (cx, y, 0.46), c["white"], 0.018, 3)
        box("pn", (0.58, 0.006, 0.11), (cx, y - 0.301, 0.81), c["tile"], 0.002, 1)
        cyl("kn", 0.030, (cx + 0.20, y - 0.300, 0.81), (cx + 0.20, y - 0.330, 0.81), m["dark"], 0.006)
        box("dp", (0.12, 0.004, 0.034), (cx + 0.04, y - 0.3045, 0.81), m["black"], 0.001, 1)
        cyl("dr", 0.205, (cx, y - 0.296, 0.43), (cx, y - 0.330, 0.43), m["steel"] if k == 0 else m["dark"], 0.012, seg=64)
        cyl("dg", 0.155, (cx, y - 0.326, 0.43), (cx, y - 0.350, 0.43), m["black"], 0.022, seg=64, n=6)
    box("wt", (1.38, 0.63, 0.036), (x + 1.36, D - 0.325, 0.92), c["white"], 0.006, 2)
    box("sh", (1.38, 0.28, 0.030), (x + 1.36, D - 0.14, 1.52), c["white"], 0.004, 1)
    towels(x + 0.90, D - 0.15, 1.535, [c["white"], m["miss"], c["white"], c["obj"]], w=0.32, d=0.22, t=0.052, seed=4)
    towels(x + 1.30, D - 0.15, 1.535, [c["white"], c["lilac"], c["white"]], w=0.32, d=0.22, t=0.052, seed=5)
    for k, (mm, h, r) in enumerate(((c["obj"], 0.20, 0.044), (c["white"], 0.24, 0.040), (m["miss"], 0.16, 0.036))):
        cx = x + 1.62 + k * 0.125
        cyl("bt", r, (cx, D - 0.15, 1.535), (cx, D - 0.15, 1.535 + h), mm, 0.014)
        cyl("bc", r * 0.5, (cx, D - 0.15, 1.533 + h), (cx, D - 0.15, 1.57 + h), m["dark"], 0.006)
    heap(x + 1.10, D - 0.36, 1.00, 0.15, c["lilac"], 7)
    # folding table with one arm
    top = 0.90
    table(x + 1.42, 0.55, 1.42, 0.56, top, c["white"], m["dark"])
    box("ped", (0.26, 0.26, top), (x + 0.42, 0.62, top / 2), c["white"], 0.008, 2)
    box("pf", (0.42, 0.42, 0.03), (x + 0.42, 0.62, 0.015), m["dark"], 0.006, 2)
    root, _ = build_arm((x + 0.42, 0.62, top), 0, (0.60, -0.02, 0.56), pitch=-62, grip=0.026)
    hanging(x + 0.42 + 0.60, 0.60, top + 0.565, 0.46, 0.44, m["miss"])
    towels(x + 1.50, 0.56, top, [c["white"], m["miss"], c["white"]], w=0.32, d=0.24, t=0.050, seed=9)
    cross(x + 1.02, 0.42, top, m["miss"])
    # basket
    bx, by = x + 1.90, 0.55
    loft("bk", [(top + 0.004, 0.135, 0.120, 4), (top + 0.12, 0.155, 0.138, 4), (top + 0.21, 0.168, 0.150, 4)], c["obj"], seg=48, cap=0.02)
    bpy.context.scene.objects[-1].location = (bx, by, 0)
    heap(bx, by, top + 0.215, 0.150, c["white"], 11, 0.42)
    heap(bx + 0.055, by - 0.03, top + 0.26, 0.085, m["miss"], 13, 0.6)
    rail_cam(x + W - 0.15, D - 0.20, 1.96, (x + 1.2, 0.8, 0.9), m)


def living(x, m, c):
    room(2, c["red"], c["oak"], c)
    box("rug", (2.0, 1.25, 0.012), (x + 1.28, 0.96, 0.006), c["white"], 0.004, 1)
    # sofa
    sx, sy = x + 1.08, D - 0.46
    ink = mat("sofa", "#1F2228", 0.85)
    box("sb", (1.62, 0.78, 0.24), (sx, sy, 0.24), ink, 0.05, 5)
    box("sr", (1.62, 0.22, 0.52), (sx, sy + 0.28, 0.58), ink, 0.08, 6)
    for s in (-1, 1):
        box("sa", (0.20, 0.78, 0.36), (sx + s * 0.74, sy, 0.40), ink, 0.07, 6)
        box("sc", (0.64, 0.56, 0.15), (sx + s * 0.325, sy - 0.08, 0.42), ink, 0.055, 6)
        for q in (-0.28, 0.28):
            cyl("sl", 0.016, (sx + s * 0.70, sy + q, 0), (sx + s * 0.70, sy + q, 0.14), c["oak"], 0.002)
    box("cu", (0.34, 0.12, 0.34), (sx - 0.44, sy + 0.10, 0.66), c["obj"], 0.055, 6, rot=(-16, 14, 6))
    box("cu", (0.32, 0.12, 0.32), (sx + 0.46, sy + 0.10, 0.65), c["white"], 0.052, 6, rot=(-16, -10, -8))
    # frames
    for fx, fz, w, h in ((x + 0.62, 1.58, 0.44, 0.56), (x + 1.16, 1.66, 0.34, 0.40)):
        box("fr", (w, 0.03, h), (fx, D - 0.016, fz), c["white"], 0.003, 1)
    box("fa", (0.18, 0.012, 0.18), (x + 0.62, D - 0.036, 1.58), m["hold"], 0.006, 2, rot=(0, 14, 0))
    cyl("fb", 0.085, (x + 1.16, D - 0.030, 1.66), (x + 1.16, D - 0.042, 1.66), c["obj"], 0.002)
    # lamp and plant
    lx = x + 2.22
    cyl("l0", 0.12, (lx, D - 0.30, 0), (lx, D - 0.30, 0.02), m["dark"], 0.006)
    cyl("l1", 0.009, (lx, D - 0.30, 0.02), (lx, D - 0.30, 1.50), m["dark"], 0.002)
    lathe("shade", [(0.105, 1.68), (0.16, 1.44), (0.155, 1.44), (0.10, 1.678)], 48, mat("shade", "#FFFFFF", 0.7, emit=0.55))
    bpy.context.scene.objects[-1].location = (lx, D - 0.30, 0)
    # sideboard with toys, the person working behind it
    top = 0.88
    box("sd", (1.46, 0.44, 0.60), (x + 1.26, 0.50, 0.56), c["white"], 0.010, 2)
    for k in range(3):
        box("dv", (0.462, 0.012, 0.52), (x + 1.26 + (k - 1) * 0.480, 0.278, 0.56), c["white"], 0.006, 2)
        cyl("dk", 0.014, (x + 1.26 + (k - 1) * 0.480 + (0.18 if k < 2 else -0.18), 0.272, 0.66), (x + 1.26 + (k - 1) * 0.480 + (0.18 if k < 2 else -0.18), 0.250, 0.66), m["dark"], 0.004)
    for sxx in (-0.66, 0.66):
        for yy in (0.34, 0.66):
            cyl("lg", 0.018, (x + 1.26 + sxx, yy, 0), (x + 1.26 + sxx, yy, 0.27), c["oak"], 0.002)
    box("sdt", (1.50, 0.48, 0.03), (x + 1.26, 0.50, top - 0.015), c["oak"], 0.006, 2)
    fx, fy = x + 1.22, 0.99
    R = (-0.20, -0.44, top + 0.25, -8, 0.094)
    L = (0.31, -0.32, top + 0.17, -14, 0.10)
    figure("person", m, (fx, fy, 0), 0, R, L, look=(0.10, -0.16), twist=-0.05)
    box("tb", (0.090, 0.090, 0.090), (fx + R[0], fy + R[1], R[2] - 0.012), c["obj"], 0.010, 3, rot=(0, 10, 0))
    cross(fx + R[0], fy + R[1] - 0.02, top, m["miss"])
    toys = [(-0.50, -0.52, c["obj"], 14), (0.06, -0.50, m["miss"], -10), (0.10, -0.40, c["white"], 30), (0.42, -0.46, m["hold"], 24)]
    for dx, dy, mm, rt in toys:
        box("toy", (0.088, 0.088, 0.088), (fx + dx, fy + dy, top + 0.044), mm, 0.010, 3, rot=(0, 0, rt))
    box("toy", (0.088, 0.088, 0.088), (fx + 0.09, fy - 0.455, top + 0.132), c["obj"], 0.010, 3, rot=(0, 0, 12))
    for dx in (0.56,):
        cyl("ball", 0.05, (fx + dx, fy - 0.50, top + 0.001), (fx + dx, fy - 0.50, top + 0.101), m["miss"], 0.0499, n=10)
    rail_cam(x + 0.15, D - 0.20, 1.96, (fx, fy, 1.0), m)


def stock(x, m, c):
    room(3, c["ink"], c["concrete"], c)
    for dy in (0.10, 1.34):
        box("ln", (W - T, 0.055, 0.002), (x + W / 2, dy, 0.001), m["miss"], 0.0)
    # racking
    rx0, rx1, ry0, ry1 = x + 0.20, x + 2.30, D - 0.62, D - 0.08
    for px in (rx0, (rx0 + rx1) / 2, rx1):
        for py in (ry0, ry1):
            box("up", (0.04, 0.04, 2.02), (px, py, 1.01), c["white"], 0.004, 1)
    levels = (0.22, 0.80, 1.36, 1.90)
    for z in levels:
        box("sh", (rx1 - rx0 + 0.04, ry1 - ry0, 0.030), ((rx0 + rx1) / 2, (ry0 + ry1) / 2, z), c["white"], 0.003, 1)
        box("shf", (rx1 - rx0 + 0.04, 0.012, 0.055), ((rx0 + rx1) / 2, ry0 - 0.022, z), m["miss"], 0.002, 1)
    y = (ry0 + ry1) / 2 - 0.02
    fill = [
        (0.235, [(0.24, "tray", "obj"), (0.62, "tray", "obj"), (1.24, "box", 0.40), (1.72, "tray", "blue")]),
        (0.815, [(0.26, "box", 0.42), (0.72, "tray", "white"), (1.22, "tray", "blue"), (1.60, "tray", "blue"), (1.96, "box", 0.24)]),
        (1.375, [(0.24, "tray", "blue"), (0.64, "box", 0.32), (1.24, "tray", "obj"), (1.62, "tray", "white"), (1.96, "box", 0.22)]),
    ]
    for z, items in fill:
        for q, kind, a in items:
            if kind == "tray":
                tray(rx0 + q, y, z, 0.33, 0.42, 0.20, c[a], c)
                heap(rx0 + q, y, z + 0.13, 0.12, c["white"], int(q * 100), 0.5) if a == "obj" else None
            else:
                carton(rx0 + q, y, z, a, 0.40, a * 0.78, c, 0)
    # packing bench: two arms over one carton
    top = 0.90
    table(x + 1.25, 0.56, 1.96, 0.62, top, c["white"], m["dark"])
    protos = arm_parts()
    for o in protos.values():
        o.hide_render = True
    cx = x + 1.25
    build_arm((cx - 0.78, 0.62, top), 0, (0.60, -0.06, 0.40), pitch=-70, grip=0.10, protos=protos)
    mug((cx - 0.18, 0.56, top + 0.335), yaw=-35, material=c["obj"])
    build_arm((cx + 0.78, 0.62, top), 180, (0.50, 0.04, 0.245), pitch=-90, grip=0.135, protos=protos)
    # open carton
    bw, bd, bh = 0.40, 0.32, 0.20
    bx, by = cx - 0.10, 0.54
    t = 0.008
    box("b", (bw, bd, t), (bx, by, top + t / 2), c["kraft"], 0.001, 1)
    for s in (-1, 1):
        box("b", (bw, t, bh), (bx, by + s * bd / 2, top + bh / 2), c["kraft"], 0.001, 1)
        box("b", (t, bd, bh), (bx + s * bw / 2, by, top + bh / 2), c["kraft"], 0.001, 1)
        box("fl", (0.15, bd, t), (bx + s * (bw / 2 + 0.062), by, top + bh - 0.040), c["kraft"], 0.001, 1, rot=(0, s * 33, 0))
    box("fl", (bw, 0.13, t), (bx, by - bd / 2 - 0.050, top + bh - 0.040), c["kraft"], 0.001, 1, rot=(38, 0, 0))
    mug((bx - 0.08, by, top + 0.01), yaw=10, material=c["obj"])
    box("item", (0.125, 0.10, 0.17), (cx + 0.28, 0.58, top + 0.085), m["hold"], 0.008, 2)
    cross(cx + 0.46, 0.46, top, m["miss"])
    rail_cam(x + W - 0.15, D - 0.20, 1.96, (cx, 0.8, 0.9), m)


if __name__ == "__main__":
    out = sys.argv[1]
    pct = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    sm = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    reset()
    m = kit_mats()
    m.setdefault("steel", mat("steel", "#B9BDC2", 0.28, metal=1.0))
    m.setdefault("miss", mat("miss", MISS, 0.40, coat=0.15))
    c = wall_mats()
    kitchen(0, m, c)
    laundry(W, m, c)
    living(2 * W, m, c)
    stock(3 * W, m, c)
    for i in range(5):
        side(i * W, c)
    floor(80, m.get("ground") or mat("ground", GROUND, 0.9), catcher=True, z=-0.121)
    el = 21
    world("#E9ECF2", 0.55, top="#FFFFFF")
    tgt = V((2 * W, D / 2, 0.9))
    sun((38, -24, 0), 2.1, 7)
    area((2 * W, -5.0, 5.5), (2 * W, D, 0.6), 230, 7.0, size_y=2.5)
    span = 4 * W + T + 0.02
    hh = H * math.cos(rad(el)) + D * math.sin(rad(el)) + 0.30
    c0 = V((2 * W, D / 2, H / 2 - 0.02))
    dirv = V((0, -math.cos(rad(el)), math.sin(rad(el))))
    camera(c0 + dirv * 20, c0, ortho=span)
    w = 3000
    h = int(w * hh / span)
    print("size", w, h)
    render(out, w, h, samples=sm, transparent=True, pct=pct, bounces=5)
