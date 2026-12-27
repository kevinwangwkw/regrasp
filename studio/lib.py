"""Shared modelling and rendering helpers for every Regrasp graphic.

Everything on the site is generated from these scripts with Blender's Python
module (pip install bpy). Units are metres, Z is up.
"""
import math
import os

import bpy  # must come before bmesh
import bmesh
from mathutils import Euler, Matrix, Quaternion, Vector

V = Vector
PI = math.pi
rad = math.radians

# ---------------------------------------------------------------- colour

INK = "#14161B"
GROUND = "#E6E7E4"
SHELL = "#EDEEEB"
MISS = "#FF4A1C"
HOLD = "#1F3DFF"


def lin(hexstr, a=1.0):
    h = hexstr.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i : i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, a)


_mats = {}


def mat(name, color, rough=0.45, metal=0.0, coat=0.0, trans=0.0, emit=0.0, ior=1.45, sheen=0.0, alpha=1.0):
    if name in _mats and name in bpy.data.materials:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.12
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["IOR"].default_value = ior
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Alpha"].default_value = alpha
    if emit:
        b.inputs["Emission Color"].default_value = lin(color)
        b.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = lin(color)
    _mats[name] = m
    return m


def std():
    """The material set used across every scene."""
    return dict(
        shell=mat("shell", SHELL, 0.38, coat=0.25),
        dark=mat("dark", "#23262C", 0.42),
        black=mat("black", "#0C0D10", 0.22, coat=0.6),
        rubber=mat("rubber", "#2B2E35", 0.78),
        steel=mat("steel", "#B9BDC2", 0.28, metal=1.0),
        hold=mat("hold", HOLD, 0.42),
        miss=mat("miss", MISS, 0.40, coat=0.15),
        ground=mat("ground", GROUND, 0.9),
    )


# ---------------------------------------------------------------- scene


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    return s


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    o.location = loc
    link(o)
    if parent:
        o.parent = parent
    return o


def parent(child, par, keep=False):
    if keep:
        bpy.context.view_layer.update()
        mw = child.matrix_world.copy()
        child.parent = par
        child.matrix_parent_inverse = par.matrix_world.inverted()
        child.matrix_world = mw
    else:
        child.parent = par
    return child


def from_bm(name, bm, material=None, smooth=True, sharp=40):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=rad(sharp))
    o = bpy.data.objects.new(name, me)
    if material:
        me.materials.append(material)
    return link(o)


def weighted(o):
    m = o.modifiers.new("wn", "WEIGHTED_NORMAL")
    m.keep_sharp = True
    return o


def subsurf(o, lv=2):
    m = o.modifiers.new("ss", "SUBSURF")
    m.levels = lv
    m.render_levels = lv
    return o


def bevel(o, w, seg=3, angle=35):
    m = o.modifiers.new("bv", "BEVEL")
    m.width = w
    m.segments = seg
    m.limit_method = "ANGLE"
    m.angle_limit = rad(angle)
    m.harden_normals = False
    return o


def apply_all(o):
    """Bake modifiers into the mesh."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    o.modifiers.clear()
    o.data = me
    return o


def join(objs, name):
    """Join meshes, baking modifiers and transforms; result sits at the world origin."""
    bpy.context.view_layer.update()
    for o in objs:
        apply_all(o)
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, selected_objects=objs, object=objs[0]):
        bpy.ops.object.join()
    objs[0].name = name
    objs[0].data.name = name
    return objs[0]


# ---------------------------------------------------------------- shapes


def orient(o, a, b, up=(0, 0, 1)):
    """Place an object modelled along +Z so it runs from a to b."""
    a, b = V(a), V(b)
    o.location = a
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (b - a).to_track_quat("Z", "Y")
    return o


def rprofile(r0, r1, z0, z1, b0, b1, n=4):
    """Lathe profile for a (tapered) cylinder with rounded rims."""
    p = [(0, z0), (max(r0 - b0, 0), z0)]
    for i in range(1, n + 1):
        t = i / n * PI / 2
        p.append((r0 - b0 + b0 * math.sin(t), z0 + b0 - b0 * math.cos(t)))
    for i in range(0, n + 1):
        t = i / n * PI / 2
        p.append((r1 - b1 + b1 * math.cos(t), z1 - b1 + b1 * math.sin(t)))
    p.append((0, z1))
    q = [p[0]]
    for a in p[1:]:
        if (V(a) - V(q[-1])).length > 1e-6:
            q.append(a)
    return q


def lathe(name, profile, seg=40, material=None, sharp=40):
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-7:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * PI * i / seg), r * math.sin(2 * PI * i / seg), z)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                bm.faces.new((a[0], b[i], b[j]))
            elif len(b) == 1:
                bm.faces.new((a[i], b[0], a[j]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    return weighted(from_bm(name, bm, material, sharp=sharp))


def cyl(name, r, a, b, material, bev=0.006, r1=None, seg=40, n=4):
    """Rounded cylinder from point a to point b."""
    a, b = V(a), V(b)
    h = (b - a).length
    r1 = r if r1 is None else r1
    bev = min(bev, h / 2 - 1e-5, r - 1e-5, r1 - 1e-5)
    o = lathe(name, rprofile(r, r1, 0, h, bev, bev, n), seg, material)
    return orient(o, a, b)


def capsule(name, a, b, ra, rb, material, seg=40, n=10):
    """Tapered capsule: round-ended limb from a to b."""
    a, b = V(a), V(b)
    h = (b - a).length
    p = [(0, -ra)]
    for i in range(1, n + 1):
        t = i / n * PI / 2
        p.append((ra * math.sin(t), -ra * math.cos(t)))
    for i in range(0, n + 1):
        t = i / n * PI / 2
        p.append((rb * math.cos(t), h + rb * math.sin(t)))
    o = lathe(name, p, seg, material, sharp=80)
    return orient(o, a, b)


def box(name, size, loc, material, bev=0.008, seg=3, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    b = min(bev, min(size) / 2 - 1e-5)
    if b > 1e-5:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, segments=seg, profile=0.5, affect="EDGES")
    o = weighted(from_bm(name, bm, material))
    o.location = loc
    if rot:
        o.rotation_euler = Euler([rad(x) for x in rot])
    return o


def superloop(rx, ry, n=2.6, seg=32, cx=0.0, cy=0.0):
    out = []
    for i in range(seg):
        t = 2 * PI * i / seg
        c, s = math.cos(t), math.sin(t)
        out.append((cx + rx * math.copysign(abs(c) ** (2 / n), c), cy + ry * math.copysign(abs(s) ** (2 / n), s)))
    return out


def loft(name, secs, material, seg=32, cap=0.5, a=None, b=None, sub=0):
    """Skin a stack of superellipse sections: (z, rx, ry, exponent, cx, cy)."""
    bm = bmesh.new()
    rings = []
    for s in secs:
        z, rx, ry = s[0], s[1], s[2]
        n = s[3] if len(s) > 3 else 2.6
        cx = s[4] if len(s) > 4 else 0
        cy = s[5] if len(s) > 5 else 0
        rings.append([bm.verts.new((x, y, z)) for x, y in superloop(rx, ry, n, seg, cx, cy)])
    for p, q in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((p[i], p[j], q[j], q[i]))
    for ring, sgn, s in ((rings[0], -1, secs[0]), (rings[-1], 1, secs[-1])):
        # domed caps so shells never end in a hard flat disc
        z, rx, ry = s[0], s[1], s[2]
        n = s[3] if len(s) > 3 else 2.6
        cx = s[4] if len(s) > 4 else 0
        cy = s[5] if len(s) > 5 else 0
        prev = ring
        dome = cap * min(rx, ry)
        steps = 5
        for k in range(1, steps):
            t = k / steps * PI / 2
            cur = [bm.verts.new((x, y, z + sgn * dome * math.sin(t))) for x, y in superloop(rx * math.cos(t), ry * math.cos(t), n, seg, cx, cy)]
            for i in range(seg):
                j = (i + 1) % seg
                bm.faces.new((prev[i], prev[j], cur[j], cur[i]))
            prev = cur
        c = bm.verts.new((cx, cy, z + sgn * dome))
        for i in range(seg):
            bm.faces.new((prev[i], prev[(i + 1) % seg], c))
    o = from_bm(name, bm, material, sharp=70)
    if sub:
        subsurf(o, sub)
    if a is not None:
        orient(o, a, b)
    return o


def sweep(name, pts, radius, material, seg=16, res=12, closed=False, taper=None, bez=True):
    """Round tube along a smooth path."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = max(1, seg // 4)
    cu.resolution_u = res
    cu.use_fill_caps = True
    sp = cu.splines.new("NURBS" if bez else "POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
        if taper:
            sp.points[i].radius = taper[i]
    sp.use_cyclic_u = closed
    if bez:
        sp.order_u = min(4, len(pts))
        sp.use_endpoint_u = not closed
    o = link(bpy.data.objects.new(name, cu))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    bpy.data.objects.remove(o)
    me.name = name
    me.shade_smooth()
    me.materials.clear()
    if material:
        me.materials.append(material)
    return link(bpy.data.objects.new(name, me))


def fuse(objs, name, voxel=0.004, smooth=6, material=None, sub=0):
    """Melt overlapping parts into one continuous skin."""
    o = join(objs, name)
    r = o.modifiers.new("rm", "REMESH")
    r.mode = "VOXEL"
    r.voxel_size = voxel
    r.use_smooth_shade = True
    s = o.modifiers.new("sm", "SMOOTH")
    s.factor = 0.5
    s.iterations = smooth
    if sub:
        subsurf(o, sub)
    if material:
        o.data.materials.clear()
        o.data.materials.append(material)
    return o


def boolean(o, cutter, op="DIFFERENCE"):
    m = o.modifiers.new("bool", "BOOLEAN")
    m.object = cutter
    m.operation = op
    m.solver = "EXACT"
    cutter.hide_render = True
    cutter.hide_viewport = False
    cutter.display_type = "WIRE"
    return o


# ---------------------------------------------------------------- camera and light


def camera(loc, target, lens=50, ortho=None, clip=200, dof=None, fstop=4.0):
    c = bpy.data.cameras.new("cam")
    c.lens = lens
    c.clip_end = clip
    if ortho:
        c.type = "ORTHO"
        c.ortho_scale = ortho
    o = link(bpy.data.objects.new("cam", c))
    o.location = loc
    o.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    if dof:
        c.dof.use_dof = True
        c.dof.focus_distance = (V(dof) - V(loc)).length
        c.dof.aperture_fstop = fstop
    bpy.context.scene.camera = o
    return o


def area(loc, target, energy, size, color="#FFFFFF", size_y=None):
    li = bpy.data.lights.new("area", "AREA")
    li.energy = energy
    li.size = size
    if size_y:
        li.shape = "RECTANGLE"
        li.size_y = size_y
    li.color = lin(color)[:3]
    o = link(bpy.data.objects.new("area", li))
    o.location = loc
    o.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def sun(rot, energy=3.0, angle=6, color="#FFFFFF"):
    li = bpy.data.lights.new("sun", "SUN")
    li.energy = energy
    li.angle = rad(angle)
    li.color = lin(color)[:3]
    o = link(bpy.data.objects.new("sun", li))
    o.rotation_euler = [rad(x) for x in rot]
    return o


def world(color="#FFFFFF", strength=0.8, top=None):
    """Plain or two-tone studio surround."""
    s = bpy.context.scene
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes.get("Background") or nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    if top:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sx = nt.nodes.new("ShaderNodeSeparateXYZ")
        mr = nt.nodes.new("ShaderNodeMapRange")
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mr.inputs["From Min"].default_value = -0.3
        mr.inputs["From Max"].default_value = 0.9
        nt.links.new(tc.outputs["Generated"], sx.inputs[0])
        nt.links.new(sx.outputs["Z"], mr.inputs["Value"])
        nt.links.new(mr.outputs[0], mx.inputs["Factor"])
        cols = [i for i in mx.inputs if i.type == "RGBA"]
        cols[0].default_value = lin(color)
        cols[1].default_value = lin(top)
        out = [o for o in mx.outputs if o.type == "RGBA"][0]
        nt.links.new(out, bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = lin(color)
    return w


def floor(size=60, material=None, catcher=False, z=0.0):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size / 2)
    o = from_bm("floor", bm, material, smooth=False)
    o.location.z = z
    o.is_shadow_catcher = catcher
    return o


def render(path, w, h, samples=64, transparent=False, exposure=0.0, look=None, pct=100, bounces=6, view="Khronos PBR Neutral"):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.device = "CPU"
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.02
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces = bounces
    c.diffuse_bounces = min(bounces, 4)
    c.glossy_bounces = min(bounces, 4)
    c.transmission_bounces = 8
    c.caustics_reflective = False
    c.caustics_refractive = False
    s.render.film_transparent = transparent
    s.render.resolution_x = w
    s.render.resolution_y = h
    s.render.resolution_percentage = pct
    s.view_settings.view_transform = view
    if look:
        s.view_settings.look = look
    s.view_settings.exposure = exposure
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    s.render.image_settings.compression = 30
    s.render.filepath = os.path.abspath(path)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.render.render(write_still=True)


def export_glb(path, objs):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.abspath(path),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_animations=False,
        export_texcoords=False,
        export_yup=True,
    )


# ---------------------------------------------------------------- web export


def bake_ao(objs, samples=48, dist=0.10, floor_z=None):
    """Bake ambient occlusion into each mesh's colour attribute."""
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    s.world = s.world or bpy.data.worlds.new("w")
    s.world.light_settings.distance = dist
    s.render.bake.target = "VERTEX_COLORS"
    s.render.bake.use_selected_to_active = False
    for o in objs:
        a = o.data.color_attributes.new("ao", "FLOAT_COLOR", "CORNER")
        o.data.color_attributes.active_color = a
        for x in bpy.context.scene.objects:
            x.select_set(False)
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type="AO")


def pack(path, objs, ao_gain=1.0):
    """Write meshes as one small binary the site reads directly (see js/meshpack.js).

    Layout: uint32 header length, JSON header, then per mesh int16 xyz + pad,
    int8 normal + pad, uint8 rgb + ao, uint16 indices. Y-up, metres.
    """
    import json
    import struct

    blobs, head, off = [], [], 0
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        me.calc_loop_triangles()
        ao = me.color_attributes.get("ao")
        cols = []
        for m in me.materials:
            c = m.diffuse_color
            cols.append(tuple(c[:3]))
        cn = me.corner_normals
        ext = max(1e-6, max(max(abs(c) for c in v.co) for v in me.vertices))
        scale = ext / 32767
        index, verts, idx = {}, [], []
        for t in me.loop_triangles:
            mc = cols[me.polygons[t.polygon_index].material_index] if cols else (0.8, 0.8, 0.8)
            for li in t.loops:
                p = me.vertices[me.loops[li].vertex_index].co
                n = cn[li].vector
                a = ao.data[li].color[0] if ao else 1.0
                a = max(0.0, min(1.0, 1 - (1 - a) * ao_gain))
                srgb = [int(round(255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055))) for c in mc]
                key = (
                    round(p.x / scale), round(p.z / scale), round(-p.y / scale),
                    round(n.x * 127), round(n.z * 127), round(-n.y * 127),
                    *srgb, int(round(a * 63)) * 4,
                )
                i = index.get(key)
                if i is None:
                    i = index[key] = len(verts)
                    verts.append(key)
                idx.append(i)
        nv, ni = len(verts), len(idx)
        assert nv < 65536, (o.name, nv)
        b = b"".join(struct.pack("<4h", *v[0:3], 0) for v in verts)
        b += b"".join(struct.pack("<4b", *v[3:6], 0) for v in verts)
        b += b"".join(struct.pack("<4B", *v[6:9], min(255, v[9])) for v in verts)
        b += struct.pack("<%dH" % ni, *idx)
        b += b"\0" * (-len(b) % 4)
        head.append(dict(name=o.name, off=off, nv=nv, ni=ni, scale=scale))
        blobs.append(b)
        off += len(b)
    h = json.dumps(head, separators=(",", ":")).encode()
    h += b" " * (-len(h) % 4)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as f:
        f.write(struct.pack("<I", len(h)) + h + b"".join(blobs))
    print("packed", path, round(os.path.getsize(path) / 1024), "KB", [(x["name"], x["ni"] // 3) for x in head])
