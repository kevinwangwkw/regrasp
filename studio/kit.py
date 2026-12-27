"""The capture kit: camera glasses and the handheld grip."""
import math
import sys

from lib import *


def skin(name, rings, material, closed_ends=True, dome=0.0, sharp=70, sub=0):
    """Skin a list of equal-length point loops into one surface."""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if closed_ends:
        for ring, other in ((vs[0], vs[1]), (vs[-1], vs[-2])):
            c = sum((v.co for v in ring), V((0, 0, 0))) / n
            c2 = sum((v.co for v in other), V((0, 0, 0))) / n
            d = (c - c2).normalized()
            prev = ring
            if dome:
                rad_ = min((v.co - c).length for v in ring)
                for k in range(1, 5):
                    t = k / 5 * PI / 2
                    cur = [bm.verts.new(c + (v.co - c) * math.cos(t) + d * rad_ * dome * math.sin(t)) for v in ring]
                    for i in range(n):
                        j = (i + 1) % n
                        bm.faces.new((prev[i], prev[j], cur[j], cur[i]))
                    prev = cur
                tip = bm.verts.new(c + d * rad_ * dome)
            else:
                tip = bm.verts.new(c)
            for i in range(n):
                bm.faces.new((prev[i], prev[(i + 1) % n], tip))
    o = from_bm(name, bm, material, sharp=sharp)
    if sub:
        subsurf(o, sub)
    return o


def lerp_table(t, table):
    """Smoothly interpolate rows of (t, a, b, ...)."""
    if t <= table[0][0]:
        return table[0][1:]
    for p, q in zip(table, table[1:]):
        if t <= q[0]:
            u = (t - p[0]) / (q[0] - p[0])
            u = u * u * (3 - 2 * u)
            return tuple(a + (b - a) * u for a, b in zip(p[1:], q[1:]))
    return table[-1][1:]


def lens_cam(name, loc, direction, r, m, ring=None, depth=0.006):
    """A camera: dark barrel, coloured ring, domed glass."""
    d = V(direction).normalized()
    a = V(loc)
    o = [
        cyl(name + "_barrel", r, a - d * depth, a + d * 0.0012, m["dark"], 0.0006, seg=48, n=3),
        cyl(name + "_ring", r * 0.86, a + d * 0.0006, a + d * 0.0018, ring or m["steel"], 0.0003, seg=48, n=2),
        cyl(name + "_in", r * 0.74, a + d * 0.0008, a + d * 0.0020, m["black"], 0.0003, seg=48, n=2),
    ]
    dome = lathe(name + "_glass", [(r * 0.62 * math.cos(t), r * 0.26 * math.sin(t)) for t in [i / 8 * PI / 2 for i in range(9)]], 40, m["glass"])
    orient(dome, a + d * 0.0019, a + d)
    o.append(dome)
    return o


def kit_mats():
    m = std()
    m["glass"] = mat("glass", "#0A0D16", 0.05, coat=1.0)
    m["visor"] = mat("visor", "#0B0D14", 0.07, coat=1.0, ior=2.1)
    m["soft"] = mat("soft", "#24272E", 0.62, sheen=0.2)
    m["yellow"] = mat("yellow", "#FFC21A", 0.42, coat=0.15)
    return m


def glasses(m):
    """Wraparound capture glasses. Front faces -Y, temples run back along +Y. Metres."""
    objs = []
    RX, RY, TH = 0.0745, 0.0500, rad(80)

    def arc(u, off=0.0):
        t = u * TH
        p = V(((RX + off) * math.sin(t), -(RY + off) * math.cos(t) + 0.004, 0))
        n = V((math.sin(t) / RX, -math.cos(t) / RY, 0)).normalized()
        return p, n

    # visor: one curved shield with a nose cut-out
    nu, nv = 96, 14
    bm = bmesh.new()
    grid = []
    for i in range(nu + 1):
        u = -1 + 2 * i / nu
        a = abs(u)
        top = 0.0035
        bot = -0.041 * (1 - a ** 5.0) ** 0.5 - 0.006 + 0.0215 * math.exp(-((u / 0.150) ** 2)) + 0.004 * math.exp(-((a - 0.85) / 0.25) ** 2)
        row = []
        for j in range(nv + 1):
            v = j / nv
            z = top + (bot - top) * v
            p, n = arc(u * 0.985, -0.0018 - 0.0075 * v * v)
            row.append(bm.verts.new((p.x, p.y, z)))
        grid.append(row)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    v = from_bm("visor", bm, m["visor"], sharp=80)
    sol = v.modifiers.new("s", "SOLIDIFY")
    sol.thickness = 0.0022
    sol.offset = 0
    bevel(v, 0.0006, 3, 50)
    objs.append(v)

    # brow: the white structural bar with the cameras in it
    rings = []
    N = 90
    for i in range(N + 1):
        u = -1 + 2 * i / N
        p, n = arc(u, 0.0010)
        a = abs(u)
        corner = math.exp(-(((a - 0.60) / 0.17) ** 2))
        h = 0.0082 + 0.0043 * corner
        w = 0.0062 + 0.0022 * corner
        z = 0.0085 + 0.0010 * corner
        rings.append([(p + n * (x + 0.0008 * corner) + V((0, 0, z + y))) for x, y in superloop(w, h, 3.0, 36)])
    objs.append(skin("brow", rings, m["shell"], dome=0.5))

    # stereo colour cameras, centre depth window, status dot
    for s in (-1, 1):
        p, n = arc(0.60 * s, 0.0101)
        objs += lens_cam("cam", (p.x, p.y, 0.0095), n + V((0, 0, -0.10)), 0.0083, m, ring=m["yellow"])
        # downward hand-tracking camera
        p, n = arc(0.86 * s, 0.0070)
        objs += lens_cam("hand", (p.x, p.y, 0.0050), n + V((0, 0, -0.55)), 0.0042, m)
    p, n = arc(0, 0.0072)
    w = box("depth", (0.026, 0.0030, 0.0068), (p.x, p.y, 0.0086), m["black"], 0.0014, 3)
    objs.append(w)
    for x in (-0.0078, 0.0078):
        objs.append(cyl("ir", 0.0021, (x, p.y - 0.0012, 0.0086), (x, p.y - 0.0019, 0.0086), m["glass"], 0.0002, seg=24, n=2))

    # temples: slim at the hinge, thicker battery pods behind the ear
    tab = [  # t, x, y, z, half-width, half-height
        (0.00, 0.0735, -0.001, 0.0085, 0.0046, 0.0086),
        (0.16, 0.0755, 0.018, 0.0088, 0.0036, 0.0078),
        (0.45, 0.0745, 0.052, 0.0085, 0.0034, 0.0070),
        (0.66, 0.0725, 0.082, 0.0070, 0.0052, 0.0098),
        (0.82, 0.0705, 0.108, 0.0020, 0.0058, 0.0104),
        (1.00, 0.0680, 0.136, -0.0140, 0.0044, 0.0078),
    ]
    for s in (-1, 1):
        for a, b, mt, cap in ((0.0, 0.62, m["shell"], 0.6), (0.605, 1.0, m["soft"], 0.9)):
            rings = []
            K = 46
            for i in range(K + 1):
                t = a + (b - a) * i / K
                x, y, z, hw, hh = lerp_table(t, tab)
                x2, y2, z2, *_ = lerp_table(min(1, t + 0.01), tab)
                x1, y1, z1, *_ = lerp_table(max(0, t - 0.01), tab)
                d = V((x2 - x1, y2 - y1, z2 - z1)).normalized()
                side = d.cross(V((0, 0, 1))).normalized()
                up = side.cross(d).normalized()
                g = 1.0 if mt is m["shell"] else 1.03
                rings.append([V((x * s, y, z)) + V((side.x * s, side.y, side.z)) * (p_ * g) + V((up.x * s, up.y, up.z)) * (q_ * g) for p_, q_ in superloop(hw, hh, 2.8, 30)])
            objs.append(skin("temple", rings, mt, dome=cap))
        objs.append(cyl("hinge", 0.0036, (0.0738 * s, 0.0065, -0.0005), (0.0738 * s, 0.0065, 0.0175), m["dark"], 0.0006, seg=28, n=2))
        # nose pads
        pad = loft("nose", [(0, 0.0022, 0.0046, 2.2), (0.010, 0.0020, 0.0042, 2.2)], m["soft"], seg=20, cap=1.0)
        pad.location = (0.0085 * s, -0.0395, -0.0215)
        pad.rotation_euler = (rad(12), rad(-16 * s), rad(28 * s))
        objs.append(pad)
    return objs


def grip(m, opening=0.074, color=None):
    """Handheld gripper. Points along -Y, handle hangs down -Z. Metres."""
    color = color or m["hold"]
    o = []
    # head: white shell, slightly tapered towards the jaws
    o.append(loft("head", [(0.0, 0.0290, 0.0245, 3.4), (0.020, 0.0315, 0.0265, 3.6), (0.062, 0.0325, 0.0265, 3.8), (0.090, 0.0400, 0.0225, 4.2), (0.101, 0.0445, 0.0205, 4.6)],
                  m["shell"], seg=64, cap=0.10, a=(0, 0.030, 0), b=(0, -1, 0)))
    # jaw carriage
    o.append(box("rail", (0.108, 0.013, 0.030), (0, -0.0785, 0), m["dark"], 0.003, 3))
    o.append(box("slot", (0.094, 0.004, 0.008), (0, -0.0855, 0), m["black"], 0.0015, 2))
    # fingers: same shape as the arm's
    for s in (-1, 1):
        x = s * opening / 2
        o.append(box("f0", (0.021, 0.024, 0.026), (x + s * 0.0080, -0.0930, 0), m["dark"], 0.004, 3))
        o.append(box("f1", (0.0115, 0.062, 0.023), (x + s * 0.0075, -0.1290, 0), m["dark"], 0.004, 3))
        o.append(box("f2", (0.0060, 0.044, 0.0215), (x - s * 0.0002, -0.1370, 0), color, 0.0022, 3))
    # fisheye wrist camera on a short mast
    o.append(loft("mast", [(0, 0.0140, 0.0170, 3.0), (0.012, 0.0125, 0.0150, 3.0), (0.020, 0.0150, 0.0145, 3.0)], m["shell"], seg=40, cap=0.35))
    o[-1].location = (0, -0.030, 0.022)
    o += lens_cam("fish", (0, -0.0455, 0.0385), (0, -1, -0.30), 0.0108, m, ring=m["yellow"], depth=0.010)
    # handle: soft-touch pistol grip, leaning back
    secs = []
    for t, rx, ry, cy in ((0.0, 0.0138, 0.0190, 0.000), (0.016, 0.0142, 0.0196, 0.0015), (0.036, 0.0150, 0.0182, 0.0050), (0.056, 0.0154, 0.0196, 0.0085), (0.078, 0.0146, 0.0180, 0.0135), (0.096, 0.0150, 0.0200, 0.0185), (0.106, 0.0160, 0.0218, 0.0215)):
        secs.append((t, rx, ry, 2.7, 0, -cy))
    h = loft("handle", secs, m["soft"], seg=48, cap=0.35, sub=1)
    h.rotation_euler = (rad(180), 0, 0)
    h.location = (0, 0.004, -0.016)
    o.append(h)
    # shell collar where the handle meets the head
    o.append(loft("collar", [(0, 0.0185, 0.0265, 3.0), (0.012, 0.0205, 0.0290, 3.2)], m["shell"], seg=48, cap=0.3))
    o[-1].location = (0, 0.004, -0.0300)
    # trigger: a curved blade that drives the jaws
    rings = []
    for i in range(25):
        t = i / 24
        y = -0.0265 - 0.0075 * math.sin(t * PI * 0.92) - 0.0040 * t * t
        z = -0.0255 - 0.0360 * t
        w = 0.0074 - 0.0016 * t
        rings.append([V((x, y + q, z)) for x, q in superloop(w, 0.0034, 2.8, 24)])
    o.append(skin("trigger", rings, m["yellow"], dome=0.9))
    # hand loop: closes the handle into a D so it reads (and feels) like a tool
    path = [(0, -0.052, -0.020), (0, -0.0585, -0.034), (0, -0.0590, -0.060), (0, -0.0520, -0.088), (0, -0.0330, -0.1100), (0, -0.0060, -0.1185), (0, 0.0160, -0.1180)]
    rings = []
    K = 60
    pts = [V(p) for p in path]

    def cr(t):
        f = t * (len(pts) - 1)
        i = min(int(f), len(pts) - 2)
        u = f - i
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        return 0.5 * ((2 * p1) + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3)

    for i in range(K + 1):
        t = i / K
        c, d = cr(t), (cr(min(1, t + 0.01)) - cr(max(0, t - 0.01))).normalized()
        nrm = V((1, 0, 0)).cross(d).normalized()
        w = 0.0128 + 0.0030 * abs(2 * t - 1) ** 2
        rings.append([c + V((x, 0, 0)) + nrm * q for x, q in superloop(w, 0.0052, 3.2, 32)])
    o.append(skin("loop", rings, m["shell"], dome=0.4))
    o.append(loft("foot", [(0, 0.0178, 0.0245, 3.0), (0.010, 0.0182, 0.0250, 3.0)], m["shell"], seg=48, cap=0.3))
    o[-1].location = (0, 0.0245, -0.1245)
    # dock: the ring that bolts to a robot's wrist
    o.append(cyl("dock0", 0.0235, (0, 0.028, 0), (0, 0.0365, 0), m["dark"], 0.0012, seg=64, n=2))
    o.append(cyl("dock1", 0.0205, (0, 0.0355, 0), (0, 0.0405, 0), m["steel"], 0.0010, seg=64, n=2))
    for i in range(4):
        a = PI / 4 + i * PI / 2
        o.append(cyl("bolt", 0.0021, (0.0155 * math.cos(a), 0.0400, 0.0155 * math.sin(a)), (0.0155 * math.cos(a), 0.0412, 0.0155 * math.sin(a)), m["dark"], 0.0003, seg=20, n=2))
    # side stripe light
    for s in (-1, 1):
        o.append(box("led", (0.0016, 0.030, 0.0030), (s * 0.0322, -0.022, 0.006), m["hold"], 0.0007, 2))
    return o


def group(objs, name):
    r = empty(name)
    for x in objs:
        x.parent = r
    return r


def stage(tint=HOLD):
    """Transparent floor that still catches shadows and bounces brand colour."""
    floor(6, mat("kitground", tint, 0.85), catcher=True)
    world("#8FA0F0", 0.45, top="#FFFFFF")


def horizon(center, r0, r1, r2, r3, strength):
    """A glowing ring on the floor that only reflections can see: gives the visor a studio horizon."""
    mt = bpy.data.materials.new("horizon")
    mt.use_nodes = True
    nt = mt.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    up, dn = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMapRange")
    for n, a, b, c, d in ((up, r0, r1, 0, 1), (dn, r2, r3, 1, 0)):
        n.interpolation_type = "SMOOTHSTEP"
        for k, v in zip(("From Min", "From Max", "To Min", "To Max"), (a, b, c, d)):
            n.inputs[k].default_value = v
    mu = nt.nodes.new("ShaderNodeMath")
    mu.operation = "MULTIPLY"
    st = nt.nodes.new("ShaderNodeMath")
    st.operation = "MULTIPLY"
    st.inputs[1].default_value = strength
    em = nt.nodes.new("ShaderNodeEmission")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    ad = nt.nodes.new("ShaderNodeAddShader")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    L = nt.links.new
    L(tc.outputs["Object"], ln.inputs[0])
    L(ln.outputs["Value"], up.inputs["Value"])
    L(ln.outputs["Value"], dn.inputs["Value"])
    L(up.outputs[0], mu.inputs[0])
    L(dn.outputs[0], mu.inputs[1])
    L(mu.outputs[0], st.inputs[0])
    L(st.outputs[0], em.inputs["Strength"])
    L(em.outputs[0], ad.inputs[0])
    L(tr.outputs[0], ad.inputs[1])
    L(ad.outputs[0], out.inputs["Surface"])
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.4)
    o = from_bm("horizon", bm, mt, smooth=False)
    o.location = center
    for k in ("visible_camera", "visible_diffuse", "visible_shadow", "visible_transmission"):
        setattr(o, k, False)
    return o


def shot_glasses(m):
    g = group(glasses(m), "glasses")
    g.location = (0, 0.0, 0.0425)
    g.rotation_euler = (rad(1.5), 0, rad(24))
    stage()
    area((-0.50, -0.30, 0.80), (0, 0, 0.02), 8.0, 0.50)
    area((0.65, 0.30, 0.50), (0, 0, 0.02), 3.2, 0.45, "#E6ECFF")
    area((0.0, 0.8, 0.5), (0, 0, 0.03), 3.6, 0.9)
    horizon((0, 0.004, 0.0006), 0.068, 0.104, 0.106, 0.150, 0.80)
    camera((0.075, -0.50, 0.30), (0.004, 0.030, 0.022), lens=64)


def shot_grip(m):
    a = group(grip(m, opening=0.0865), "grip")
    a.location = (0, 0.02, 0.165)
    a.rotation_euler = (rad(3), rad(0), rad(-40))
    from arm import mug
    g = mug(h=0.100, r=0.0425, material=m["yellow"])
    g.parent = a
    g.location = (0, -0.139, -0.058)
    g.rotation_euler = (0, 0, rad(-62))
    stage()
    area((-0.55, -0.45, 0.75), (0, 0, 0.12), 8.5, 0.50)
    area((0.70, -0.10, 0.45), (0, 0, 0.12), 3.4, 0.40, "#E6ECFF")
    area((0.1, 0.75, 0.55), (0, 0, 0.12), 5.0, 0.8)
    camera((0.06, -0.80, 0.36), (-0.036, -0.022, 0.108), lens=70)


SHOTS = {"glasses": (shot_glasses, 1500, 1000), "grip": (shot_grip, 1200, 1300)}

if __name__ == "__main__":
    which, out = sys.argv[1], sys.argv[2]
    pct, spp = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (100, 160)
    reset()
    m = kit_mats()
    fn, w, h = SHOTS[which]
    fn(m)
    render(out, w, h, samples=spp, transparent=True, pct=pct)
