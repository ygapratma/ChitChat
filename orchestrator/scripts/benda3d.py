"""Merender benda dan ruangan realistis (Blender Cycles) untuk latar dan insert.

Pakai: python benda3d.py <nama> <folder_tekstur> <keluar.png> [sampel]
Nama ada di SCENES. Benda pegangan ("pegang_*") keluar dengan latar transparan.
"""
import math, random, sys
import bpy
import bmesh  # harus sesudah bpy
from mathutils import Matrix, Vector

NAME, TEX, OUT = sys.argv[1:4]
SAMPLES = int(sys.argv[4]) if len(sys.argv) > 4 else 64
rnd = random.Random(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def mat(name, color, rough=0.6, bump=0.0, scale=20.0, metal=0.0, vary=0.0, image=None, stretch=None, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if bump or vary:
        co = n.new("ShaderNodeTexCoord")
        mp = n.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = stretch or (1, 1, 1)
        tx = n.new("ShaderNodeTexNoise")
        tx.inputs["Scale"].default_value = scale
        tx.inputs["Detail"].default_value = 8
        l.new(co.outputs["Object"], mp.inputs[0])
        l.new(mp.outputs[0], tx.inputs["Vector"])
        if bump:
            bp = n.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value = bump
            bp.inputs["Distance"].default_value = 0.02
            l.new(tx.outputs["Fac"], bp.inputs["Height"])
            l.new(bp.outputs[0], b.inputs["Normal"])
        if vary:
            r = n.new("ShaderNodeValToRGB")
            r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.3, 0.7
            r.color_ramp.elements[0].color = (*[c * (1 - vary) for c in color], 1)
            r.color_ramp.elements[1].color = (*[min(1, c * (1 + vary * 0.5)) for c in color], 1)
            l.new(tx.outputs["Fac"], r.inputs[0])
            l.new(r.outputs[0], b.inputs["Base Color"])
    if image:
        im = n.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(f"{TEX}/{image}")
        l.new(im.outputs[0], b.inputs["Base Color"])
    return m


def done(o, m, smooth=False, bevel=0.0):
    if m:
        o.data.materials.append(m)
    if bevel:
        mod = o.modifiers.new("b", "BEVEL")
        mod.width, mod.segments = bevel, 3
    if smooth:
        for f in o.data.polygons:
            f.use_smooth = True
    return o


def box(loc, size, m, rot=(0, 0, 0), bevel=0.006):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return done(o, m, bevel=bevel)


def cyl(loc, r, h, m, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=64, location=loc, rotation=rot)
    return done(bpy.context.object, m, True, bevel)


def lathe(profile, m, loc=(0, 0, 0), thick=0.0):
    k = 64
    v = [(r * math.cos(2 * math.pi * i / k), r * math.sin(2 * math.pi * i / k), z) for r, z in profile for i in range(k)]
    f = [(a * k + i, a * k + (i + 1) % k, (a + 1) * k + (i + 1) % k, (a + 1) * k + i) for a in range(len(profile) - 1) for i in range(k)]
    me = bpy.data.meshes.new("l")
    me.from_pydata(v, [], f)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    o = bpy.data.objects.new("l", me)
    o.location = loc
    scene.collection.objects.link(o)
    if thick:
        o.modifiers.new("s", "SOLIDIFY").thickness = thick
    return done(o, m, True)


def tube(points, r, m, cyclic=False):
    cu = bpy.data.curves.new("t", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", r, 4
    sp = cu.splines.new("NURBS")
    sp.points.add(len(points) - 1)
    for q, c in zip(sp.points, points):
        q.co = (*c, 1)
    sp.use_endpoint_u, sp.order_u, sp.use_cyclic_u = True, 4, cyclic
    o = bpy.data.objects.new("t", cu)
    scene.collection.objects.link(o)
    cu.materials.append(m)
    return o


def cloth(loc, w, h, m, waves=5, depth=0.05, rot=(0, 0, 0), taper=0.0, uv=False):
    nx, nz = 60, 40
    v, f, uvs = [], [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            u, t = i / nx, j / nz
            x = (u - 0.5) * w * (1 - taper * (1 - t))
            v.append((x, depth * math.sin(u * waves * 2 * math.pi + t) * (0.35 + 0.65 * (1 - t)), (t - 1) * h))
            uvs.append((u, t))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            f.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new("c")
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new("c", me)
    o.location, o.rotation_euler = loc, rot
    scene.collection.objects.link(o)
    o.modifiers.new("s", "SOLIDIFY").thickness = 0.004
    return done(o, m, True)


def light(loc, target, energy, size, color):
    d = bpy.data.lights.new("a", "AREA")
    d.energy, d.size, d.color = energy, size, color
    o = bpy.data.objects.new("a", d)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(o)


def bulb(loc, energy, color, r=0.05):
    d = bpy.data.lights.new("p", "POINT")
    d.energy, d.color, d.shadow_soft_size = energy, color, r
    o = bpy.data.objects.new("p", d)
    o.location = loc
    scene.collection.objects.link(o)


def camera(loc, target, lens=50, blur=0.0, focus=None):
    d = bpy.data.cameras.new("c")
    d.lens = lens
    if blur:
        d.dof.use_dof, d.dof.aperture_fstop = True, blur
        d.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
    o = bpy.data.objects.new("c", d)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(o)
    scene.camera = o


def world(color, strength):
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*color, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = strength
    scene.world = w


def wood(name="kayu", color=(0.30, 0.15, 0.07), rough=0.45):
    return mat(name, color, rough, 0.25, 6, vary=0.55, stretch=(1, 14, 14))


def plant(loc, s=1.0, tall=9):
    lathe([(0.0, 0), (0.11 * s, 0), (0.15 * s, 0.24 * s), (0.165 * s, 0.24 * s), (0.165 * s, 0.28 * s), (0.14 * s, 0.28 * s), (0.13 * s, 0.22 * s), (0, 0.22 * s)],
          mat("pot", (0.55, 0.2, 0.1), 0.85, 0.2, 40, vary=0.3), loc)
    leaf = mat("daun", (0.07, 0.25, 0.06), 0.42, 0.1, 30, vary=0.5)
    for i in range(tall * 2):
        a, up, r = i * 2.4, 0.35 + rnd.random() * 0.5, 0.18 + rnd.random() * 0.25
        n = 10
        v, f = [], []
        for k in range(n + 1):
            t = k / n
            w = 0.045 * s * math.sin(math.pi * min(1, t * 0.95 + 0.05)) ** 0.8
            d = r * s * t
            z = (up * math.sin(t * 1.9)) * s
            for side in (-1, 0, 1):
                v.append((math.cos(a) * d - math.sin(a) * w * side, math.sin(a) * d + math.cos(a) * w * side, z + (0.012 * s if side else 0)))
        for k in range(n):
            for q in (0, 1):
                b = k * 3 + q
                f.append((b, b + 1, b + 4, b + 3))
        me = bpy.data.meshes.new("d")
        me.from_pydata(v, [], f)
        o = bpy.data.objects.new("d", me)
        o.location = (loc[0], loc[1], loc[2] + 0.22 * s)
        scene.collection.objects.link(o)
        done(o, leaf, True)


def sandal(loc, rot, color):
    m = mat("karet", color, 0.7, 0.1, 80)
    for dx in (-0.06, 0.06):
        c, s = math.cos(rot), math.sin(rot)
        x, y = loc[0] + dx * c, loc[1] + dx * s
        o = cyl((x, y, loc[2] + 0.012), 0.05, 0.022, m, (0, 0, rot), 0.004)
        o.scale = (0.9, 2.3, 1)
        tip = lambda a, b, z: (x + a * c - b * s, y + a * s + b * c, loc[2] + z)
        tube([tip(-0.04, -0.03, 0.02), tip(-0.02, 0.03, 0.06), tip(0, 0.07, 0.025), tip(0.02, 0.03, 0.06), tip(0.04, -0.03, 0.02)], 0.006, m)


# ---------- ruangan ----------
def tiles(w, d, size, m1, grout, y0=0.0):
    box((0, y0, -0.03), (w, d, 0.04), grout, bevel=0)
    nx, ny = int(w / size), int(d / size)
    for i in range(nx):
        for j in range(ny):
            box((-w / 2 + (i + 0.5) * size, y0 - d / 2 + (j + 0.5) * size, -0.008), (size - 0.008, size - 0.008, 0.016), m1, bevel=0.003)


def window(x, y, z, w, h, frame, glow, bars=True):
    box((x, y - 0.01, z), (w, 0.02, h), glow, bevel=0)
    for dx in (-w / 2, 0, w / 2):
        box((x + dx, y - 0.04, z), (0.05, 0.07, h + 0.05), frame)
    for dz in (-h / 2, h / 2):
        box((x, y - 0.04, z + dz), (w + 0.1, 0.09, 0.05), frame)
    if bars:
        iron = mat("besi", (0.05, 0.05, 0.05), 0.4, metal=0.7)
        for i in range(1, 8):
            cyl((x - w / 2 + i * w / 8, y - 0.06, z), 0.008, h, iron)


def emit(color, strength):
    m = bpy.data.materials.new("e")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


def teras(angle=0.0):
    """Teras kos sore: pintu kayu yang bisa dibuka (angle derajat), jendela terali, jemuran, sandal, galon."""
    world((0.55, 0.68, 0.9), 0.55)
    tiles(4.8, 4.0, 0.4, mat("keramik", (0.52, 0.42, 0.34), 0.28, 0.05, 12, vary=0.22), mat("nat", (0.2, 0.17, 0.15), 0.9), y0=0.2)
    wall = mat("tembok", (0.38, 0.55, 0.47), 0.88, 0.18, 9, vary=0.2)
    left, right, head = -1.385, -0.515, 2.105
    box(((-3 + left) / 2, 1.55, 2.4), (left + 3, 0.1, 5.0), wall, bevel=0)
    box(((3 + right) / 2, 1.55, 2.4), (3 - right, 0.1, 5.0), wall, bevel=0)
    box(((left + right) / 2, 1.55, (head + 4.9) / 2), (right - left, 0.1, 4.9 - head), wall, bevel=0)
    # sekilas kamar di balik pintu
    inner = mat("dalam", (0.5, 0.4, 0.42), 0.9, 0.1, 9)
    box((-1.0, 3.6, 1.4), (3.4, 0.1, 3.0), inner, bevel=0)
    box((-2.4, 2.6, 1.4), (0.1, 2.0, 3.0), inner, bevel=0)
    box((0.4, 2.6, 1.4), (0.1, 2.0, 3.0), inner, bevel=0)
    box((-1.0, 2.6, 2.75), (3.4, 2.1, 0.1), inner, bevel=0)
    box((-1.0, 2.55, -0.05), (3.4, 2.1, 0.1), mat("lantai", (0.35, 0.3, 0.28), 0.5), bevel=0)
    box((-0.75, 3.1, 0.16), (1.2, 0.75, 0.24), mat("kasur", (0.12, 0.22, 0.45), 0.95, 0.3, 40), bevel=0.05)
    box((-1.0, 3.53, 1.65), (0.42, 0.02, 0.56), mat("poster", (0.75, 0.45, 0.15), 0.6), bevel=0.002)
    bulb((-0.9, 2.6, 2.35), 26, (1, 0.74, 0.46), 0.07)
    skirt = mat("plint", (0.22, 0.32, 0.28), 0.8, 0.2, 14, vary=0.35)
    box(((-3 + left) / 2, 1.49, 0.22), (left + 3, 0.03, 0.44), skirt, bevel=0.004)
    box(((3 + right) / 2, 1.49, 0.22), (3 - right, 0.03, 0.44), skirt, bevel=0.004)
    w = wood()
    leaf = [box((-0.95, 1.47, 1.05), (0.86, 0.06, 2.1), w)]
    for dz in (0.55, 1.5):
        leaf.append(box((-0.95, 1.43, dz), (0.6, 0.03, 0.66), wood("panel", (0.24, 0.115, 0.05)), bevel=0.02))
    for dx in (-0.47, 0.47):
        box((-0.95 + dx, 1.46, 1.08), (0.09, 0.1, 2.2), wood("kusen", (0.2, 0.09, 0.04)))
    box((-0.95, 1.46, 2.16), (1.03, 0.1, 0.09), wood("kusen", (0.2, 0.09, 0.04)))
    leaf.append(cyl((-0.64, 1.38, 1.0), 0.03, 0.05, mat("gagang", (0.75, 0.6, 0.3), 0.25, metal=1), (math.pi / 2, 0, 0)))
    hinge = Matrix.Translation((-1.38, 1.5, 0)) @ Matrix.Rotation(math.radians(angle), 4, "Z") @ Matrix.Translation((1.38, -1.5, 0))
    bpy.context.view_layer.update()
    for o in leaf:
        o.matrix_world = hinge @ o.matrix_world
    window(0.95, 1.5, 1.45, 0.95, 1.0, wood("jendela", (0.26, 0.12, 0.05)), emit((1.0, 0.72, 0.38), 1.6))
    cloth((0.72, 1.43, 1.9), 0.42, 0.95, mat("gorden", (0.75, 0.5, 0.3), 0.9), 4, 0.02)
    rope = [(-2.2, 1.0, 2.42), (-0.7, 0.95, 2.34), (0.7, 0.95, 2.34), (2.2, 1.0, 2.42)]
    tube(rope, 0.006, mat("tali", (0.85, 0.85, 0.8), 0.8))
    for x, cw, ch, c in ((-1.45, 0.42, 0.5, (0.6, 0.16, 0.18)), (0.05, 0.46, 0.55, (0.12, 0.25, 0.5)), (0.62, 0.36, 0.42, (0.85, 0.8, 0.7)), (1.5, 0.44, 0.52, (0.8, 0.5, 0.12))):
        cloth((x, 0.96, 2.36), cw, ch, mat("jemuran", c, 0.95, 0.1, 60, vary=0.15), 2.5, 0.025)
        for dx in (-cw / 2 + 0.04, cw / 2 - 0.04):
            box((x + dx, 0.955, 2.37), (0.012, 0.03, 0.06), mat("jepit", (0.9, 0.75, 0.2), 0.5), bevel=0.003)
    plant((1.72, 1.1, 0), 1.25)
    plant((-1.75, 1.15, 0), 1.0, 7)
    sandal((-0.6, 0.95, 0), 0.25, (0.08, 0.2, 0.55))
    sandal((-1.15, 0.98, 0), -0.15, (0.6, 0.12, 0.1))
    blue = mat("galon", (0.12, 0.4, 0.75), 0.15, coat=0.6)
    lathe([(0, 0), (0.13, 0), (0.14, 0.03), (0.13, 0.12), (0.14, 0.2), (0.13, 0.28), (0.13, 0.34), (0.05, 0.42), (0.035, 0.44), (0.035, 0.49), (0, 0.49)], blue, (0.42, 1.22, 0))
    bulb((0.1, 0.9, 2.75), 45, (1, 0.75, 0.45), 0.08)
    light((-3, -3.2, 4.2), (0, 0.8, 0.8), 330, 1.6, (1, 0.86, 0.68))
    camera((0, -4.6, 1.45), (0, 1.0, 1.32), 38)


def kamar_kos():
    """Kamar kos malam yang berantakan: lemari bercermin, kasur, jam dinding pukul tujuh, lampu gantung kecil."""
    world((0.06, 0.08, 0.18), 0.5)
    tiles(4.8, 4.0, 0.4, mat("keramik", (0.6, 0.52, 0.44), 0.25, 0.04, 12, vary=0.12), mat("nat", (0.3, 0.26, 0.23), 0.9), y0=0.2)
    box((0, 1.55, 2.4), (6, 0.1, 5.0), mat("tembok", (0.3, 0.5, 0.52), 0.9, 0.15, 9, vary=0.14), bevel=0)
    box((0, 1.49, 0.07), (6, 0.03, 0.14), wood("plint", (0.24, 0.13, 0.07)), bevel=0.004)
    # lemari dan cermin
    w = wood("lemari", (0.42, 0.24, 0.12))
    box((-1.35, 1.2, 1.1), (1.0, 0.55, 2.2), w, bevel=0.012)
    for x in (-1.6, -1.1):
        box((x, 0.915, 1.1), (0.47, 0.025, 2.08), wood("pintu", (0.5, 0.3, 0.16)), bevel=0.01)
    box((-1.6, 0.9, 1.3), (0.34, 0.01, 1.4), mat("cermin", (0.75, 0.8, 0.82), 0.04, metal=1), bevel=0.002)
    knob = mat("gagang", (0.8, 0.65, 0.35), 0.25, metal=1)
    for x in (-1.39, -1.31):
        cyl((x, 0.89, 1.05), 0.016, 0.04, knob, (math.pi / 2, 0, 0))
    for i, c in enumerate(((0.75, 0.3, 0.2), (0.85, 0.75, 0.5))):
        box((-1.35 + i * 0.05, 1.15, 2.28 + i * 0.15), (0.6 - i * 0.12, 0.4, 0.15), mat("dus", c, 0.85, 0.15, 30, vary=0.15), (0, 0, 0.08 * i), 0.012)
    # kasur
    box((1.05, 0.95, 0.17), (1.9, 1.05, 0.34), wood("dipan", (0.36, 0.2, 0.1)), bevel=0.02)
    box((1.05, 0.93, 0.42), (1.85, 1.0, 0.2), mat("kasur", (0.85, 0.8, 0.7), 0.95, 0.3, 26, vary=0.1), bevel=0.07)
    box((0.75, 0.88, 0.54), (1.2, 0.95, 0.07), mat("selimut", (0.8, 0.42, 0.18), 0.98, 0.6, 14, vary=0.25), (0, 0.02, 0.1), 0.03)
    cloth((0.74, 0.355, 0.56), 1.22, 0.4, mat("selimut2", (0.8, 0.42, 0.18), 0.98, 0.3, 40, vary=0.25), 5, 0.018)
    box((1.65, 1.15, 0.6), (0.6, 0.42, 0.17), mat("bantal", (0.35, 0.5, 0.65), 0.95, 0.25, 14, vary=0.15), (0, 0, 0.15), 0.075)
    for x, y, c, a in ((0.45, 0.85, (0.15, 0.25, 0.5), 0.4), (0.95, 0.75, (0.75, 0.72, 0.66), -0.5)):
        box((x, y, 0.6), (0.36, 0.28, 0.05), mat("baju", c, 0.98, 0.9, 11, vary=0.35), (0.05, 0, a), 0.022)
    # jam pukul tujuh
    cyl((0.0, 1.47, 2.28), 0.19, 0.04, wood("jam", (0.3, 0.15, 0.07)), (math.pi / 2, 0, 0), 0.008)
    cyl((0.0, 1.452, 2.28), 0.165, 0.02, mat("muka", (0.93, 0.91, 0.84), 0.5), (math.pi / 2, 0, 0))
    ink = mat("jarum", (0.04, 0.04, 0.05), 0.4)
    for i in range(12):
        a = i * math.pi / 6
        box((0.14 * math.sin(a), 1.438, 2.28 + 0.14 * math.cos(a)), (0.008, 0.006, 0.026), ink, (0, a, 0), 0)
    for a, long, thick in ((7 * math.pi / 6, 0.085, 0.014), (0.05, 0.125, 0.009)):
        box((long / 2 * math.sin(a), 1.434, 2.28 + long / 2 * math.cos(a)), (thick, 0.006, long), ink, (0, a, 0), 0)
    window(1.05, 1.5, 1.72, 1.0, 0.85, wood("jendela", (0.24, 0.11, 0.05)), emit((0.05, 0.09, 0.26), 0.7), bars=False)
    for x in (0.52, 1.58):
        cloth((x, 1.41, 2.27), 0.34, 1.1, mat("gorden", (0.72, 0.36, 0.3), 0.95, 0.1, 50, vary=0.2), 3.5, 0.03)
    cyl((1.05, 1.41, 2.28), 0.012, 1.6, knob, (0, math.pi / 2, 0))
    wire = [(-2.2 + i * 0.2, 1.42, 2.72 + 0.09 * math.cos(i * 0.9)) for i in range(23)]
    tube(wire, 0.005, mat("kabel", (0.05, 0.05, 0.05), 0.7))
    glow = emit((1.0, 0.62, 0.25), 7)
    for p in wire[1::2]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.022, location=(p[0], p[1], p[2] - 0.03))
        done(bpy.context.object, glow, True)
    box((-0.1, 0.55, 0.006), (1.7, 0.9, 0.012), mat("karpet", (0.55, 0.2, 0.18), 1, 0.7, 90, vary=0.25), bevel=0.004)
    bulb((0.1, 0.1, 2.75), 85, (1, 0.82, 0.6), 0.15)
    light((-2.6, -2.8, 3.2), (0, 0.8, 0.9), 95, 1.6, (1, 0.86, 0.72))
    camera((0, -4.6, 1.45), (0, 1.0, 1.32), 38)


def bulbwarm():
    bulb((0.2, 0.2, 2.5), 60, (1, 0.8, 0.55), 0.12)


def kamar():
    """Kamar kos malam: kasur lantai, meja lipat, kipas, gantungan baju."""
    world((0.05, 0.08, 0.2), 0.5)
    tiles(4.8, 4.0, 0.4, mat("keramik", (0.62, 0.6, 0.56), 0.25, 0.04, 12, vary=0.1), mat("nat", (0.3, 0.28, 0.26), 0.9), y0=0.2)
    box((0, 1.55, 2.4), (6, 0.1, 5.0), mat("tembok", (0.72, 0.6, 0.48), 0.9, 0.15, 9, vary=0.14), bevel=0)
    window(-0.95, 1.5, 1.75, 0.95, 0.9, wood("jendela", (0.24, 0.11, 0.05)), emit((0.05, 0.1, 0.28), 0.6))
    for x in (-1.5, -0.4):
        cloth((x, 1.4, 2.32), 0.4, 1.15, mat("gorden", (0.2, 0.32, 0.5), 0.95, 0.1, 50, vary=0.2), 4, 0.03)
    cyl((-0.95, 1.4, 2.33), 0.012, 1.7, mat("rel", (0.6, 0.55, 0.45), 0.3, metal=1), (0, math.pi / 2, 0))
    box((0.55, 0.95, 0.1), (2.0, 0.95, 0.2), mat("kasur", (0.25, 0.38, 0.5), 0.95, 0.3, 26, vary=0.2), bevel=0.06)
    pil = box((1.2, 1.1, 0.27), (0.6, 0.4, 0.16), mat("bantal", (0.85, 0.82, 0.76), 0.95, 0.25, 14), (0, 0, 0.12), 0.07)
    cloth((0.2, 0.52, 0.215), 0.9, 0.2, mat("selimut", (0.65, 0.3, 0.2), 0.98, 0.3, 60, vary=0.3), 3, 0.03)
    box((0.1, 0.92, 0.22), (0.95, 0.8, 0.05), mat("selimut2", (0.65, 0.3, 0.2), 0.98, 0.5, 18, vary=0.3), (0, 0, 0.08), 0.02)
    iron = mat("gantung", (0.7, 0.7, 0.72), 0.3, metal=1)
    cyl((1.1, 1.38, 2.15), 0.012, 1.3, iron, (0, math.pi / 2, 0))
    for x, c, ch in ((0.65, (0.2, 0.28, 0.2), 0.7), (0.95, (0.8, 0.78, 0.72), 0.62), (1.25, (0.12, 0.15, 0.28), 0.72), (1.55, (0.5, 0.16, 0.14), 0.6)):
        cloth((x, 1.36, 2.12), 0.3, ch, mat("baju", c, 0.95, 0.15, 60, vary=0.2), 2, 0.05)
    box((-1.6, 1.0, 0.36), (0.8, 0.5, 0.03), wood("meja", (0.45, 0.27, 0.13)))
    for x in (-1.95, -1.25):
        for y in (0.8, 1.2):
            cyl((x, y, 0.17), 0.016, 0.35, iron)
    fan = mat("kipas", (0.85, 0.85, 0.82), 0.35)
    cyl((-1.7, 1.05, 0.39), 0.09, 0.03, fan)
    cyl((-1.7, 1.05, 0.5), 0.014, 0.22, fan)
    for r in (0.05, 0.09, 0.13, 0.165):
        tube([(-1.7 + r * math.cos(a), 0.98, 0.72 + r * math.sin(a)) for a in [i * math.pi / 8 for i in range(16)]], 0.003, fan, True)
    for a in range(3):
        box((-1.7 + 0.07 * math.cos(a * 2.09), 1.02, 0.72 + 0.07 * math.sin(a * 2.09)), (0.13, 0.01, 0.075), mat("bilah", (0.3, 0.55, 0.7), 0.3), (0, -a * 2.09, 0.0), 0.004)
    cyl((-1.42, 0.95, 0.43), 0.035, 0.1, mat("gelas", (0.8, 0.3, 0.15), 0.2, coat=1))
    bulb((0.1, 0.1, 2.7), 85, (1, 0.8, 0.56), 0.15)
    light((-2.6, -2.8, 3.2), (0, 0.8, 0.9), 90, 1.6, (1, 0.85, 0.7))
    camera((0, -4.6, 1.45), (0, 1.0, 1.32), 38)


def dapur():
    """Dapur rumah Ibu di kampung, sore: kompor, panci, toples kerupuk, jendela."""
    world((0.75, 0.75, 0.7), 0.35)
    tiles(4.8, 4.0, 0.3, mat("tegel", (0.55, 0.3, 0.2), 0.35, 0.08, 14, vary=0.3), mat("nat", (0.25, 0.2, 0.17), 0.9), y0=0.2)
    box((0, 1.55, 2.4), (6, 0.1, 5.0), mat("tembok", (0.78, 0.72, 0.55), 0.9, 0.22, 8, vary=0.2), bevel=0)
    window(-0.55, 1.5, 1.85, 1.1, 0.85, wood("jendela", (0.25, 0.32, 0.2)), emit((1.0, 0.78, 0.45), 2.6), bars=False)
    for x in (-1.12, 0.0):
        cloth((x, 1.4, 2.35), 0.32, 1.05, mat("gorden", (0.85, 0.45, 0.35), 0.95, 0.1, 50, vary=0.2), 3, 0.025)
    top = wood("meja", (0.36, 0.2, 0.1))
    box((0, 1.2, 0.86), (4.4, 0.66, 0.06), top)
    box((0, 1.24, 0.42), (4.3, 0.55, 0.82), wood("lemari", (0.42, 0.26, 0.14)), bevel=0.01)
    for x in (-1.6, -0.8, 0.0, 0.8, 1.6):
        box((x, 0.955, 0.42), (0.72, 0.02, 0.7), wood("pintu", (0.33, 0.19, 0.09)), bevel=0.012)
    steel = mat("baja", (0.75, 0.75, 0.76), 0.22, 0.04, 40, metal=1)
    box((1.05, 1.18, 0.94), (0.72, 0.42, 0.1), steel, bevel=0.012)
    for x in (0.87, 1.23):
        cyl((x, 1.18, 1.0), 0.075, 0.02, mat("tungku", (0.03, 0.03, 0.03), 0.5))
    lathe([(0, 0), (0.13, 0), (0.14, 0.02), (0.14, 0.17), (0.15, 0.175), (0.15, 0.185), (0.08, 0.215), (0, 0.225)], steel, (0.87, 1.18, 1.02))
    cyl((0.87, 1.18, 1.26), 0.02, 0.03, mat("tutup", (0.02, 0.02, 0.02), 0.4))
    lathe([(0, 0), (0.09, 0.0), (0.17, 0.07), (0.18, 0.085)], mat("wajan", (0.05, 0.05, 0.05), 0.35, metal=0.8), (1.26, 1.18, 1.01), 0.006)
    can = mat("kaleng", (0.75, 0.12, 0.08), 0.35, coat=0.5)
    cyl((-1.55, 1.25, 1.09), 0.14, 0.4, can, bevel=0.01)
    cyl((-1.55, 1.25, 1.31), 0.145, 0.03, steel, bevel=0.006)
    lathe([(0, 0), (0.07, 0), (0.075, 0.2), (0.055, 0.26), (0.055, 0.29), (0, 0.29)], mat("termos", (0.15, 0.4, 0.42), 0.3, coat=0.6), (0.36, 1.25, 0.89))
    for i, c in enumerate(((0.8, 0.1, 0.05), (0.8, 0.1, 0.05), (0.75, 0.5, 0.1))):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(-1.05 + i * 0.09, 1.1, 0.93))
        done(bpy.context.object, mat("tomat", c, 0.3, coat=0.4), True)
    for i, x in enumerate((0.65, 0.95, 1.25, 1.55)):
        lathe([(0, 0), (0.06, 0), (0.12, 0.08), (0.12, 0.1)], steel if i % 2 else mat("enamel", (0.85, 0.88, 0.85), 0.25, coat=1), (x, 1.38, 1.9), 0.006)
    box((1.1, 1.4, 1.87), (1.3, 0.24, 0.04), top)
    light((-2.4, -2.8, 3.4), (0, 0.8, 1.0), 210, 1.6, (1, 0.84, 0.62))
    bulb((0.3, 0.2, 2.7), 35, (1, 0.8, 0.55), 0.15)
    camera((0, -4.6, 1.45), (0, 1.0, 1.32), 38)


# ---------- insert dan benda pegangan ----------
def textured(w, h, image, loc=(0, 0, 0), rot=(0, 0, 0), puff=0.0, crinkle=0.0, rough=0.5, coat=0.0, curl=0.0):
    nx, ny = 90, 110
    v, f = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, t = i / nx, j / ny
            edge = (math.sin(math.pi * u) * math.sin(math.pi * min(1, max(0, (t - 0.07) / 0.86)))) ** 0.45 if puff and 0.07 < t < 0.93 else 0
            z = puff * edge + curl * (u - 0.5) ** 2 * 4
            if crinkle:
                z += crinkle * edge * (math.sin(u * 23 + t * 9) * math.sin(t * 17 - u * 6) + 0.6 * math.sin(u * 41 - t * 33))
                if t < 0.07 or t > 0.93:
                    z += crinkle * 0.6 * math.sin(u * 160)
            v.append(((u - 0.5) * w, (t - 0.5) * h, z))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            f.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new("x")
    me.from_pydata(v, [], f)
    layer = me.uv_layers.new()
    for p in me.polygons:
        for li in p.loop_indices:
            i = me.loops[li].vertex_index
            layer.data[li].uv = ((i % (nx + 1)) / nx, (i // (nx + 1)) / ny)
    o = bpy.data.objects.new("x", me)
    o.location, o.rotation_euler = loc, rot
    scene.collection.objects.link(o)
    return done(o, mat("tekstur", (1, 1, 1), rough, image=image, coat=coat), True)


def table():
    world((0.6, 0.55, 0.5), 0.35)
    box((0, 0.3, -0.05), (3, 2.4, 0.1), wood("meja", (0.33, 0.17, 0.08), 0.35), bevel=0)
    light((-0.9, 0.7, 1.1), (0, 0, 0), 22, 0.35, (1, 0.86, 0.68))
    light((1.2, -0.6, 1.0), (0, 0, 0), 5, 0.8, (0.7, 0.8, 1))


def noodles(loc=(0, 0, 0), plate=False, eggs=((0.022, -0.012),)):
    s = loc
    low = 0.045 if plate else 0
    lathe([(0, 0), (0.07, 0), (0.08, 0.008), (0.135, 0.03), (0.15, 0.032)] if plate else [(0, 0), (0.045, 0), (0.05, 0.012), (0.1, 0.06), (0.112, 0.085)], mat("mangkuk", (0.88, 0.87, 0.82), 0.12, coat=1), s, 0.005)
    ms = [mat(f"mi{i}", c, 0.28, coat=0.5) for i, c in enumerate(((0.72, 0.38, 0.09), (0.8, 0.48, 0.14), (0.62, 0.3, 0.06)))]
    for i in range(150):
        a, r = rnd.random() * 6.28, rnd.random() ** 0.5 * 0.075
        x, y, pts = math.cos(a) * r, math.sin(a) * r, []
        d = rnd.random() * 6.28
        for k in range(9):
            q = math.hypot(x, y)
            if q > 0.088:
                x, y = x * 0.088 / q, y * 0.088 / q
            pts.append((s[0] + x, s[1] + y, s[2] - low + 0.07 + (0.036 if plate else 0.022) * (1 - (q / 0.1) ** 2) + rnd.random() * 0.016))
            d += rnd.uniform(-0.9, 0.9)
            x, y = x + math.cos(d) * 0.016, y + math.sin(d) * 0.016
        tube(pts, 0.0021, ms[i % 3])
    for ex, ey in eggs:
        up = s[2] - low + (0.014 if plate else 0)
        lathe([(0, 0.012), (0.018, 0.01), (0.034, 0.006), (0.044, 0.002), (0.047, 0)], mat("putih", (0.92, 0.9, 0.84), 0.3, 0.2, 60, coat=0.4), (s[0] + ex, s[1] + ey, up + 0.104))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.018, location=(s[0] + ex - 0.002, s[1] + ey - 0.002, up + 0.112))
        bpy.context.object.scale = (1, 1, 0.55)
        done(bpy.context.object, mat("kuning", (0.95, 0.42, 0.03), 0.18, coat=1), True)
    for i in range(16):
        a, r = rnd.random() * 6.28, rnd.random() * 0.075
        box((s[0] + math.cos(a) * r, s[1] + math.sin(a) * r, s[2] - low + (0.014 if plate else 0) + 0.108), (0.008, 0.004, 0.0025), mat("bawang", (0.15, 0.42, 0.08), 0.4), (rnd.random(), rnd.random(), a), 0.0008)


def insert_mi():
    table()
    noodles((0.03, -0.045, 0))
    textured(0.13, 0.155, "mi.png", (-0.045, 0.12, 0.085), (1.2, 0, 0.12), 0.016, 0.0016, 0.22, 0.7)
    metal = mat("garpu", (0.8, 0.8, 0.8), 0.18, metal=1)
    tube([(0.19, -0.13, 0.004), (0.19, -0.02, 0.006), (0.185, 0.03, 0.01), (0.182, 0.06, 0.006)], 0.0035, metal)
    for i in range(4):
        tube([(0.174 + i * 0.006, 0.055, 0.007), (0.174 + i * 0.006, 0.08, 0.012), (0.174 + i * 0.006, 0.1, 0.006)], 0.0014, metal)
    camera((0.01, -0.56, 0.43), (0.0, -0.01, 0.045), 46, 3.5, (0.05, -0.05, 0.08))


def insert_obat():
    table()
    foil = mat("foil", (0.82, 0.82, 0.84), 0.28, 0.35, 90, metal=0.9)
    box((-0.03, -0.03, 0.004), (0.12, 0.058, 0.003), foil, (0, 0, 0.35), 0.001)
    c, sn = math.cos(0.35), math.sin(0.35)
    for i in range(5):
        for j in range(2):
            if (i, j) in ((3, 0), (4, 1)):
                m = mat("kosong", (0.25, 0.25, 0.27), 0.4, metal=0.8)
            else:
                m = mat("pil", (0.9, 0.88, 0.82), 0.25, coat=1)
            x, y = (i - 2) * 0.022, (j - 0.5) * 0.026
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0085, location=(-0.03 + x * c - y * sn, -0.03 + x * sn + y * c, 0.0055))
            bpy.context.object.scale = (1, 1, 0.55 if m.name.startswith("pil") else 0.15)
            done(bpy.context.object, m, True)
    mug = mat("mug", (0.82, 0.84, 0.8), 0.15, coat=1)
    lathe([(0, 0), (0.03, 0), (0.034, 0.006), (0.035, 0.075), (0.032, 0.075), (0.031, 0.01), (0, 0.008)], mug, (0.055, 0.06, 0.001))
    tube([(0.088, 0.055, 0.064), (0.108, 0.052, 0.062), (0.112, 0.051, 0.04), (0.103, 0.052, 0.02), (0.086, 0.055, 0.018)], 0.004, mug)
    cyl((0.055, 0.06, 0.062), 0.0315, 0.001, mat("teh", (0.28, 0.07, 0.015), 0.04, coat=1))
    body, tip = mat("termometer", (0.9, 0.92, 0.94), 0.25, coat=0.6), mat("ujung", (0.7, 0.7, 0.72), 0.2, metal=1)
    tube([(-0.12, 0.075, 0.007), (-0.05, 0.095, 0.007), (0.0, 0.11, 0.007)], 0.006, body)
    tube([(0.0, 0.11, 0.007), (0.025, 0.117, 0.007)], 0.0028, tip)
    box((-0.075, 0.088, 0.0125), (0.03, 0.007, 0.002), mat("layar", (0.35, 0.45, 0.35), 0.2), (0, 0, 0.28), 0.0005)
    cloth((-0.02, 0.24, 0.17), 0.5, 0.17, mat("handuk", (0.45, 0.6, 0.62), 1, 0.6, 160, vary=0.2), 3, 0.02)
    camera((0.0, -0.50, 0.38), (0.0, -0.01, 0.02), 50, 3.5, (0.0, -0.01, 0.01))


def insert_chat():
    """HP menyala di meja; layarnya dari chat.png."""
    table()
    box((0, 0.0, 0.0055), (0.112, 0.226, 0.011), mat("bodi", (0.02, 0.02, 0.025), 0.2, coat=1), (0, 0, 0.07), 0.005)
    o = textured(0.104, 0.218, "chat.png", (0, 0, 0.0114), (0, 0, 0.07), rough=0.12)
    n = o.data.materials[0].node_tree
    b = n.nodes["Principled BSDF"]
    n.links.new(next(x for x in n.nodes if x.type == "TEX_IMAGE").outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.75
    camera((0.0, -0.17, 0.43), (0.004, -0.018, 0.0), 50, 6)


def insert_kontrol():
    """Rahasia Mamak di meja dapur: kartu kontrol, kantong obat, strip obat."""
    table()
    textured(0.15, 0.2, "kontrol.png", (-0.035, -0.02, 0.003), (0, 0, 0.12), rough=0.7, curl=0.004)
    textured(0.12, 0.15, "kantong.png", (0.085, 0.075, 0.008), (0, 0, -0.28), 0.006, 0.002, 0.3)
    foil = mat("foil", (0.82, 0.82, 0.84), 0.28, 0.35, 90, metal=0.9)
    box((0.085, -0.085, 0.004), (0.11, 0.045, 0.003), foil, (0, 0, -0.5), 0.001)
    c, sn = math.cos(-0.5), math.sin(-0.5)
    for i in range(5):
        for j in range(2):
            m = mat("pil", (0.9, 0.55, 0.5), 0.25, coat=1)
            x, y = (i - 2) * 0.02, (j - 0.5) * 0.02
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.007, location=(0.085 + x * c - y * sn, -0.085 + x * sn + y * c, 0.0055))
            bpy.context.object.scale = (1, 1, 0.55)
            done(bpy.context.object, m, True)
    camera((0.02, -0.46, 0.50), (0.022, -0.005, 0.0), 50, 4, (-0.03, -0.02, 0.01))


def insert_mentah():
    """Mi yang belum diseduh: balok mi kering di mangkuk, bungkus, bumbu, termos."""
    table()
    x0, y0 = 0.01, -0.045
    lathe([(0, 0), (0.045, 0), (0.05, 0.012), (0.1, 0.06), (0.112, 0.085)], mat("mangkuk", (0.88, 0.87, 0.82), 0.12, coat=1), (x0, y0, 0), 0.005)
    ms = [mat(f"kering{i}", c, 0.55) for i, c in enumerate(((0.85, 0.66, 0.33), (0.9, 0.73, 0.42), (0.78, 0.57, 0.26)))]
    a = 0.4
    for layer in range(5):
        for i in range(17):
            v = (i / 16 - 0.5) * 0.098
            pts = []
            for k in range(34):
                u = (k / 33 - 0.5) * 0.104
                w = v + 0.0042 * math.sin(k * 1.55 + i * 0.7 + layer * 1.9)
                z = 0.05 + layer * 0.0062 + 0.0022 * math.sin(k * 1.55 + i * 1.3 + layer)
                pts.append((x0 + u * math.cos(a) - w * math.sin(a), y0 + u * math.sin(a) + w * math.cos(a), z))
            tube(pts, 0.0017, ms[(i + layer) % 3])
    textured(0.13, 0.155, "mi.png", (-0.06, 0.13, 0.085), (1.2, 0, 0.12), 0.012, 0.002, 0.22, 0.7)
    for i, c in enumerate(((0.75, 0.75, 0.78), (0.7, 0.12, 0.05))):
        box((0.125 - i * 0.012, -0.12 + i * 0.03, 0.004 + i * 0.004), (0.034, 0.05, 0.005), mat("bumbu", c, 0.25, 0.5, 60, metal=0.7 if not i else 0.1, coat=0.5), (0, 0, 0.5 - i * 0.5), 0.002)
    lathe([(0, 0), (0.05, 0), (0.053, 0.2), (0.04, 0.25), (0.04, 0.28), (0, 0.28)], mat("termos", (0.15, 0.4, 0.42), 0.3, coat=0.6), (0.11, 0.16, 0))
    camera((0.01, -0.56, 0.43), (0.0, -0.01, 0.045), 46, 3.5, (0.0, -0.05, 0.08))


def pen(loc, rot):
    m = mat("pulpen", (0.05, 0.12, 0.5), 0.25, coat=0.8)
    o = cyl(loc, 0.0045, 0.12, m, rot)
    d = Vector((0, 0, 1))
    d.rotate(o.rotation_euler)
    p = Vector(loc)
    tube([p - d * 0.06, p - d * 0.066, p - d * 0.072, p - d * 0.076], 0.0022, mat("mata", (0.8, 0.7, 0.4), 0.2, metal=1))
    cyl(p + d * 0.064, 0.0025, 0.012, mat("klik", (0.8, 0.8, 0.8), 0.2, metal=1), rot)


def insert_buku():
    table()
    box((0, 0, 0.007), (0.172, 0.226, 0.013), mat("sampul", (0.25, 0.1, 0.35), 0.6, 0.2, 50), (0, 0, -0.08), 0.003)
    textured(0.16, 0.21, "buku.png", (0, 0, 0.0145), (0, 0, -0.08), curl=0.004, rough=0.85)
    wire = mat("spiral", (0.8, 0.8, 0.8), 0.2, metal=1)
    for i in range(18):
        x, y = -0.072 + i * 0.0085, 0.104
        a = -0.08
        X, Y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
        tube([(X, Y - 0.006, 0.014), (X, Y - 0.004, 0.026), (X, Y + 0.009, 0.026), (X, Y + 0.011, 0.004)], 0.0011, wire)
    pen((0.095, -0.02, 0.022), (math.pi / 2 - 0.05, 0, 0.35))
    camera((0.0, -0.27, 0.42), (0.01, -0.03, 0.012), 46, 5)


def studio_light():
    world((0.8, 0.8, 0.85), 0.55)
    scene.render.film_transparent = True
    light((-0.5, -0.7, 0.8), (0, 0, 0), 14, 0.4, (1, 0.92, 0.82))


def pegang_buku():
    studio_light()
    box((0, 0.01, 0), (0.15, 0.016, 0.21), mat("sampul", (0.25, 0.1, 0.35), 0.55, 0.25, 50, vary=0.15), bevel=0.004)
    box((0, -0.0005, 0.045), (0.09, 0.004, 0.05), mat("label", (0.9, 0.85, 0.72), 0.8), bevel=0.001)
    for z in (0.055, 0.045, 0.035):
        box((0, -0.003, z), (0.06, 0.001, 0.0025), mat("tulis", (0.1, 0.15, 0.45), 0.8), bevel=0)
    wire = mat("spiral", (0.8, 0.8, 0.8), 0.2, metal=1)
    for i in range(16):
        x = -0.066 + i * 0.0088
        tube([(x, -0.004, 0.098), (x, -0.008, 0.109), (x, 0.012, 0.116), (x, 0.024, 0.1)], 0.0012, wire)
    camera((0, -0.9, 0.05), (0, 0, 0), 100)


def insert_telepon():
    """HP berdering di kasur; layar panggilan dari panggil.png."""
    world((0.6, 0.55, 0.5), 0.3)
    box((0, 0.2, -0.05), (2, 2, 0.1), mat("selimut", (0.75, 0.38, 0.15), 1, 0.9, 9, vary=0.3), bevel=0)
    cloth((-0.02, 0.24, 0.12), 0.7, 0.16, mat("handuk", (0.1, 0.5, 0.6), 1, 0.7, 160, vary=0.2), 4, 0.03, (0.5, 0, 0.1))
    light((-0.9, 0.7, 1.1), (0, 0, 0), 20, 0.35, (1, 0.84, 0.64))
    light((1.2, -0.6, 1.0), (0, 0, 0), 6, 0.8, (0.7, 0.8, 1))
    box((0, 0.0, 0.0075), (0.112, 0.226, 0.011), mat("bodi", (0.02, 0.02, 0.025), 0.2, coat=1), (0, 0, 0.07), 0.005)
    o = textured(0.104, 0.218, "panggil.png", (0, 0, 0.0134), (0, 0, 0.07), rough=0.12)
    n = o.data.materials[0].node_tree
    b = n.nodes["Principled BSDF"]
    n.links.new(next(x for x in n.nodes if x.type == "TEX_IMAGE").outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.8
    camera((0.0, -0.17, 0.43), (0.004, -0.018, 0.0), 50, 6)


def pegang_hairdryer():
    """Pengering rambut, corong ke kiri; gagang tepat di tengah gambar."""
    studio_light()
    shell = mat("badan", (0.82, 0.16, 0.22), 0.22, 0.02, 60, coat=0.8)
    dark = mat("hitam", (0.03, 0.03, 0.035), 0.4)
    chrome = mat("krom", (0.8, 0.8, 0.82), 0.15, metal=1)
    side = (0, -math.pi / 2, 0)
    body = lathe([(0, -0.082), (0.026, -0.08), (0.037, -0.066), (0.042, -0.03), (0.041, 0.01), (0.034, 0.06), (0.029, 0.085), (0.026, 0.088)], shell, (0, 0, 0.088))
    body.rotation_euler = side
    nozzle = lathe([(0.024, 0.08), (0.03, 0.082), (0.029, 0.11), (0.025, 0.135), (0.021, 0.135), (0.021, 0.09)], dark, (0, 0, 0.088))
    nozzle.rotation_euler = side
    cyl((-0.088, 0, 0.088), 0.031, 0.006, chrome, (0, math.pi / 2, 0), 0.002)
    for i in range(5):
        cyl((0.054 + i * 0.006, 0, 0.088), 0.0405 - i * 0.0016, 0.0022, dark, (0, math.pi / 2, 0))
    box((0.012, 0, -0.012), (0.033, 0.03, 0.135), shell, (0, 0.1, 0), 0.012)
    box((0.004, -0.016, 0.012), (0.013, 0.006, 0.03), dark, (0, 0.1, 0), 0.002)
    box((0.0045, -0.0195, 0.018), (0.009, 0.004, 0.01), chrome, (0, 0.1, 0), 0.0015)
    tube([(0.005, 0, -0.078), (0.003, 0, -0.1), (0.012, 0, -0.125), (0.035, 0, -0.15), (0.03, 0, -0.18)], 0.0042, dark)
    camera((0, -0.9, 0.03), (0, 0, 0), 85)


def pegang_pulpen():
    studio_light()
    pen((0, 0, 0), (0, 0.35, 0))
    camera((0, -0.9, 0), (0, 0, 0), 165)


def pegang_hp():
    studio_light()
    box((0, 0, 0), (0.075, 0.009, 0.16), mat("bodi", (0.03, 0.04, 0.06), 0.25, coat=1), bevel=0.004)
    box((-0.017, -0.0055, 0.053), (0.026, 0.004, 0.036), mat("modul", (0.02, 0.02, 0.025), 0.2, coat=1), bevel=0.002)
    for z in (0.062, 0.045):
        cyl((-0.017, -0.008, z), 0.0065, 0.003, mat("lensa", (0.02, 0.03, 0.07), 0.05, coat=1), (math.pi / 2, 0, 0), 0.0008)
    camera((0, -0.9, 0.02), (0, 0, 0), 120)


def pegang_sutil():
    studio_light()
    steel = mat("baja", (0.75, 0.75, 0.76), 0.25, 0.05, 60, metal=1)
    cyl((0, 0, -0.06), 0.008, 0.16, wood("gagang", (0.35, 0.18, 0.08)))
    cyl((0, 0, 0.05), 0.004, 0.1, steel)
    box((0, 0, 0.13), (0.065, 0.004, 0.07), steel, bevel=0.001)
    camera((0, -0.9, 0), (0, 0, 0), 85)


def lettering(text, loc, size, m, rot=(math.pi / 2, 0, 0), depth=0.004):
    cu = bpy.data.curves.new("tulisan", "FONT")
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y = text, size, depth, "CENTER", "CENTER"
    o = bpy.data.objects.new("tulisan", cu)
    o.location, o.rotation_euler = loc, rot
    scene.collection.objects.link(o)
    cu.materials.append(m)


def gang_malam():
    """Gang rumah malam hari: pagar, teras menyala, lampu jalan, papan nama jalan di kiri."""
    world((0.05, 0.08, 0.2), 0.75)
    box((0, 6, -0.05), (14, 22, 0.1), mat("aspal", (0.11, 0.11, 0.12), 0.75, 0.35, 45, vary=0.3), bevel=0)
    box((0, 1.25, 0.03), (14, 0.5, 0.16), mat("trotoar", (0.42, 0.4, 0.37), 0.9, 0.3, 12, vary=0.2))
    wall = mat("rumah", (0.75, 0.62, 0.42), 0.9, 0.15, 9, vary=0.12)
    box((0.6, 4.0, 1.7), (6.4, 0.15, 3.5), wall, bevel=0)
    door = wood("pintu", (0.34, 0.17, 0.08))
    box((-0.4, 3.9, 1.05), (0.95, 0.08, 2.1), door, bevel=0.01)
    window(1.35, 3.9, 1.5, 1.3, 1.1, wood("jendela", (0.3, 0.14, 0.06)), emit((1.0, 0.68, 0.32), 2.2))
    roof = mat("genting", (0.45, 0.16, 0.09), 0.8, 0.3, 20, vary=0.3)
    for i in range(24):
        cyl((-2.55 + i * 0.28, 3.35, 3.4), 0.15, 2.2, roof, (math.radians(68), 0, 0))
    bulb((-0.4, 3.3, 2.5), 70, (1, 0.7, 0.4), 0.06)
    iron = mat("pagar", (0.06, 0.2, 0.17), 0.45, metal=0.5)
    post = mat("tiang", (0.72, 0.68, 0.6), 0.9, 0.2, 14, vary=0.15)
    for x in (-3.4, -1.15, 0.45, 3.6):
        box((x, 1.7, 0.75), (0.26, 0.26, 1.5), post, bevel=0.015)
        box((x, 1.7, 1.54), (0.34, 0.34, 0.08), post, bevel=0.015)
    for a, b in ((-3.27, -1.28), (0.58, 3.47)):
        for z in (0.3, 1.2):
            box(((a + b) / 2, 1.7, z), (b - a, 0.04, 0.05), iron)
        n = int((b - a) / 0.14)
        for i in range(n):
            cyl((a + (i + 0.5) * (b - a) / n, 1.7, 0.75), 0.012, 1.15, iron)
    plant((2.6, 2.4, 0), 1.7, 10)
    plant((-2.6, 2.5, 0), 1.9, 11)
    pole = mat("tianglampu", (0.25, 0.27, 0.28), 0.5, metal=0.6)
    cyl((2.75, 1.05, 2.2), 0.045, 4.4, pole)
    tube([(2.75, 1.05, 4.3), (2.75, 1.05, 4.6), (2.35, 0.95, 4.65), (2.1, 0.9, 4.55)], 0.035, pole)
    bulb((2.0, 0.85, 4.35), 260, (1, 0.78, 0.48), 0.12)
    # papan nama jalan
    cyl((-1.55, 0.95, 1.3), 0.03, 2.6, pole)
    box((-1.55, 0.9, 2.42), (1.3, 0.03, 0.36), mat("papan", (0.02, 0.26, 0.13), 0.4, coat=0.3), bevel=0.008)
    white = mat("putih", (0.95, 0.95, 0.92), 0.5)
    for dz in (-0.155, 0.155):
        box((-1.55, 0.883, 2.42 + dz), (1.24, 0.004, 0.012), white, bevel=0)
    lettering("Jl. Melati", (-1.55, 0.88, 2.42), 0.235, white)
    light((-2.4, -2.6, 3.6), (-0.3, 1.2, 1.2), 210, 1.4, (0.75, 0.84, 1))
    camera((0, -4.6, 1.45), (0, 1.0, 1.42), 34)


def insert_jalan():
    """Papan nama jalan dari dekat."""
    gang_malam()
    light((-1.7, -0.9, 2.9), (-1.55, 0.9, 2.4), 26, 0.5, (1, 0.9, 0.75))
    camera((-1.62, -1.55, 1.98), (-1.55, 0.9, 2.3), 33, 2.8, (-1.55, 0.9, 2.42))


def jalan_kota():
    """Jalan kota malam, dilihat dari depan pengendara; dipakai kabur."""
    world((0.04, 0.06, 0.17), 0.8)
    box((0, 14, -0.05), (30, 44, 0.1), mat("aspal", (0.09, 0.09, 0.1), 0.35, 0.3, 45, vary=0.3), bevel=0)
    white = mat("marka", (0.85, 0.85, 0.8), 0.6)
    for i in range(9):
        box((0.0, 1 + i * 3.4, 0.003), (0.14, 1.6, 0.006), white, bevel=0)
    pole = mat("tiang", (0.2, 0.22, 0.24), 0.5, metal=0.6)
    glows = [emit(c, 5) for c in ((1, 0.55, 0.2), (0.25, 0.75, 1), (1, 0.3, 0.45), (0.5, 1, 0.55))]
    for side in (-1, 1):
        for i in range(8):
            y, h = 4 + i * 3.6, 3.2 + rnd.random() * 3.5
            c = [(0.4, 0.3, 0.3), (0.25, 0.35, 0.42), (0.45, 0.4, 0.3)][i % 3]
            box((side * 6.2, y, h / 2), (3.2, 3.4, h), mat("ruko", c, 0.9, 0.1, 8, vary=0.15), bevel=0.02)
            box((side * 4.52, y, 1.1), (0.05, 2.4, 1.7), emit((1, 0.74, 0.42), 1.5), bevel=0)
            box((side * 4.4, y, 2.35), (0.12, 2.5, 0.5), glows[(i + side) % 4], bevel=0.02)
            if i % 2:
                cyl((side * 3.3, y, 2.4), 0.04, 4.8, pole)
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, location=(side * 3.0, y, 4.8))
                done(bpy.context.object, emit((1, 0.78, 0.45), 14), True)
                bulb((side * 2.9, y, 4.5), 190, (1, 0.78, 0.45), 0.1)
    camera((0, -4.6, 1.6), (0, 6.0, 1.75), 34)


def kafe():
    """Kafe malam: meja panjang untuk delapan orang, semua kursinya kosong."""
    world((0.1, 0.09, 0.12), 0.5)
    box((0, 0.8, -0.05), (7, 7, 0.1), wood("lantai", (0.3, 0.17, 0.09), 0.4), bevel=0)
    brick = mat("bata", (0.42, 0.17, 0.11), 0.92, 0.4, 14, vary=0.4)
    box((0, 3.0, 2.4), (7.5, 0.1, 5.0), mat("nat", (0.32, 0.26, 0.22), 0.95), bevel=0)
    # satu objek untuk semua bata: membuatnya satu per satu sangat lambat
    v, f = [], []
    for j in range(44):
        for i in range(27):
            x, z, n = -3.6 + i * 0.275 + (j % 2) * 0.137, 0.05 + j * 0.1, len(v)
            v += [(x + a * 0.131, 2.94 + b * 0.025, z + c * 0.0435) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
            f += [tuple(n + k for k in q) for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    me = bpy.data.meshes.new("bata")
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new("bata", me)
    scene.collection.objects.link(o)
    done(o, brick, bevel=0.004)
    top = wood("meja", (0.48, 0.28, 0.13), 0.35)
    iron = mat("besi", (0.04, 0.04, 0.045), 0.45, metal=0.6)
    box((0.15, 1.75, 0.76), (3.0, 0.85, 0.07), top, bevel=0.012)
    for x in (-1.15, 1.45):
        for y in (1.42, 2.08):
            box((x, y, 0.36), (0.06, 0.06, 0.73), iron)
    seat = mat("dudukan", (0.85, 0.55, 0.16), 0.6, 0.1, 30)
    for i in range(4):
        x = -0.98 + i * 0.76
        for y, back in ((1.12, -1), (2.42, 1)):
            box((x, y, 0.46), (0.42, 0.4, 0.05), seat, bevel=0.02)
            for dx in (-0.17, 0.17):
                for dy in (-0.16, 0.16):
                    cyl((x + dx, y + dy, 0.22), 0.012, 0.45, iron)
                cyl((x + dx, y + back * 0.18, 0.68), 0.012, 0.44, iron)
            box((x, y + back * 0.185, 0.84), (0.42, 0.03, 0.2), seat, bevel=0.012)
        lathe([(0, 0), (0.03, 0), (0.036, 0.11), (0.033, 0.11), (0.028, 0.008), (0, 0.008)], mat("gelas", (0.75, 0.85, 0.88), 0.08, coat=1), (x, 1.6, 0.796))
    box((0.15, 1.62, 0.87), (0.32, 0.02, 0.15), mat("kartu", (0.95, 0.92, 0.82), 0.8), (-0.2, 0, 0), 0.003)
    lettering("RESERVASI\nRaka, 8 orang", (0.15, 1.598, 0.873), 0.034, mat("tinta", (0.08, 0.06, 0.05), 0.6), (math.pi / 2 - 0.2, 0, 0), 0.0004)
    for x in (-0.9, 0.15, 1.2):
        cyl((x, 1.75, 3.1), 0.006, 1.7, iron)
        lathe([(0.03, 0.17), (0.05, 0.15), (0.17, 0.0)], mat("kap", (0.05, 0.16, 0.13), 0.35, coat=0.4), (x, 1.75, 2.1), 0.006)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(x, 1.75, 2.13))
        done(bpy.context.object, emit((1, 0.72, 0.36), 12), True)
        bulb((x, 1.75, 2.02), 32, (1, 0.72, 0.4), 0.05)
    shelf = wood("rak", (0.34, 0.19, 0.09))
    for z in (1.75, 2.35):
        box((-2.0, 2.8, z), (1.3, 0.26, 0.04), shelf)
        for i in range(6):
            c = ((0.75, 0.5, 0.2), (0.2, 0.42, 0.36), (0.85, 0.82, 0.72))[(i + int(z)) % 3]
            cyl((-2.5 + i * 0.2, 2.78, z + 0.11), 0.05, 0.18, mat("stoples", c, 0.25, coat=0.6), bevel=0.01)
    box((2.1, 2.88, 2.1), (1.15, 0.04, 0.8), wood("bingkai", (0.3, 0.16, 0.08)), bevel=0.01)
    box((2.1, 2.855, 2.1), (1.05, 0.01, 0.7), mat("papan", (0.05, 0.07, 0.065), 0.9), bevel=0)
    chalk = mat("kapur", (0.85, 0.85, 0.8), 0.95)
    lettering("KOPI\nTEH\nROTI BAKAR", (2.1, 2.845, 2.1), 0.15, chalk)
    plant((-2.75, 1.6, 0), 1.7, 11)
    plant((2.9, 1.9, 0), 1.6, 10)
    light((-2.6, -2.8, 3.4), (0, 1.2, 1.0), 130, 1.6, (1, 0.84, 0.66))
    camera((0, -4.6, 1.45), (0, 1.0, 1.32), 38)


def insert_meja():
    """Meja kosong dan kartu reservasi dari dekat."""
    kafe()
    light((-0.5, 0.2, 2.0), (0.15, 1.62, 0.85), 14, 0.4, (1, 0.84, 0.62))
    camera((0.55, -0.35, 1.5), (0.17, 1.65, 0.8), 44, 2.4, (0.15, 1.6, 0.87))


def kamar_raka():
    """Kamar Raka: dinding merah bata muda, rak buku, gitar, kipas, tempat tidur di kiri."""
    world((0.08, 0.07, 0.14), 0.5)
    box((0, 0.6, -0.05), (6, 5, 0.1), wood("lantai", (0.36, 0.22, 0.12), 0.4), bevel=0)
    box((0, 1.55, 2.4), (6, 0.1, 5.0), mat("tembok", (0.66, 0.42, 0.4), 0.9, 0.12, 9, vary=0.1), bevel=0)
    box((-1.2, 0.95, 0.2), (1.7, 1.05, 0.4), wood("dipan", (0.25, 0.14, 0.08)), bevel=0.02)
    box((-1.2, 0.93, 0.48), (1.66, 1.0, 0.18), mat("seprai", (0.2, 0.42, 0.36), 0.95, 0.5, 16, vary=0.25), bevel=0.07)
    box((-1.65, 1.15, 0.65), (0.6, 0.42, 0.17), mat("bantal", (0.9, 0.84, 0.7), 0.95, 0.25, 14), (0, 0, -0.12), 0.075)
    shelf = wood("rak", (0.4, 0.23, 0.12))
    for z in (1.55, 2.05):
        box((1.15, 1.38, z), (1.25, 0.26, 0.035), shelf)
        x = 0.6
        while x < 1.65:
            w, h = 0.03 + rnd.random() * 0.035, 0.22 + rnd.random() * 0.12
            box((x, 1.36, z + 0.02 + h / 2), (w, 0.18, h), mat("buku", rnd.choice(((0.7, 0.2, 0.15), (0.15, 0.3, 0.5), (0.85, 0.7, 0.3), (0.2, 0.42, 0.3), (0.85, 0.82, 0.75))), 0.7), bevel=0.002)
            x += w + 0.004
    g = wood("gitar", (0.62, 0.34, 0.12))
    for z, r in ((0.34, 0.21), (0.64, 0.16)):
        o = cyl((1.55, 1.3, z), r, 0.1, g, (math.pi / 2 - 0.1, 0, 0), 0.01)
    cyl((1.55, 1.235, 0.5), 0.05, 0.02, mat("lubang", (0.03, 0.02, 0.02), 0.8), (math.pi / 2 - 0.1, 0, 0))
    box((1.55, 1.36, 1.05), (0.05, 0.03, 0.62), wood("leher", (0.2, 0.1, 0.05)), (-0.1, 0, 0), 0.004)
    box((-1.1, 1.49, 1.95), (0.8, 0.02, 1.0), mat("poster", (0.9, 0.72, 0.25), 0.6), bevel=0.002)
    cyl((-1.1, 1.478, 2.02), 0.26, 0.008, mat("bulat", (0.12, 0.25, 0.4), 0.6), (math.pi / 2, 0, 0))
    bulb((0.1, 0.1, 2.75), 85, (1, 0.82, 0.6), 0.15)
    light((-2.6, -2.8, 3.2), (0, 0.8, 0.9), 95, 1.6, (1, 0.86, 0.72))
    camera((0, -4.6, 1.45), (0, 1.0, 1.32), 38)


def lapis_motor():
    """Bagian depan skuter tanpa merek, latar transparan; pengendara digambar di belakangnya."""
    studio_light()
    paint = mat("cat", (0.004, 0.13, 0.17), 0.2, coat=1)
    cream = mat("krem", (0.88, 0.82, 0.66), 0.3, coat=0.6)
    dark = mat("karet", (0.03, 0.03, 0.035), 0.6)
    chrome = mat("krom", (0.8, 0.8, 0.82), 0.12, metal=1)
    wheel = lathe([(0.0, -0.05), (0.13, -0.05), (0.205, -0.055), (0.23, -0.03), (0.23, 0.03), (0.205, 0.055), (0.13, 0.05), (0, 0.05)], dark, (0, 0.02, 0.22))
    wheel.rotation_euler = (0, math.pi / 2, 0)
    box((0, 0.0, 0.4), (0.17, 0.42, 0.11), paint, bevel=0.05)
    box((0, 0.1, 0.68), (0.42, 0.13, 0.56), paint, (-0.14, 0, 0), 0.062)
    box((0, 0.03, 0.62), (0.11, 0.04, 0.42), cream, (-0.14, 0, 0), 0.018)
    box((0, 0.13, 1.0), (0.3, 0.17, 0.17), paint, bevel=0.06)
    lamp = lathe([(0, 0), (0.05, 0.003), (0.08, 0.014), (0.088, 0.03)], emit((1, 0.93, 0.74), 2.4), (0, 0.03, 1.0))
    lamp.rotation_euler = (-math.pi / 2, 0, 0)
    ring = [(0.092 * math.cos(i * math.pi / 12), 0.045, 1.0 + 0.092 * math.sin(i * math.pi / 12)) for i in range(24)]
    tube(ring, 0.009, chrome, True)
    for s in (-1, 1):
        tube([(s * 0.1, 0.14, 1.04), (s * 0.2, 0.15, 1.07), (s * 0.28, 0.17, 1.075), (s * 0.33, 0.19, 1.07)], 0.013, chrome)
        cyl((s * 0.365, 0.2, 1.068), 0.021, 0.13, dark, (0, math.pi / 2, s * 0.25), 0.004)
        tube([(s * 0.26, 0.15, 1.09), (s * 0.3, 0.13, 1.2), (s * 0.35, 0.12, 1.3)], 0.006, chrome)
        o = cyl((s * 0.375, 0.115, 1.35), 0.06, 0.014, dark, (math.pi / 2, 0, 0), 0.005)
        o.scale = (1.25, 0.85, 1)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.034, location=(s * 0.18, 0.05, 0.86))
        done(bpy.context.object, emit((1, 0.2, 0.0), 0.3), True)
    light((0.8, -1.4, 2.0), (0, 0, 0.8), 14, 0.6, (1, 0.8, 0.55))
    light((-1.2, -0.8, 1.6), (0, 0, 0.8), 9, 0.6, (0.6, 0.75, 1))
    camera((0, -3.4, 1.0), (0, 0, 0.72), 85)


def sheet(w, h, z, m, folds, edge=0.0, n=170, mound=None):
    """Kain rebah dilihat dari atas; folds = [(arah, rapat, tinggi, geser)]; mound = gundukan (x, y, lebar, panjang, tinggi)."""
    v, f = [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = (i / n - 0.5) * w, (j / n - 0.5) * h
            k = sum(a * (0.5 + 0.5 * math.sin((x * math.cos(d) + y * math.sin(d)) * r + s + 1.3 * math.sin(x * 3.1 + y * 2.3 + s))) ** 3 for d, r, a, s in folds)
            if mound:
                q = ((x - mound[0]) / mound[2]) ** 2 + ((y - mound[1]) / mound[3]) ** 2
                k = k * min(1, 0.35 + q * 0.6) + mound[4] * max(0.0, 1 - q * 0.8) ** 0.7
            v.append((x, y + edge * math.sin(x * 9 + 1), z + k))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            f.append((a, a + 1, a + n + 2, a + n + 1))
    me = bpy.data.meshes.new("kain")
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new("kain", me)
    scene.collection.objects.link(o)
    o.modifiers.new("s", "SOLIDIFY").thickness = 0.012
    return done(o, m, True)


def kasur_atas():
    """Kasur dan bantal dilihat lurus dari atas; tokoh digambar rebah di atasnya."""
    world((0.6, 0.65, 0.8), 0.3)
    sheet(2.4, 3.2, 0, mat("seprai", (0.42, 0.5, 0.58), 0.95, 0.12, 60), [(0.3, 11, 0.045, 0), (1.9, 9, 0.04, 2), (2.6, 17, 0.02, 4)])
    # bantal: menggembung di tengah, sudutnya lancip, kainnya berkerut ke tepi
    n, v, f = 120, [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = i / n * 2 - 1, j / n * 2 - 1
            up = max(0.0, (1 - x ** 4) * (1 - y ** 4)) ** 0.55
            a = math.atan2(y, x)
            pull = 0.05 * (1 - abs(y)) * abs(x) ** 6, 0.07 * (1 - abs(x)) * abs(y) ** 6
            v.append(((x - math.copysign(pull[0], x)) * 0.47, 0.47 + (y - math.copysign(pull[1], y)) * 0.32, 0.03 + 0.15 * up + 0.012 * math.sin(a * 17 + 2 * math.sin(a * 3)) * up * max(abs(x), abs(y)) ** 2))
    for j in range(n):
        for i in range(n):
            q = j * (n + 1) + i
            f.append((q, q + 1, q + n + 2, q + n + 1))
    me = bpy.data.meshes.new("bantal")
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new("bantal", me)
    o.rotation_euler = (0, 0, 0.03)
    scene.collection.objects.link(o)
    done(o, mat("bantal", (0.86, 0.84, 0.78), 0.95, 0.1, 30), True)
    light((-1.7, 1.2, 0.9), (0, 0.1, 0), 42, 0.4, (1, 0.9, 0.78))
    light((1.4, -0.6, 1.8), (0, 0, 0), 14, 1.0, (0.7, 0.8, 1))
    camera((0, -0.001, 3.2), (0, 0, 0), 62)


def lapis_selimut():
    """Selimut tebal dari atas, penuh sampai tepi bawah; tepi atasnya terlipat."""
    studio_light()
    sheet(1.5, 1.2, 0, mat("selimut", (0.5, 0.17, 0.13), 0.98, 0.35, 45, vary=0.15), [(0.25, 8, 0.05, 1), (2.8, 9, 0.045, 3), (1.5, 6, 0.03, 0)], 0.008, mound=(0, 0.1, 0.4, 0.3, 0.3))
    fold = sheet(1.5, 0.15, 0.13, mat("lipatan", (0.85, 0.72, 0.52), 0.98, 0.3, 45, vary=0.08), [(0.2, 11, 0.022, 1), (2.7, 12, 0.02, 2)], 0.008)
    fold.location.y = 0.46
    light((-1.2, 1.0, 1.0), (0, 0.2, 0), 26, 0.5, (1, 0.9, 0.8))
    camera((0, 0.0, 2.6), (0, 0.001, 0), 72)


def dapur_kos():
    """Dapur kos sempit tengah malam: satu lampu gantung hangat, kompor satu tungku, kulkas kecil."""
    world((0.05, 0.07, 0.16), 0.5)
    tiles(4.8, 4.0, 0.4, mat("lantai", (0.45, 0.42, 0.38), 0.3, 0.05, 12, vary=0.15), mat("nat", (0.2, 0.18, 0.17), 0.9), y0=0.2)
    box((0, 1.55, 2.4), (6, 0.1, 5.0), mat("tembok", (0.62, 0.55, 0.4), 0.9, 0.2, 8, vary=0.18), bevel=0)
    # keramik dinding satu objek
    v, f = [], []
    for j in range(5):
        for i in range(24):
            x, z, n = -2.4 + i * 0.2, 0.98 + j * 0.2, len(v)
            v += [(x + a * 0.097, 1.485 + b * 0.012, z + c * 0.097) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
            f += [tuple(n + k for k in q) for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    me = bpy.data.meshes.new("ubin")
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new("ubin", me)
    scene.collection.objects.link(o)
    done(o, mat("ubin", (0.72, 0.78, 0.72), 0.18, 0.03, 10, vary=0.1, coat=0.6), bevel=0.006)
    box((0.35, 1.2, 0.84), (3.2, 0.66, 0.07), mat("meja", (0.3, 0.3, 0.31), 0.3, 0.05, 60, vary=0.3))
    for x in (-0.75, 0.0, 0.75, 1.5):
        box((x, 0.93, 0.4), (0.72, 0.03, 0.76), wood("pintu", (0.36, 0.2, 0.1)), bevel=0.012)
    box((0.35, 1.2, 0.4), (3.2, 0.5, 0.8), wood("lemari", (0.3, 0.17, 0.09)))
    # kulkas kecil di kiri
    ice = mat("kulkas", (0.72, 0.2, 0.16), 0.25, coat=0.8)
    box((-1.7, 1.15, 0.85), (0.72, 0.62, 1.7), ice, bevel=0.05)
    box((-1.7, 0.835, 1.22), (0.7, 0.03, 0.02), mat("celah", (0.05, 0.02, 0.02), 0.8), bevel=0)
    steel = mat("baja", (0.75, 0.75, 0.76), 0.22, 0.04, 40, metal=1)
    for z in (1.38, 0.98):
        box((-1.42, 0.8, z), (0.025, 0.04, 0.22), steel, bevel=0.01)
    # kompor, wajan, lampu, rak
    box((1.15, 1.16, 0.92), (0.46, 0.4, 0.09), steel, bevel=0.012)
    cyl((1.15, 1.16, 0.98), 0.09, 0.03, mat("tungku", (0.03, 0.03, 0.03), 0.5))
    iron = mat("wajan", (0.05, 0.05, 0.05), 0.35, metal=0.8)
    lathe([(0, 0), (0.09, 0.0), (0.17, 0.07), (0.19, 0.09)], iron, (1.15, 1.16, 1.0), 0.006)
    tube([(1.33, 1.14, 1.08), (1.45, 1.1, 1.12), (1.6, 1.05, 1.13)], 0.014, iron)
    box((0.75, 1.4, 2.08), (1.7, 0.24, 0.04), wood("rak", (0.4, 0.23, 0.12)))
    for i, x in enumerate((0.1, 0.4, 0.72, 1.05, 1.36)):
        lathe([(0, 0), (0.06, 0), (0.07, 0.02), (0.07, 0.17), (0, 0.17)], mat("toples", ((0.75, 0.3, 0.12), (0.85, 0.7, 0.3), (0.3, 0.5, 0.4), (0.8, 0.8, 0.76), (0.55, 0.2, 0.2))[i], 0.25, coat=0.8), (x, 1.38, 2.1))
        cyl((x, 1.38, 2.285), 0.06, 0.03, steel, bevel=0.005)
    window(-0.75, 1.5, 2.25, 0.8, 0.7, wood("jendela", (0.22, 0.1, 0.05)), emit((0.04, 0.07, 0.22), 0.7), bars=False)
    cyl((0.0, 0.75, 3.05), 0.006, 1.1, iron)
    lathe([(0.03, 0.2), (0.06, 0.18), (0.21, 0.0)], mat("kap", (0.12, 0.28, 0.24), 0.35, coat=0.6), (0, 0.75, 2.42), 0.006)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(0, 0.75, 2.46))
    done(bpy.context.object, emit((1, 0.75, 0.4), 14), True)
    bulb((0, 0.7, 2.3), 75, (1, 0.72, 0.42), 0.1)
    light((-2.2, -2.6, 2.6), (0, 1, 1), 26, 1.4, (0.55, 0.68, 1))
    camera((0, -4.6, 1.45), (0, 1.0, 1.32), 38)


def lapis_meja_mi():
    """Meja makan di depan tokoh dengan sepiring mi goreng dan dua telur; latar transparan."""
    studio_light()
    box((0, 0.02, -0.03), (1.6, 0.66, 0.05), wood("meja", (0.36, 0.19, 0.09), 0.35), bevel=0.008)
    box((0, -0.3, -0.4), (1.6, 0.03, 0.72), wood("sisi", (0.26, 0.13, 0.06), 0.5), bevel=0.004)
    noodles((0, -0.06, 0), plate=True, eggs=((-0.043, -0.02), (0.045, -0.024)))
    glass = lathe([(0, 0), (0.03, 0), (0.037, 0.1), (0.037, 0.12)], mat("gelas", (0.55, 0.75, 0.8), 0.08, coat=1), (0.27, 0.04, 0), 0.003)
    lathe([(0, 0), (0.024, 0), (0.026, 0.1), (0.012, 0.125), (0.012, 0.14), (0, 0.14)], mat("botol", (0.55, 0.05, 0.03), 0.2, coat=1), (-0.29, 0.1, 0))
    cyl((-0.29, 0.1, 0.15), 0.014, 0.025, mat("tutup", (0.1, 0.35, 0.15), 0.4))
    light((0.0, 0.3, 0.95), (0, -0.05, 0), 12, 0.25, (1, 0.72, 0.42))
    camera((0, -1.12, 0.78), (0, -0.05, -0.085), 66)


def pegang_garpu():
    """Garpu dengan mi melilit; gagang di tengah gambar."""
    studio_light()
    metal = mat("garpu", (0.8, 0.8, 0.82), 0.18, metal=1)
    tube([(0, 0, -0.13), (0, 0, 0.0), (0, 0, 0.08), (0, 0, 0.11)], 0.0045, metal)
    box((0, 0, 0.125), (0.045, 0.008, 0.03), metal, bevel=0.004)
    for i in range(4):
        tube([(-0.018 + i * 0.012, 0, 0.135), (-0.018 + i * 0.012, 0, 0.165), (-0.018 + i * 0.012, 0, 0.19)], 0.0028, metal)
    ms = [mat(f"mi{i}", c, 0.28, coat=0.5) for i, c in enumerate(((0.72, 0.38, 0.09), (0.8, 0.48, 0.14), (0.62, 0.3, 0.06)))]
    for i in range(34):
        z, w = 0.15 + rnd.uniform(-0.028, 0.03), 0.04 * rnd.uniform(0.75, 1.1)
        tube([(w * math.cos(a), 0.03 * math.sin(a), z + 0.008 * math.sin(a * 2 + i)) for a in [k * 0.785 for k in range(8)]], 0.0042, ms[i % 3], True)
    for i in range(7):
        x = -0.035 + i * 0.012
        d = rnd.uniform(0.05, 0.1)
        tube([(x, -0.02, 0.14), (x + 0.008, -0.026, 0.14 - d * 0.5), (x - 0.004, -0.022, 0.14 - d)], 0.0042, ms[i % 3])
    camera((0, -1.3, 0.0), (0, 0, 0.0), 95)


SCENES = {f.__name__: f for f in (kasur_atas, lapis_selimut, dapur_kos, lapis_meja_mi, pegang_garpu, teras, kamar, kamar_kos, kamar_raka, gang_malam, insert_jalan, jalan_kota, kafe, insert_meja, lapis_motor, dapur, insert_telepon, pegang_hairdryer, insert_mi, insert_obat, insert_buku, insert_chat, insert_kontrol, insert_mentah, pegang_buku, pegang_pulpen, pegang_hp, pegang_sutil)}
ANGLE = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0
teras(ANGLE) if NAME == "teras" else SCENES[NAME]()
held = NAME.startswith(("pegang_", "lapis_"))
r = scene.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y = (1000, 1000) if NAME.startswith("lapis_") else (700, 700) if held else (1188, 2112)
r.resolution_percentage = int(sys.argv[5]) if len(sys.argv) > 5 else 100
if len(sys.argv) > 7:  # potongan pintu saja: xmin,xmax,ymin,ymax (0..1, dari bawah)
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = map(float, sys.argv[7].split(","))
c = scene.cycles
c.device, c.samples, c.use_denoising, c.denoiser, c.max_bounces = "CPU", SAMPLES, True, "OPENIMAGEDENOISE", 6
c.use_adaptive_sampling, c.adaptive_threshold = True, 0.03
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGBA" if held else "RGB"
r.filepath = OUT
bpy.ops.render.render(write_still=True)
print("SELESAI", NAME)
