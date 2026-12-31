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
    box((-0.95, 1.455, 2.165), (1.04, 0.1, 0.09), wood("kusen", (0.2, 0.09, 0.04)))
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


def noodles(loc=(0, 0, 0)):
    s = loc
    lathe([(0, 0), (0.045, 0), (0.05, 0.012), (0.1, 0.06), (0.112, 0.085)], mat("mangkuk", (0.88, 0.87, 0.82), 0.12, coat=1), s, 0.005)
    ms = [mat(f"mi{i}", c, 0.28, coat=0.5) for i, c in enumerate(((0.72, 0.38, 0.09), (0.8, 0.48, 0.14), (0.62, 0.3, 0.06)))]
    for i in range(150):
        a, r = rnd.random() * 6.28, rnd.random() ** 0.5 * 0.075
        x, y, pts = math.cos(a) * r, math.sin(a) * r, []
        d = rnd.random() * 6.28
        for k in range(9):
            q = math.hypot(x, y)
            if q > 0.088:
                x, y = x * 0.088 / q, y * 0.088 / q
            pts.append((s[0] + x, s[1] + y, s[2] + 0.07 + 0.022 * (1 - (q / 0.1) ** 2) + rnd.random() * 0.016))
            d += rnd.uniform(-0.9, 0.9)
            x, y = x + math.cos(d) * 0.016, y + math.sin(d) * 0.016
        tube(pts, 0.0021, ms[i % 3])
    egg = lathe([(0, 0.012), (0.018, 0.01), (0.034, 0.006), (0.044, 0.002), (0.047, 0)], mat("putih", (0.92, 0.9, 0.84), 0.3, 0.2, 60, coat=0.4), (s[0] + 0.022, s[1] - 0.012, s[2] + 0.104))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.018, location=(s[0] + 0.02, s[1] - 0.014, s[2] + 0.112))
    bpy.context.object.scale = (1, 1, 0.55)
    done(bpy.context.object, mat("kuning", (0.95, 0.42, 0.03), 0.18, coat=1), True)
    for i in range(16):
        a, r = rnd.random() * 6.28, rnd.random() * 0.075
        box((s[0] + math.cos(a) * r, s[1] + math.sin(a) * r, s[2] + 0.108), (0.008, 0.004, 0.0025), mat("bawang", (0.15, 0.42, 0.08), 0.4), (rnd.random(), rnd.random(), a), 0.0008)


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
    tube([(0.0, 0.11, 0.007), (0.01, 0.113, 0.007)], 0.0045, tip)
    tube([(-0.128, 0.0727, 0.007), (-0.112, 0.0775, 0.007)], 0.0072, mat("tombol", (0.1, 0.4, 0.65), 0.3, coat=0.6))
    textured(0.036, 0.0105, "suhu.png", (-0.066, 0.0895, 0.0138), (0.25, 0, 0.26), rough=0.3)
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
    """Rahasia Mama di meja dapur: kartu kontrol, kantong obat, strip obat."""
    table()
    textured(0.15, 0.2, "kontrol.png", (-0.035, -0.02, 0.003), (0, 0, 0.12), rough=0.7, curl=0.004)
    textured(0.12, 0.15, "kantong.png", (0.085, 0.075, 0.008), (0, 0, -0.28), 0.006, 0.0004, 0.45)
    foil = mat("foil", (0.82, 0.82, 0.84), 0.28, 0.35, 90, metal=0.9)
    box((0.098, -0.1, 0.004), (0.11, 0.045, 0.003), foil, (0, 0, -0.5), 0.001)
    c, sn = math.cos(-0.5), math.sin(-0.5)
    for i in range(5):
        for j in range(2):
            m = mat("pil", (0.9, 0.55, 0.5), 0.25, coat=1)
            x, y = (i - 2) * 0.02, (j - 0.5) * 0.02
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.007, location=(0.098 + x * c - y * sn, -0.1 + x * sn + y * c, 0.0055))
            bpy.context.object.scale = (1, 1, 0.55)
            done(bpy.context.object, m, True)
    camera((0.0, -0.49, 0.53), (0.002, -0.005, 0.0), 50, 4, (-0.03, -0.02, 0.01))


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


def ball(loc, s, m, rot=(0, 0, 0), bump=0.0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = s
    if bump:
        tx = bpy.data.textures.new("n", "CLOUDS")
        tx.noise_scale = 0.6
        mod = o.modifiers.new("d", "DISPLACE")
        mod.texture, mod.strength = tx, bump
    return done(o, m, True)


def bowl(s, color, r=0.112):
    k = r / 0.112
    lathe([(0, 0), (0.045 * k, 0), (0.05 * k, 0.01), (0.092 * k, 0.045), (r, 0.082)], mat("mangkuk", color, 0.12, coat=1), s, 0.005)


def scatter(n, r, seed):
    g = random.Random(seed)
    for _ in range(n):
        a, d = g.random() * 6.28, g.random() ** 0.5 * r
        yield math.cos(a) * d, math.sin(a) * d, g.random() * 6.28, g


def sop(s=(0, 0, 0)):
    """Sop ayam: kuah bening, wortel, kentang, ayam, daun bawang."""
    bowl(s, (0.88, 0.88, 0.84))
    cyl((s[0], s[1], s[2] + 0.066), 0.1, 0.002, mat("kuah", (0.72, 0.46, 0.13), 0.05, coat=1))
    wortel, kentang, ayam, daun = mat("wortel", (0.9, 0.3, 0.03), 0.3, coat=0.6), mat("kentang", (0.85, 0.66, 0.28), 0.45, coat=0.4), mat("ayam", (0.74, 0.5, 0.28), 0.5, 0.5, 60, vary=0.25, coat=0.3), mat("daun", (0.12, 0.4, 0.07), 0.4)
    for x, y, a, g in scatter(9, 0.078, 3):
        cyl((s[0] + x, s[1] + y, s[2] + 0.069), 0.014, 0.007, wortel, (g.uniform(-0.4, 0.4), g.uniform(-0.4, 0.4), a), 0.001)
    for x, y, a, g in scatter(7, 0.075, 8):
        box((s[0] + x, s[1] + y, s[2] + 0.068), (0.024, 0.02, 0.018), kentang, (g.random(), g.random(), a), 0.003)
    for x, y, a in ((-0.02, 0.012, 0.4), (0.034, -0.018, 2.0)):
        ball((s[0] + x, s[1] + y, s[2] + 0.072), (0.03, 0.02, 0.014), ayam, (0, 0, a), 0.12)
    for x, y, a, g in scatter(26, 0.088, 5):
        box((s[0] + x, s[1] + y, s[2] + 0.073), (0.008, 0.004, 0.002), daun, (g.random() * 0.5, g.random() * 0.5, a), 0.0006)


def rendang(s=(0, 0, 0)):
    lathe([(0, 0), (0.06, 0), (0.066, 0.006), (0.115, 0.022), (0.118, 0.024)], mat("piring", (0.86, 0.88, 0.86), 0.12, coat=1), s, 0.004)
    daging = mat("rendang", (0.16, 0.05, 0.018), 0.45, 0.9, 45, vary=0.5, coat=0.5)
    cyl((s[0], s[1], s[2] + 0.014), 0.075, 0.006, mat("bumbu", (0.2, 0.07, 0.02), 0.4, 1, 50, vary=0.5, coat=0.6), bevel=0.003)
    for x, y, a, g in scatter(13, 0.052, 12):
        ball((s[0] + x, s[1] + y, s[2] + 0.027 + g.random() * 0.018), (0.027, 0.019, 0.015), daging, (g.random(), g.random(), a), 0.28)
    for i in range(3):
        tube([(s[0] - 0.03 + i * 0.03, s[1] - 0.03, s[2] + 0.05), (s[0] - 0.01 + i * 0.025, s[1], s[2] + 0.056), (s[0] + i * 0.02, s[1] + 0.03, s[2] + 0.048)], 0.003, mat("cabai", (0.7, 0.03, 0.02), 0.25, coat=0.8))


def bubur(s=(0, 0, 0)):
    bowl(s, (0.55, 0.72, 0.74), 0.104)
    ball((s[0], s[1], s[2] + 0.062), (0.09, 0.09, 0.012), mat("bubur", (0.88, 0.85, 0.76), 0.35, 0.5, 30, coat=0.4), (0, 0, 0), 0.05)
    for x, y, a, g in scatter(34, 0.03, 6):
        tube([(s[0] + x - 0.026, s[1] + y, s[2] + 0.077), (s[0] + x - 0.02, s[1] + y + 0.006, s[2] + 0.08), (s[0] + x - 0.01, s[1] + y + 0.01, s[2] + 0.077)], 0.0016, mat("suwir", (0.75, 0.5, 0.26), 0.5))
    for x, y, a, g in scatter(26, 0.028, 9):
        box((s[0] + x + 0.034, s[1] + y, s[2] + 0.077), (0.007, 0.004, 0.002), mat("daun", (0.12, 0.42, 0.07), 0.4), (0, 0, a), 0.0006)
    for x, y, a, g in scatter(18, 0.02, 10):
        ball((s[0] + x + 0.004, s[1] + y - 0.045, s[2] + 0.077), (0.005, 0.005, 0.004), mat("kacang", (0.68, 0.4, 0.14), 0.4))


def panci(s=(0, 0, 0), lid=True):
    alu = mat("alumunium", (0.72, 0.73, 0.75), 0.3, 0.08, 90, metal=1)
    hitam = mat("pegangan", (0.03, 0.03, 0.03), 0.4)
    lathe([(0, 0), (0.108, 0), (0.115, 0.006), (0.117, 0.115), (0.123, 0.118)], alu, s, 0.003)
    for d in (-1, 1):
        tube([(s[0] + d * 0.115, s[1] - 0.03, s[2] + 0.088), (s[0] + d * 0.15, s[1] - 0.026, s[2] + 0.092), (s[0] + d * 0.15, s[1] + 0.026, s[2] + 0.092), (s[0] + d * 0.115, s[1] + 0.03, s[2] + 0.088)], 0.007, hitam)
    if lid:
        lathe([(0.123, 0.12), (0.115, 0.125), (0.07, 0.142), (0.0, 0.15)], alu, s, 0.002)
        cyl((s[0], s[1], s[2] + 0.158), 0.008, 0.016, hitam)
        cyl((s[0], s[1], s[2] + 0.17), 0.02, 0.012, hitam, bevel=0.004)


def insert_sop():
    table()
    sop((0, 0, 0))
    spoon()
    camera((0.0, -0.5, 0.42), (0.0, 0.0, 0.035), 44, 4, (0, -0.03, 0.07))


def insert_rendang():
    table()
    rendang((0, 0, 0))
    camera((0.0, -0.5, 0.42), (0.0, 0.0, 0.035), 44, 4, (0, -0.03, 0.04))


def insert_bubur():
    table()
    bubur((0, 0, 0))
    spoon()
    camera((0.0, -0.5, 0.42), (0.0, 0.0, 0.035), 45, 4, (0, -0.03, 0.07))


def spoon():
    metal = mat("sendok", (0.8, 0.8, 0.8), 0.18, metal=1)
    tube([(0.16, -0.13, 0.004), (0.158, -0.05, 0.007), (0.155, 0.02, 0.005)], 0.0035, metal)
    ball((0.154, 0.045, 0.007), (0.017, 0.026, 0.005), metal)


def phone(image, loc=(0, 0), rot=0.07):
    box((loc[0], loc[1], 0.0055), (0.112, 0.226, 0.011), mat("bodi", (0.02, 0.02, 0.025), 0.2, coat=1), (0, 0, rot), 0.005)
    o = textured(0.104, 0.218, image, (loc[0], loc[1], 0.0114), (0, 0, rot), rough=0.12)
    n = o.data.materials[0].node_tree
    b = n.nodes["Principled BSDF"]
    n.links.new(next(x for x in n.nodes if x.type == "TEX_IMAGE").outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.75


def insert_ketik():
    """HP Mama: pesan sudah diketik, belum dikirim."""
    table()
    phone("ketik.png")
    camera((0.0, -0.17, 0.43), (0.004, -0.018, 0.0), 50, 6)


def insert_panggilan():
    """HP Bu Lastri menyala di meja."""
    table()
    phone("panggilan.png", (-0.01, -0.03), -0.06)
    camera((0.0, -0.24, 0.43), (0.004, -0.008, 0.0), 46, 5, (-0.01, -0.03, 0.01))


def pegang_sop():
    studio_light()
    sop((0, 0, -0.04))
    camera((0, -0.85, 0.3), (0, 0, 0), 95)


def pegang_rendang():
    studio_light()
    rendang((0, 0, -0.02))
    camera((0, -0.85, 0.3), (0, 0, 0), 95)


def pegang_tumpuk():
    """Tumpukan makanan di nampan."""
    studio_light()
    box((0, 0, -0.085), (0.34, 0.2, 0.012), wood("nampan", (0.42, 0.22, 0.09)), bevel=0.004)
    sop((-0.06, 0.02, -0.078))
    rendang((0.075, -0.01, -0.076))
    box((0.0, 0.02, 0.012), (0.24, 0.13, 0.006), wood("nampan2", (0.36, 0.19, 0.08)), bevel=0.002)
    bubur((0.0, 0.02, 0.015))
    camera((0, -0.9, 0.26), (0, 0, 0), 78)


def pegang_panci():
    studio_light()
    panci((0, 0, -0.08))
    camera((0, -0.9, 0.16), (0, 0, 0), 90)


def paha(loc, rot, i=0):
    """Paha ayam goreng."""
    kulit = mat(f"kulit{i}", ((0.85, 0.42, 0.10), (0.78, 0.36, 0.08), (0.9, 0.48, 0.13))[i % 3], 0.5, 1, 55, vary=0.45, coat=0.35)
    tulang = mat("tulang", (0.86, 0.78, 0.62), 0.45)
    grup = [ball((0, 0, 0), (0.03, 0.026, 0.026), kulit, bump=0.16), ball((0.024, 0, 0), (0.026, 0.017, 0.017), kulit, bump=0.14), ball((0.078, 0.004, 0), (0.007, 0.006, 0.006), tulang), ball((0.078, -0.004, 0), (0.007, 0.006, 0.006), tulang), cyl((0.058, 0, 0), 0.0055, 0.04, tulang, (0, math.pi / 2, 0))]
    m = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")
    bpy.context.view_layer.update()
    for o in grup:
        o.matrix_world = m @ o.matrix_world


def ayam(n, s=(0, 0, 0)):
    """Sop dengan n paha ayam yang makin menumpuk."""
    sop(s)
    tempat = [(-0.03, -0.025, 0.09, 0.3, 0.2), (0.03, 0.02, 0.092, -0.3, 2.6), (0.035, -0.04, 0.095, 0.0, -0.6), (-0.045, 0.035, 0.1, -0.2, 1.7), (0.0, -0.01, 0.13, -0.5, -1.2), (0.03, 0.02, 0.137, -0.3, 0.9), (-0.035, 0.015, 0.14, -0.35, 3.0), (0.0, 0.0, 0.176, -0.7, 0.4)]
    for i, (x, y, z, b, c) in enumerate(tempat[:n]):
        paha((s[0] + x, s[1] + y, s[2] + z), (i * 0.7, b, c), i)


def insert_ayam1():
    table()
    ayam(2)
    camera((0.0, -0.56, 0.44), (0.0, 0.0, 0.045), 48, 4, (0, -0.03, 0.09))


def insert_ayam2():
    table()
    ayam(8)
    camera((0.0, -0.56, 0.52), (0.0, 0.0, 0.07), 46, 5, (0, -0.03, 0.12))


def pegang_ayam():
    studio_light()
    ayam(8, (0, 0, -0.08))
    camera((0, -0.85, 0.28), (0, 0, 0), 85)


def pegang_bubur():
    studio_light()
    bubur((0, 0, -0.04))
    camera((0, -0.85, 0.3), (0, 0, 0), 95)


def insert_chat2():
    """HP Tevin: ia akhirnya bertanya balik."""
    table()
    phone("chat2.png")
    camera((0.0, -0.17, 0.43), (0.004, -0.018, 0.0), 50, 6)


def pegang_ayam1():
    studio_light()
    ayam(2, (0, 0, -0.05))
    camera((0, -0.85, 0.3), (0, 0, 0), 90)


def pegang_pancibuka():
    """Panci terbuka, paha ayam menyembul."""
    studio_light()
    panci((0, 0, -0.08), lid=False)
    cyl((0, 0, 0.01), 0.112, 0.002, mat("kuah2", (0.72, 0.46, 0.13), 0.05, coat=1))
    for i, (x, y, b, c) in enumerate(((-0.05, 0.02, -0.5, 2.6), (0.05, 0.03, -0.6, 0.5), (0.0, -0.03, -0.4, 1.4), (0.0, 0.05, -0.9, 2.0))):
        paha((x, y, 0.035), (i, b, c), i)
    camera((0, -0.9, 0.16), (0, 0, 0), 90)


# ---------- EP.03: puskesmas ----------
def orang(x, y, seated=True, hands=None, s=1.0, head="polos", face=0.0):
    """Siluet generik: satu warna, tanpa wajah. hands = dua titik tujuan tangan."""
    m = mat("siluet", (0.085, 0.13, 0.17), 0.92)
    z = 0.46 if seated else 0.86 * s
    lathe([(0, 0), (0.17, 0), (0.185, 0.1), (0.165, 0.28), (0.19, 0.44), (0.165, 0.53), (0.07, 0.585), (0.055, 0.64), (0, 0.64)], m, (x, y, z)).scale = (s, 0.72 * s, s)
    top = z + 0.74 * s
    ball((x + face * 0.03, y - 0.01, top), (0.105 * s, 0.11 * s, 0.13 * s), m)
    if head == "kerudung":
        ball((x, y + 0.01, top), (0.132 * s, 0.13 * s, 0.155 * s), m)
        lathe([(0.1, 0.0), (0.125, -0.06), (0.135, -0.12), (0.17, -0.19), (0.205, -0.27), (0.21, -0.33), (0, -0.33)], m, (x, y, top)).scale = (s, 0.82 * s, s)
    elif head == "peci":
        cyl((x, y, top + 0.105 * s), 0.1 * s, 0.09 * s, m, bevel=0.008)
    elif head == "sanggul":
        ball((x, y + 0.05, top + 0.13 * s), (0.065 * s,) * 3, m)
    for i, d in enumerate((-1, 1)):
        if seated:
            tube([(x + d * 0.08, y, 0.52), (x + d * 0.09, y - 0.22, 0.53), (x + d * 0.1, y - 0.42, 0.5), (x + d * 0.1, y - 0.44, 0.28), (x + d * 0.1, y - 0.43, 0.05)], 0.07, m)
        else:
            tube([(x + d * 0.08, y, z + 0.1), (x + d * 0.09, y, z * 0.5), (x + d * 0.1, y, 0.05)], 0.075, m)
        ball((x + d * 0.1, y - (0.5 if seated else 0.06), 0.04), (0.055, 0.12, 0.045), m)
        sh = Vector((x + d * 0.185 * s, y, z + 0.47 * s))
        h = Vector(hands[i]) if hands else Vector((x + d * 0.06, y - 0.3, 0.63 if seated else 0.8 * s))
        mid = (sh + h) / 2 + Vector((d * 0.07, 0, -0.05))
        tube([sh, sh * 0.5 + mid * 0.5, mid, mid * 0.5 + h * 0.5, h], 0.045 * s, m)
        ball(h, (0.052, 0.052, 0.052), m)


def bangku(y=1.0, xs=(-1.2, -0.72, -0.24, 0.24, 0.72, 1.2)):
    seat = mat("kursi", (0.1, 0.42, 0.42), 0.35, coat=0.4)
    besi = mat("rangka", (0.6, 0.62, 0.64), 0.3, metal=1)
    box((0, y, 0.37), (xs[-1] - xs[0] + 0.5, 0.05, 0.05), besi)
    for x in xs:
        box((x, y - 0.02, 0.43), (0.43, 0.42, 0.035), seat, (0.05, 0, 0), 0.015)
        box((x, y + 0.2, 0.7), (0.43, 0.035, 0.44), seat, (-0.13, 0, 0), 0.015)
    for x in (xs[0], 0, xs[-1]):
        box((x, y, 0.19), (0.05, 0.05, 0.36), besi)
        box((x, y, 0.02), (0.06, 0.5, 0.03), besi)


def tempel(image, x, z, w, h, y=1.49):
    box((x, y + 0.004, z), (w + 0.03, 0.012, h + 0.03), mat("bingkai", (0.85, 0.85, 0.83), 0.5), bevel=0.003)
    textured(w, h, image, (x, y - 0.006, z), (math.pi / 2, 0, 0), rough=0.6)


def ruang_puskes():
    world((0.72, 0.8, 0.85), 0.5)
    tiles(4.8, 4.0, 0.4, mat("keramik", (0.72, 0.74, 0.72), 0.22, 0.03, 12, vary=0.1), mat("nat", (0.4, 0.42, 0.42), 0.9), y0=0.2)
    box((0, 1.55, 2.4), (6, 0.1, 5.0), mat("tembok", (0.8, 0.8, 0.72), 0.9, 0.1, 9, vary=0.1), bevel=0)
    box((0, 1.492, 0.6), (6, 0.02, 1.2), mat("tembokbawah", (0.2, 0.5, 0.46), 0.75, 0.08, 10, vary=0.15), bevel=0)
    box((0, 1.485, 1.22), (6, 0.03, 0.04), mat("lis", (0.12, 0.34, 0.32), 0.6), bevel=0.004)
    window(-1.15, 1.5, 2.05, 0.7, 0.8, mat("kusen", (0.75, 0.75, 0.72), 0.5), emit((0.85, 0.95, 1.0), 2.4), bars=False)
    tempel("ruang.png", 0.0, 2.62, 1.0, 0.24)
    tempel("poster1.png", 0.45, 1.95, 0.46, 0.65)
    tempel("poster2.png", -0.3, 1.95, 0.46, 0.65)
    # pengeras suara
    box((1.12, 1.42, 2.55), (0.34, 0.16, 0.24), mat("toa", (0.12, 0.12, 0.13), 0.5), (0.25, 0, 0), 0.02)
    cyl((1.12, 1.33, 2.53), 0.085, 0.02, mat("membran", (0.03, 0.03, 0.03), 0.8), (math.pi / 2 + 0.25, 0, 0))
    # kulkas obat
    box((1.38, 1.22, 0.72), (0.56, 0.5, 1.44), mat("kulkas", (0.85, 0.87, 0.88), 0.25, coat=0.5), bevel=0.03)
    box((1.17, 0.95, 0.85), (0.025, 0.04, 0.4), mat("gagang", (0.5, 0.52, 0.54), 0.3, metal=1), bevel=0.008)
    textured(0.3, 0.13, "kulkas.png", (1.4, 0.964, 1.2), (math.pi / 2, 0, 0))
    plant((-1.62, 1.2, 0), 1.1)
    bulb((0.0, 0.6, 3.0), 45, (0.95, 1, 1), 0.14)
    light((-3, -3.0, 4.0), (0, 0.8, 0.8), 300, 1.8, (1, 0.97, 0.9))
    camera((0, -4.6, 1.45), (0, 1.0, 1.32), 38)


def puskes():
    """Ruang tunggu: semua duduk berdua, satu kursi kosong."""
    ruang_puskes()
    bangku(xs=(-1.2, -0.72, -0.24, 0.24, 0.72))
    orang(-1.2, 1.0, head="kerudung", face=0.6)
    orang(-0.72, 1.0, head="peci", face=-0.6)
    orang(0.72, 1.0, head="sanggul", s=0.95)


def taplak(low=0.0):
    """Dua pasien membentangkan taplak; low = seberapa jauh taplaknya turun."""
    kain = textured(1.75, 1.5, "taplak.png", (0, 0.92, 1.32 - low), (math.pi / 2, 0, 0), rough=0.95)
    for v in kain.data.vertices:
        u = v.co.x / 1.75 + 0.5
        k = v.co.y / 1.5 + 0.5
        v.co.z += 0.035 * math.sin(u * 26 + k) * (1.2 - 0.6 * k)
        v.co.y -= (0.1 + 0.3 * low) * math.sin(math.pi * u) * k
    top = 2.03 - low
    orang(-1.13, 0.78, False, ((-1.3, 0.62, 0.86), (-0.86, 0.74, top)), 1.0, "peci", 0.8)
    orang(1.13, 0.78, False, ((0.86, 0.74, top), (1.3, 0.62, 0.86)), 1.0, "sanggul", -0.8)


def puskes_dapur():
    """Dapur palsu: dua pasien membentangkan taplak, satu mengangkat wajan di belakangnya."""
    ruang_puskes()
    taplak()
    orang(0.42, 1.25, False, ((0.22, 1.1, 2.0), (0.62, 1.1, 1.6)), 1.12, "kerudung")
    tube([(0.22, 1.08, 2.0), (0.15, 1.07, 2.1), (0.08, 1.06, 2.2)], 0.018, wood("gagangwajan"))
    lathe([(0, 0), (0.12, 0.004), (0.2, 0.03), (0.235, 0.065)], mat("wajan", (0.03, 0.03, 0.035), 0.55), (-0.05, 1.06, 2.36), 0.01).rotation_euler = (1.15, 0.0, -0.25)


def puskes_turun():
    """Taplaknya pelan-pelan turun, tidak ada lagi yang pura-pura."""
    ruang_puskes()
    taplak(0.62)


def pasien(hands, head, face=0.0, loc=(0, 0.55)):
    """Satu siluet dari dekat di depan taplak."""
    ruang_puskes()
    textured(1.75, 1.5, "taplak.png", (-0.75, 0.95, 1.32), (math.pi / 2, 0, 0), rough=0.95)
    orang(loc[0], loc[1], False, hands, 1.0, head, face)
    for o in list(scene.objects):
        if o.type == "CAMERA":
            bpy.data.objects.remove(o)
    camera((0.25, -2.0, 1.5), (0.0, 0.55, 1.42), 38)


def pasien_kompor():
    pasien(((-0.06, 0.32, 1.44), (0.06, 0.32, 1.44)), "peci")


def pasien_batuk():
    pasien(((-0.02, 0.33, 1.44), (0.03, 0.36, 1.2)), "peci", 0.4, (0.05, 0.52))


def pasien_ayam():
    pasien(((-0.26, 0.42, 1.2), (0.26, 0.42, 1.2)), "sanggul")


def puskes_sepi():
    """Setelah telepon: taplak terlipat di pangkuan, semua menunduk."""
    ruang_puskes()
    bangku(xs=(-1.2, -0.72, -0.24, 0.24, 0.72))
    orang(-1.2, 1.0, head="peci", face=0.5)
    orang(-0.72, 1.0, head="kerudung", face=0.5)
    orang(0.72, 1.0, head="sanggul", face=-0.5)
    textured(0.4, 0.26, "taplak.png", (-0.72, 0.72, 0.68), (0.25, 0, 0), puff=0.05, rough=0.95)


def loket():
    """Meja petugas: petugas siluet di balik meja, satu kursi pendamping kosong."""
    ruang_puskes()
    kayu = wood("mejaloket", (0.5, 0.33, 0.19))
    box((-0.45, 0.95, 0.98), (1.75, 0.6, 0.05), kayu, bevel=0.01)
    box((-0.45, 0.72, 0.48), (1.7, 0.04, 0.96), mat("depanmeja", (0.85, 0.86, 0.82), 0.6), bevel=0.01)
    orang(-0.72, 1.28, False, ((-0.88, 0.95, 1.04), (-0.5, 0.95, 1.04)), 1.0, "kerudung", 0.5)
    box((-0.15, 1.05, 1.22), (0.42, 0.04, 0.3), mat("monitor", (0.05, 0.05, 0.06), 0.3), (0, 0, -0.35), 0.01)
    box((-0.15, 1.08, 1.04), (0.06, 0.06, 0.1), mat("kaki", (0.05, 0.05, 0.06), 0.3))
    for i in range(6):
        box((-1.12, 0.92, 1.01 + i * 0.012), (0.24, 0.3, 0.01), mat("map", ((0.75, 0.6, 0.3), (0.3, 0.5, 0.65))[i % 2], 0.8), (0, 0, 0.1 * math.sin(i * 2)), 0.002)
    textured(0.6, 0.15, "loket.png", (-0.5, 0.695, 0.75), (math.pi / 2, 0, 0))
    bangku(0.75, (0.78,))


def insert_kulkas():
    """Kulkas puskesmas terbuka: botol dan kotak obat berjajar."""
    world((0.7, 0.8, 0.9), 0.3)
    putih = mat("dalam", (0.86, 0.89, 0.91), 0.4)
    box((0, 0.42, 0.6), (0.9, 0.03, 1.7), putih, bevel=0)
    for x in (-0.36, 0.36):
        box((x, 0.2, 0.6), (0.03, 0.46, 1.7), putih, bevel=0)
    kaca = mat("rak", (0.7, 0.82, 0.86), 0.12, coat=0.6)
    tutup = [mat(f"t{i}", c, 0.4) for i, c in enumerate(((0.75, 0.12, 0.12), (0.1, 0.35, 0.65), (0.15, 0.5, 0.3)))]
    botol = [mat(f"b{i}", c, 0.12, coat=0.8) for i, c in enumerate(((0.35, 0.14, 0.04), (0.75, 0.82, 0.86), (0.3, 0.12, 0.03)))]
    for r, z in enumerate((-0.05, 0.3, 0.65, 1.0)):
        box((0, 0.2, z), (0.7, 0.42, 0.012), kaca, bevel=0.003)
        for i in range(6):
            x = -0.28 + i * 0.112
            if (i + r) % 3 == 2:
                h = 0.15 + 0.03 * rnd.random()
                box((x, 0.1, z + h / 2 + 0.006), (0.092, 0.07, h), mat("dus", ((0.85, 0.87, 0.9), (0.9, 0.85, 0.7))[i % 2], 0.6), bevel=0.003)
                textured(0.086, 0.086, "obat1.png" if i % 2 else "obat2.png", (x, 0.0635, z + h / 2), (math.pi / 2, 0, 0))
            else:
                s = 0.95 + 0.25 * rnd.random()
                lathe([(0, 0), (0.038, 0), (0.04, 0.01), (0.04, 0.1 * s), (0.017, 0.125 * s), (0.017, 0.14 * s), (0, 0.14 * s)], botol[(i + r) % 3], (x, 0.12, z + 0.006))
                cyl((x, 0.12, z + 0.148 * s), 0.021, 0.028, tutup[(i * 2 + r) % 3], bevel=0.003)
                textured(0.062, 0.05, "obat1.png" if r % 2 else "obat2.png", (x, 0.0785, z + 0.055), (math.pi / 2, 0, 0))
    light((0, 0.05, 1.55), (0, 0.2, 0.4), 9, 0.3, (0.88, 0.96, 1))
    light((-0.4, -1.4, 1.0), (0, 0.2, 0.5), 12, 0.7, (1, 0.96, 0.9))
    camera((0.0, -1.35, 0.62), (0, 0.2, 0.52), 50, 5)


def insert_antre():
    """Kertas antrean nomor 14 di pangkuan celemek hijau."""
    world((0.7, 0.75, 0.8), 0.4)
    kain = textured(1.2, 1.6, "polos.png", (0, 0, -0.03), puff=0.03, rough=0.95)
    kain.data.materials[0] = mat("celemek", (0.13, 0.36, 0.22), 0.95, 0.35, 90, vary=0.1)
    textured(0.15, 0.2, "antre.png", (0, 0, 0.022), (0, 0, 0.1), curl=0.012, rough=0.85)
    light((-0.6, 0.5, 0.9), (0, 0, 0), 14, 0.35, (1, 0.96, 0.88))
    camera((0.0, -0.2, 0.5), (0.0, 0.0, 0.0), 52, 6)


def insert_dering():
    """HP Mama berdering di pangkuan."""
    world((0.7, 0.75, 0.8), 0.4)
    kain = textured(1.2, 1.6, "polos.png", (0, 0, -0.03), puff=0.02, rough=0.95)
    kain.data.materials[0] = mat("celemek", (0.13, 0.36, 0.22), 0.95, 0.35, 90, vary=0.1)
    phone("dering.png", rot=0.05)
    light((-0.6, 0.5, 0.9), (0, 0, 0), 10, 0.35, (1, 0.96, 0.88))
    camera((0.0, -0.17, 0.43), (0.004, -0.012, 0.0), 50, 6)


# ---------- EP.04: ongkos pulang ----------
def ricecooker(s=(0, 0, 0)):
    putih = mat("badan", (0.86, 0.83, 0.77), 0.3, coat=0.8)
    hitam = mat("hitam", (0.03, 0.03, 0.03), 0.4)
    lathe([(0, 0.0), (0.085, 0.0), (0.1, 0.012), (0.11, 0.05), (0.112, 0.11), (0.108, 0.128)], putih, s, 0.002)
    lathe([(0.112, 0.126), (0.114, 0.136), (0.098, 0.156), (0.055, 0.17), (0, 0.173)], mat("tutup", (0.93, 0.91, 0.87), 0.2, coat=1), s, 0.002)
    lathe([(0.1125, 0.12), (0.1155, 0.124), (0.1155, 0.131), (0.1125, 0.135)], mat("lis", (0.72, 0.72, 0.74), 0.25, metal=1), s)
    cyl((s[0], s[1], s[2] + 0.182), 0.016, 0.022, hitam, bevel=0.004)
    box((s[0], s[1] - 0.109, s[2] + 0.062), (0.06, 0.012, 0.062), mat("panel", (0.6, 0.09, 0.05), 0.35, coat=0.5), bevel=0.006)
    cyl((s[0], s[1] - 0.117, s[2] + 0.075), 0.007, 0.004, emit((1, 0.6, 0.1), 2.0), (math.pi / 2, 0, 0))
    box((s[0], s[1] - 0.118, s[2] + 0.048), (0.03, 0.008, 0.01), hitam, bevel=0.003)
    for d in (-1, 1):
        box((s[0] + d * 0.119, s[1], s[2] + 0.092), (0.026, 0.05, 0.016), hitam, bevel=0.005)


def lembar(image, loc, rot, w=0.145):
    """Uang kertas karangan, bekas dilipat."""
    o = textured(w, w * 0.44, image, loc, (0, 0, rot), rough=0.9)
    for v in o.data.vertices:
        v.co.z += 0.0022 * abs(v.co.x) / (w / 2) + 0.0008 * math.sin(v.co.x * 90 + v.co.y * 60)
    return o


def koin(x, y, r=0.012, gold=True, z=0.002):
    cyl((x, y, z), r, 0.0025, mat("koin", (0.75, 0.55, 0.2) if gold else (0.72, 0.72, 0.74), 0.3, metal=1), bevel=0.0006)


def insert_ricecooker():
    table()
    ricecooker()
    camera((0.03, -0.72, 0.36), (0.0, 0.0, 0.085), 50, 5, (0, -0.1, 0.09))


def _hp(image):
    table()
    phone(image)
    camera((0.0, -0.17, 0.43), (0.004, -0.018, 0.0), 50, 6)


def insert_darto():
    _hp("darto.png")


def insert_tiket():
    _hp("tiket.png")


def insert_iklan():
    _hp("iklan.png")


def insert_tawar():
    _hp("tawar.png")


def insert_tawar2():
    _hp("tawar2.png")


def insert_cod():
    _hp("cod.png")


def insert_amplop():
    """Amplop Mama terbuka, uang kecil dilipat rapi."""
    table()
    lembar("u20.png", (-0.025, 0.09, 0.006), 1.45)
    lembar("u10.png", (0.02, 0.095, 0.0085), 1.62)
    lembar("u50.png", (0.052, 0.085, 0.011), 1.4)
    box((0, 0, 0.0105), (0.23, 0.138, 0.02), mat("amplop", (0.82, 0.7, 0.45), 0.9), (0, 0, 0.04), 0.002)
    textured(0.226, 0.135, "amplop.png", (0, 0, 0.0215), (0, 0, 0.04), rough=0.92, puff=0.002)
    camera((0.0, -0.25, 0.6), (0.0, 0.02, 0.0), 44, 6)


def insert_uang():
    table()
    # jumlahnya pas ongkos bus: 180 ribu
    for i, (im, x, y, r) in enumerate((("u50.png", -0.035, 0.125, 0.12), ("u5.png", 0.035, 0.1, -0.18), ("u20.png", -0.035, 0.05, -0.08), ("u10.png", 0.035, 0.03, 0.12), ("u20.png", -0.035, -0.02, 0.16), ("u5.png", 0.035, -0.045, -0.1), ("u50.png", -0.03, -0.085, 0.06), ("u20.png", 0.035, -0.115, 0.18))):
        lembar(im, (x, y, 0.003 + i * 0.0045), r, 0.13)
    camera((0.0, -0.16, 0.55), (0.0, -0.005, 0.0), 46, 6)


def insert_mamabus():
    """HP Tevin menyala di pangkuan, di bus malam."""
    world((0.12, 0.17, 0.35), 0.5)
    kain = textured(1.2, 1.6, "polos.png", (0, 0, -0.03), puff=0.03, rough=0.95)
    kain.data.materials[0] = mat("celana", (0.035, 0.05, 0.09), 0.95, 0.35, 90, vary=0.15)
    phone("mamabus.png", rot=0.05)
    light((-0.6, 0.5, 0.9), (0, 0, 0), 5, 0.35, (1, 0.8, 0.55))
    camera((0.0, -0.17, 0.43), (0.004, -0.012, 0.0), 50, 6)


def pegang_ricecooker():
    studio_light()
    ricecooker((0, 0, -0.09))
    camera((0, -0.95, 0.2), (0, 0, 0), 95)


def pegang_amplop():
    studio_light()
    box((0, 0, 0), (0.2, 0.006, 0.115), mat("amplop", (0.82, 0.7, 0.45), 0.9, 0.1, 60), bevel=0.002)
    textured(0.196, 0.112, "amplopdepan.png", (0, -0.0042, 0), (math.pi / 2, 0, 0), rough=0.92)
    camera((0, -0.9, 0.03), (0, 0, 0), 120)


def bus():
    """Bus malam: kursi berderet, jendela dengan lampu jalan."""
    world((0.08, 0.11, 0.24), 0.45)
    badan = mat("dinding", (0.34, 0.33, 0.36), 0.6, 0.05, 20, vary=0.08)
    box((0, 2.2, 1.9), (6, 0.1, 5.0), badan, bevel=0)
    kaca = mat("kaca", (0.012, 0.018, 0.05), 0.95)
    box((0.0, 2.14, 1.98), (3.7, 0.04, 1.15), mat("karet", (0.02, 0.02, 0.02), 0.6), bevel=0.05)
    box((0.0, 2.115, 1.98), (3.56, 0.03, 1.02), kaca, bevel=0.04)
    rnd = [((i * 73 + 17) % 100 / 100, (i * 41 + 7) % 100 / 100, i % 4) for i in range(34)]
    warna = ((1, 0.62, 0.22), (1, 0.82, 0.5), (0.6, 0.75, 1), (1, 0.28, 0.16))
    for u, v, c in rnd:
        r = 0.02 + 0.045 * ((u * 7) % 1)
        cyl((-1.7 + 3.4 * u, 2.095, 1.55 + 0.72 * v * v + 0.05), r, 0.004, emit(warna[c], 0.55 + 0.6 * v), (math.pi / 2, 0, 0))
    for x in (-0.6, 0.62):
        box((x, 2.09, 1.98), (0.05, 0.05, 1.1), badan, bevel=0.01)
    for x in (-1.72, 0.52, 1.72):
        cloth((x, 2.02, 2.56), 0.3, 1.18, mat("tirai", (0.36, 0.09, 0.1), 0.95, 0.12, 50, vary=0.2), 4, 0.035)
    box((0, 1.75, 2.78), (6, 0.8, 0.1), mat("rak", (0.5, 0.5, 0.53), 0.4), bevel=0.02)
    for x in (-1.1, 1.1):
        box((x, 1.6, 2.72), (0.5, 0.12, 0.02), emit((1, 0.86, 0.62), 2.2), bevel=0)
    jok = mat("jok", (0.09, 0.16, 0.34), 0.95, 0.35, 70, vary=0.25)
    for x in (-1.45, -0.02, 1.4):
        box((x, 1.5, 1.05), (0.86, 0.26, 1.5), jok, bevel=0.1)
        box((x, 1.4, 1.84), (0.62, 0.22, 0.34), jok, bevel=0.09)
        box((x, 1.285, 1.85), (0.5, 0.012, 0.26), mat("sarung", (0.86, 0.84, 0.78), 0.95, 0.15, 40), bevel=0.005)
        box((x, 0.95, 0.42), (0.86, 0.9, 0.28), jok, bevel=0.09)
        for d in (-1, 1):
            box((x + d * 0.47, 1.05, 0.78), (0.07, 0.7, 0.07), mat("lengan", (0.05, 0.05, 0.06), 0.5), bevel=0.02)
    box((0, 0.3, -0.05), (6, 5, 0.1), mat("lantai", (0.12, 0.12, 0.13), 0.6), bevel=0)
    light((-1.6, -2.4, 3.0), (0, 1.2, 1.3), 120, 1.4, (1, 0.8, 0.58))
    light((2.4, -1.4, 2.2), (0, 1.4, 1.4), 45, 1.0, (0.5, 0.62, 1))
    camera((0, -4.6, 1.45), (0, 1.0, 1.32), 38)


def sun(rot, energy, color, soft=0.03):
    d = bpy.data.lights.new("s", "SUN")
    d.energy, d.color, d.angle = energy, color, soft
    o = bpy.data.objects.new("s", d)
    o.rotation_euler = rot
    scene.collection.objects.link(o)


def rimbun(loc, r, color, seed):
    """Tajuk pohon: gumpalan daun-daun kecil."""
    g = random.Random(seed)
    v, f = [], []
    for i in range(1500):
        a, b = g.random() * 2 * math.pi, math.acos(2 * g.random() - 1)
        d = r * (0.72 + 0.34 * g.random()) * (1 + 0.16 * math.sin(3 * a + seed) * math.sin(4 * b))
        c = Vector((d * math.sin(b) * math.cos(a) * 1.25, d * math.sin(b) * math.sin(a), d * math.cos(b) * 0.85))
        q = Matrix.Rotation(g.random() * 6.3, 3, "Z") @ Matrix.Rotation(g.random() * 1.6 - 0.8, 3, "X")
        w = r * (0.07 + 0.05 * g.random())
        k = len(v)
        v += [tuple(Vector(loc) + c + q @ Vector(t)) for t in ((-w, 0, 0), (0, -w * 0.5, 0.01), (w, 0, 0), (0, w * 0.5, 0.01))]
        f.append((k, k + 1, k + 2, k + 3))
    me = bpy.data.meshes.new("r")
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new("r", me)
    scene.collection.objects.link(o)
    done(o, mat("rimbun", color, 0.6, 0, 2.5, vary=0.6))
    ball(loc, (r * 0.95, r * 0.75, r * 0.65), mat("rimbun dalam", tuple(c * 0.35 for c in color), 0.9))


def tiang(x, y):
    """Tiang listrik beton dengan tempelan brosur polos dan kabel."""
    beton = mat("beton", (0.42, 0.41, 0.38), 0.9, 0.35, 30, vary=0.3)
    lathe([(0.145, 0), (0.135, 1.5), (0.12, 5.0), (0.0, 5.0)], beton, (x, y, 0))
    box((x, y, 0.05), (0.44, 0.44, 0.1), beton, bevel=0.02)
    cyl((x, y, 0.62), 0.1435, 0.34, mat("cat", (0.72, 0.56, 0.06), 0.7, 0.15, 40, vary=0.35))
    for z, h, c, turn, wide in ((1.42, 0.27, (0.85, 0.82, 0.72), -0.35, 0.95), (1.14, 0.2, (0.7, 0.16, 0.1), 0.28, 0.9), (1.76, 0.17, (0.16, 0.36, 0.55), 0.1, 0.8), (1.45, 0.2, (0.82, 0.6, 0.12), 0.85, 0.6)):
        r = 0.1385 if z > 1.3 else 0.1415
        v, f = [], []
        for i in range(13):
            a = -math.pi / 2 + turn + (i / 12 - 0.5) * wide
            for k in (-0.5, 0.5):
                v.append((x + r * math.cos(a), y + r * math.sin(a), z + k * h + 0.006 * math.sin(i * 1.7)))
        f = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(12)]
        me = bpy.data.meshes.new("brosur")
        me.from_pydata(v, [], f)
        o = bpy.data.objects.new("brosur", me)
        scene.collection.objects.link(o)
        done(o, mat("brosur", c, 0.8, 0.1, 60, vary=0.2), True)
    kabel = mat("kabel", (0.02, 0.02, 0.022), 0.6)
    for i in range(3):
        tube([(x + 0.13, y - 0.05 + i * 0.03, 0.75), (x + 0.137, y - 0.06 + i * 0.03, 1.6), (x + 0.12, y - 0.05 + i * 0.03, 3.2)], 0.008, kabel)
    box((x + 0.02, y - 0.15, 2.32), (0.17, 0.08, 0.24), mat("kotak", (0.3, 0.31, 0.32), 0.5, 0.1, 30, metal=0.3), bevel=0.015)
    for i in range(6):
        z = 2.72 + i * 0.15
        tube([(x, y, z), (x - 3, y + 1.5, z - 0.32), (x - 8, y + 5, z + 0.3)], 0.013, kabel)
        tube([(x, y, z), (x + 3, y + 1.0, z - 0.25), (x + 8, y + 3, z + 0.3)], 0.013, kabel)


def jemuran(x, y, z, w, h, color, sleeves=True):
    m = mat("jemur", color, 0.95, 0.15, 60, vary=0.15)
    cloth((x, y, z), w, h, m, 1.6, 0.035)
    if sleeves:
        for d in (-1, 1):
            cloth((x + d * w * 0.62, y, z - 0.01), w * 0.3, h * 0.36, m, 1, 0.02, (0, d * 0.35, 0))
    for d in (-0.32, 0.32):
        box((x + d * w, y - 0.01, z + 0.012), (0.015, 0.02, 0.05), mat("jepit", (0.85, 0.3, 0.15), 0.5), bevel=0.003)


def _kampung(lens, target, blur=0.0, focus=None, shift=0.0, loc=(0, -2.3, 1.15), depan=True, renteng=True):
    """Jalan kampung pagi hari, dilihat dari bangku warung."""
    world((0.42, 0.66, 0.98), 0.75)
    tanah = mat("tanah", (0.36, 0.30, 0.23), 0.95, 0.5, 14, vary=0.3)
    box((0, -1.2, -0.05), (16, 4.2, 0.1), tanah, bevel=0)
    beton = mat("semen", (0.45, 0.43, 0.39), 0.9, 0.3, 12, vary=0.22)
    box((0, 0.98, 0.0), (16, 0.14, 0.09), beton, bevel=0.015)
    box((0, 2.35, -0.04), (16, 2.7, 0.08), mat("aspal", (0.12, 0.12, 0.125), 0.9, 0.7, 60, vary=0.35), bevel=0)
    box((0, 3.75, 0.0), (16, 0.14, 0.12), beton, bevel=0.015)
    box((0, 5.0, -0.02), (16, 2.5, 0.06), beton, bevel=0)
    g = random.Random(4)
    for i in range(70):
        s = 0.005 + g.random() * 0.011
        ball((g.uniform(-2.2, 2.2), g.uniform(-1.6, 0.85), 0), (s, s * 1.4, s * 0.5), tanah if i % 3 else beton)
    # rumah seberang
    tembok = mat("tembok", (0.86, 0.70, 0.42), 0.85, 0.12, 9, vary=0.12)
    box((-0.7, 5.1, 1.5), (4.6, 0.2, 3.0), tembok, bevel=0.01)
    box((-0.7, 4.985, 0.35), (4.62, 0.04, 0.7), mat("plint", (0.24, 0.40, 0.36), 0.8, 0.12, 12, vary=0.2), bevel=0.01)
    kusen = mat("kusen", (0.20, 0.36, 0.33), 0.55, 0.1, 30, vary=0.15)
    window(-1.75, 4.99, 1.72, 0.95, 1.05, kusen, mat("kaca", (0.03, 0.05, 0.06), 0.12))
    window(0.62, 4.99, 1.72, 0.95, 1.05, kusen, mat("kaca2", (0.03, 0.05, 0.06), 0.12))
    box((-0.6, 4.97, 1.12), (0.9, 0.06, 2.12), kusen, bevel=0.02)
    for z in (0.62, 1.55):
        box((-0.6, 4.93, z), (0.66, 0.03, 0.72), mat("panel", (0.27, 0.45, 0.41), 0.55, 0.1, 30, vary=0.15), bevel=0.02)
    for z in (-0.35, 0.35):
        box((0.62 + z * 0.5, 4.9, 1.66), (0.3, 0.02, 0.9), mat("gorden", (0.7, 0.32, 0.25), 0.9, 0.2, 40, vary=0.2), bevel=0.01)
    genting = [mat(f"genting{i}", c, 0.85, 0.25, 25, vary=0.3) for i, c in enumerate(((0.52, 0.18, 0.09), (0.45, 0.15, 0.08), (0.58, 0.23, 0.12)))]
    for j in range(6):
        for i in range(34):
            o = cyl((-3.45 + i * 0.165, 4.45 + j * 0.3, 2.86 + j * 0.185), 0.085, 0.36, genting[(i * 7 + j * 5) % 3], (math.pi / 2 - 0.54, 0, 0))
    box((-0.7, 4.36, 2.76), (5.6, 0.05, 0.16), kusen, bevel=0.01)
    # rumah sebelah dan pagar
    box((3.6, 5.6, 1.4), (3.2, 0.2, 2.8), mat("tembok2", (0.45, 0.62, 0.68), 0.85, 0.12, 9, vary=0.15), bevel=0.01)
    seng = mat("seng", (0.42, 0.40, 0.38), 0.5, 0.2, 10, metal=0.6, vary=0.4)
    for i in range(24):
        cyl((2.05 + i * 0.14, 5.2, 2.95), 0.05, 1.3, seng, (math.pi / 2 - 0.35, 0, 0))
    bambu = mat("bambu", (0.55, 0.42, 0.2), 0.6, 0.2, 20, vary=0.35)
    for i in range(16):
        cyl((1.75 + i * 0.12, 4.35, 0.5 + 0.03 * math.sin(i * 2.1)), 0.035, 1.05, bambu)
    for z in (0.3, 0.8):
        cyl((2.65, 4.3, z), 0.025, 2.0, bambu, (0, math.pi / 2, 0))
    # pohon dan tanaman
    rimbun((-3.0, 7.6, 4.0), 1.7, (0.13, 0.30, 0.07), 1)
    rimbun((2.4, 8.2, 4.4), 2.0, (0.16, 0.34, 0.08), 2)
    rimbun((0.2, 9.5, 4.6), 1.5, (0.10, 0.27, 0.07), 3)
    for x, sc, t in ((-2.45, 1.1, 9), (-1.15, 0.8, 7), (0.05, 0.75, 8), (1.35, 1.2, 9)):
        plant((x, 4.6, 0), sc, t)
    # jemuran
    tube([(-3.4, 4.1, 2.12), (-1.6, 4.1, 2.02), (0.4, 4.1, 2.08)], 0.006, mat("tali", (0.8, 0.8, 0.75), 0.8))
    jemuran(-1.95, 4.1, 2.02, 0.42, 0.62, (0.75, 0.25, 0.2))
    jemuran(-1.25, 4.1, 2.02, 0.46, 0.66, (0.86, 0.85, 0.8))
    jemuran(-0.2, 4.1, 2.05, 0.6, 0.8, (0.25, 0.42, 0.6), False)
    tiang(0.6, 0.25)
    if depan:
        # ujung terpal dan jajanan gantung warung, dekat dengan mata
        for i in range(12):
            cloth((-1.1 + i * 0.2, -1.2, 1.99), 0.2, 0.215 + 0.03 * (i % 2), mat("terpal", ((0.75, 0.13, 0.1), (0.92, 0.9, 0.84))[i % 2], 0.8, 0.1, 40), 0.5, 0.008)
        warna = ((0.85, 0.2, 0.1), (0.95, 0.7, 0.1), (0.15, 0.5, 0.3), (0.2, 0.35, 0.7))
        for k, x in enumerate((-0.47, -0.39) if renteng else ()):
            for i in range(4):
                box((x, -1.15 + 0.01 * k, 1.72 - i * 0.085), (0.066, 0.012, 0.08), mat("renceng", warna[k * 2], 0.25, 0.3, 25, vary=0.2, coat=0.5), (0.05, 0, 0.06 * (i % 2)), bevel=0.005)
    sun((math.radians(48), math.radians(-12), math.radians(-38)), 4.2, (1, 0.86, 0.66))
    camera(loc, target, lens, blur, focus)
    scene.camera.data.shift_y = shift


def kampung():
    _kampung(24, (0, 4, 1.15), 0, None, -0.074)


def kampung_tiang():
    _kampung(40, (0.36, 0.2, 1.42), 2.2, (0.6, 0.2, 1.4), 0, depan=False)


def kampung_dekat():
    _kampung(46, (0.1, 0.2, 1.45), 0.9, (0.1, -0.2, 1.4), 0, depan=False)


def kampung_brosur():
    _kampung(62, (0.5, 0.2, 1.38), 2.0, (0.6, 0.1, 1.4), 0, (-0.1, -2.1, 1.15), depan=False)


def rokok(loc, rot):
    """Sebatang rokok yang belum dibakar."""
    m = Matrix.Rotation(rot[2], 3, "Z") @ Matrix.Rotation(rot[1], 3, "Y")
    for z, h, c in ((0.067, 0.022, (0.78, 0.38, 0.12)), (0.028, 0.056, (0.9, 0.89, 0.86))):
        cyl(tuple(Vector(loc) + m @ Vector((0, 0, z))), 0.004, h, mat("rokok", c, 0.8, 0.05, 60, vary=0.08), m.to_euler())


def bungkusan(loc, rot=0.0, s=1.0):
    """Nasi bungkus kertas cokelat berkaret."""
    k = mat("kertas nasi", (0.5, 0.32, 0.15), 0.75, 0.5, 14, vary=0.25)
    o = lathe([(0.0, 0), (0.075, 0), (0.088, 0.03), (0.07, 0.065), (0.03, 0.085), (0.0, 0.088)], k, loc)
    o.scale, o.rotation_euler = (1.15 * s, 0.85 * s, s), (0, 0, rot)
    box((loc[0], loc[1], loc[2] + 0.085 * s), (0.1 * s, 0.03 * s, 0.022 * s), k, (0.1, 0.05, rot), 0.008)
    tube([(loc[0] + 0.085 * s * math.cos(a + rot), loc[1] + 0.0, loc[2] + (0.04 + 0.05 * math.sin(a)) * s) for a in [i * 0.35 - 0.6 for i in range(13)]], 0.0022, mat("karet", (0.75, 0.12, 0.08), 0.5))


def tanaman_jalan():
    for i, (x, y, r) in enumerate(((5.6, 2.4, 1.3), (7.6, 0.4, 1.7), (8.2, 3.6, 1.9), (-5.4, 2.6, 1.4), (-7.4, 1.6, 1.7))):
        rimbun((x, y, 1.9 + 0.3 * (i % 2)), r, (0.13 + 0.02 * (i % 3), 0.31, 0.08), i + 5)
        cyl((x, y, 0.6), 0.09, 1.4, wood("batang", (0.2, 0.13, 0.08), 0.9))


def _warung(waktu, loc, target, lens, blur=0.0, focus=None, isi=0, shift=0.0, lapisan=False):
    """Warung Ibu: depan ke arah -y (jalan). waktu: siang, sore, malam. isi bangku: 0 kosong, 1 nasi bungkus, 2 nasi bungkus dan rokok.
    lapisan: hanya bangku yang terlihat, untuk ditumpuk di depan tokoh."""
    malam = waktu == "malam"
    if malam:
        world((0.05, 0.09, 0.2), 0.55)
    elif waktu == "sore":
        world((0.85, 0.55, 0.4), 0.6)
    else:
        world((0.42, 0.66, 0.98), 0.8)
    basah = 0.12 if malam else 0.92
    box((0, -1.0, -0.06), (18, 2.4, 0.1), mat("tanah", (0.36, 0.30, 0.23) if not malam else (0.16, 0.13, 0.1), 0.35 if malam else 0.95, 0.5, 14, vary=0.3), bevel=0)
    box((0, -4.6, -0.06), (18, 4.8, 0.1), mat("aspal", (0.12, 0.12, 0.125) if not malam else (0.04, 0.045, 0.05), basah, 0.25 if malam else 0.7, 9 if malam else 60, vary=0.35), bevel=0)
    semen = mat("semen", (0.45, 0.43, 0.39), 0.4 if malam else 0.85, 0.25, 12, vary=0.22)
    box((0, 1.35, 0.0), (4.4, 2.9, 0.12), semen, bevel=0.02)
    papan = [mat(f"papan{i}", c, 0.7, 0.3, 7, vary=0.35, stretch=(9, 9, 1)) for i, c in enumerate(((0.55, 0.36, 0.19), (0.5, 0.32, 0.17), (0.6, 0.4, 0.22)))]
    for i in range(22):
        box((-2.1 + i * 0.2, 2.5, 1.35), (0.194, 0.04, 2.6), papan[(i * 5) % 3], bevel=0.006)
    for i in range(6):
        box((-2.12, 1.55 + i * 0.2, 1.35), (0.04, 0.194, 2.6), papan[i % 3], bevel=0.006)
    lis = mat("lis", (0.13, 0.36, 0.38), 0.55, 0.12, 30, vary=0.2)
    for x, y in ((-2.0, -0.1), (2.05, -0.1), (2.05, 2.45)):
        box((x, y, 1.25), (0.09, 0.09, 2.5), lis, bevel=0.01)
    # rak dan dagangan
    g = random.Random(11)
    warna = ((0.75, 0.18, 0.1), (0.9, 0.62, 0.12), (0.16, 0.45, 0.3), (0.2, 0.34, 0.62), (0.85, 0.8, 0.68))
    for z in (1.35, 1.78):
        box((0.1, 2.33, z), (3.4, 0.28, 0.03), lis, bevel=0.005)
        x = -1.5
        while x < 1.72:
            w, h, k = g.uniform(0.09, 0.17), g.uniform(0.16, 0.3), g.randrange(3)
            c = mat("dagangan", warna[g.randrange(5)], 0.4, 0.15, 30, vary=0.15, coat=0.3)
            if k == 0:
                lathe([(0, 0), (w * 0.42, 0), (w * 0.42, h * 0.6), (w * 0.16, h * 0.82), (w * 0.16, h), (0, h)], c, (x, 2.3, z + 0.015))
            else:
                box((x, 2.3, z + 0.015 + h / 2), (w, 0.12, h), c, bevel=0.008)
            x += w + g.uniform(0.02, 0.08)
    # meja dagang dan stoples
    box((-0.45, 1.5, 0.48), (2.7, 0.55, 0.84), papan[1], bevel=0.012)
    box((-0.45, 1.48, 0.92), (2.85, 0.68, 0.05), lis, bevel=0.012)
    gelas = mat("stoples", (0.75, 0.88, 0.9), 0.05, coat=1)
    gelas.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.85
    for i, x in enumerate((-1.35, -1.02, -0.69)):
        for j in range(26):
            a = g.random() * 6.3
            ball((x + math.cos(a) * 0.07 * g.random(), 1.42 + math.sin(a) * 0.07 * g.random(), 0.97 + g.random() * 0.17), (0.026, 0.026, 0.02), mat("kue", (warna[(i * 2) % 5]), 0.7, 0.2, 40, vary=0.2))
        lathe([(0.0, 0), (0.105, 0), (0.115, 0.03), (0.115, 0.22), (0.085, 0.26)], gelas, (x, 1.42, 0.945), 0.004)
        cyl((x, 1.42, 1.225), 0.092, 0.045, mat("tutup", warna[(i + 1) % 5], 0.35, coat=0.4), bevel=0.008)
    seng = mat("kaleng kerupuk", (0.62, 0.66, 0.68), 0.35, 0.1, 12, metal=0.75, vary=0.2)
    box((0.45, 1.48, 1.17), (0.34, 0.32, 0.44), seng, bevel=0.02)
    box((0.45, 1.315, 1.2), (0.24, 0.012, 0.24), mat("jendela kerupuk", (0.92, 0.8, 0.55), 0.5, 0.6, 30, vary=0.3), bevel=0.01)
    # bangku
    lain = set(bpy.data.objects)
    kayu = wood("bangku", (0.42, 0.23, 0.11), 0.6 if not malam else 0.4)
    for d in (-0.09, 0.09):
        box((0, 0.45 + d, 0.47), (2.7, 0.165, 0.04), kayu, bevel=0.008)
    for x in (-1.15, 1.15):
        for d in (-0.12, 0.12):
            box((x, 0.45 + d, 0.25), (0.06, 0.06, 0.42), kayu, bevel=0.006)
    if isi > 1:
        rokok((-0.22, 0.38, 0.496), (0, math.pi / 2, 0.35))
    if isi:
        bungkusan((0.12, 0.43, 0.49), 0.3)
    bangku_saja = set(bpy.data.objects) - lain
    # atap terpal
    ta = [mat(f"terpal{i}", c, 0.75, 0.1, 40) for i, c in enumerate(((0.72, 0.13, 0.1), (0.9, 0.88, 0.82)))]
    for i in range(20):
        x = -2.18 + i * 0.23
        box((x, 1.05, 2.5), (0.23, 3.1, 0.015), ta[i % 2], (0.13, 0, 0), bevel=0)
        cloth((x, -0.5, 2.31), 0.23, 0.2 + 0.03 * (i % 2), ta[i % 2], 0.5, 0.008)
    for k, x in enumerate((1.45, 1.55, 1.65)):
        for i in range(7):
            box((x, 0.05 + 0.01 * k, 2.12 - i * 0.085), (0.08, 0.012, 0.08), mat("renceng", warna[k], 0.25, 0.3, 25, vary=0.2, coat=0.5), (0.05, 0, 0.06 * (i % 2)), bevel=0.005)
    kabel = mat("kabel", (0.03, 0.03, 0.03), 0.6)
    tube([(0.25, 0.8, 2.5), (0.25, 0.8, 2.3), (0.25, 0.8, 2.05)], 0.006, kabel)
    ball((0.25, 0.8, 1.98), (0.05, 0.05, 0.062), emit((1, 0.72, 0.38), 26 if malam else 5))
    tanaman_jalan()
    for x, s in ((2.5, 1.2), (-2.6, 1.0), (3.1, 0.9)):
        plant((x, 0.3, 0), s, 9)
    bambu = mat("bambu", (0.55, 0.42, 0.2), 0.6, 0.2, 20, vary=0.35)
    for i in range(34):
        cyl((3.6 + 0.02 * (i % 2), -0.4 + i * 0.13, 0.55 + 0.03 * math.sin(i * 2.1)), 0.04, 1.15, bambu)
        cyl((-3.9, -0.4 + i * 0.13, 0.55 + 0.03 * math.sin(i * 1.7)), 0.04, 1.15, bambu)
    if malam:
        bulb((0.25, 0.75, 1.85), 95, (1, 0.62, 0.3), 0.08)
        bulb((-1.2, 1.5, 2.1), 28, (1, 0.62, 0.3), 0.08)
        light((-4, -6, 5), (0, 0, 0.5), 110, 3, (0.4, 0.55, 1))
    elif waktu == "sore":
        sun((math.radians(66), 0, math.radians(38)), 3.6, (1, 0.55, 0.25), 0.05)
        bulb((0.25, 0.75, 1.85), 22, (1, 0.7, 0.4), 0.08)
        light((0, -2.5, 2.2), (0, 1.2, 1), 45, 2.5, (1, 0.75, 0.55))
    else:
        sun((math.radians(40), 0, math.radians(30)), 4.2, (1, 0.93, 0.8))
        light((0, -2.5, 2.4), (0, 1.2, 1), 70, 2.5, (0.9, 0.95, 1))
    if lapisan:
        for o in set(bpy.data.objects) - bangku_saja:
            o.visible_camera = False
    camera(loc, target, lens, blur, focus)
    scene.camera.data.shift_y = shift


def warung_siang():
    _warung("siang", (-1.5, 0.05, 1.2), (1.6, 0.95, 1.18), 32, 5, (0.6, 0.6, 1.2))


def warung_siang_dekat():
    _warung("siang", (-1.2, 0.0, 1.25), (1.2, 1.75, 1.36), 46, 1.4, (-0.3, 0.55, 1.3))


def warung_sore():
    _warung("sore", (0.45, -1.35, 1.25), (0.05, 2.4, 1.3), 30, 5, (0.2, 0.9, 1.2), 0)


def warung_sore_dekat():
    _warung("sore", (0.7, -0.9, 1.35), (0.0, 2.4, 1.42), 50, 1.2, (0.4, 0.4, 1.3))


def seberang():
    _warung("malam", (0.15, -5.9, 1.35), (0.15, 1.0, 1.32), 33)


def _depan(isi, lapisan=True):
    _warung("malam", (0.05, -2.5, 1.3), (0.1, 1.5, 1.05), 33, 0, None, isi, 0.0, lapisan)


def malam_kosong():
    _depan(0, False)


def lapis_bangku0():
    _depan(0)


def lapis_bangku1():
    _depan(1)


def lapis_bangku2():
    _depan(2)


def pegang_bungkus():
    studio_light()
    bungkusan((0, 0, -0.045))
    camera((0, -0.9, 0.12), (0, 0, 0), 130)


def pegang_rokok():
    studio_light()
    rokok((-0.045, 0, 0), (0, math.pi / 2, 0))
    camera((0, -0.9, 0.05), (0, 0, 0), 300)


def malam_dekat():
    _warung("malam", (0.0, -0.95, 1.35), (0.15, 2.4, 1.38), 48, 1.2, (0.1, 0.2, 1.3), 2)


def insert_titipan():
    _warung("malam", (-0.06, -0.36, 1.0), (-0.05, 0.44, 0.5), 34, 2.2, (0, 0.42, 0.52), 2)


def kampung_kiri():
    _kampung(26, (-1.15, 4, 1.05), 0, None, -0.05, renteng=False)
    for x, y, r in ((-4.9, 7.4, 1.5), (-6.6, 6.6, 1.7), (-4.2, 9.0, 1.8)):
        rimbun((x, y, 1.7), r, (0.12, 0.29, 0.07), int(r * 10))
    for i in range(26):
        cyl((-3.15 - i * 0.13, 4.9, 0.55 + 0.03 * math.sin(i * 1.9)), 0.04, 1.15, mat("bambu kiri", (0.55, 0.42, 0.2), 0.6, 0.2, 20, vary=0.35))


def trotoar():
    _kampung(38, (-1.3, 4.2, 0.62), 2.5, (-0.95, 1.4, 0.3), 0.02, (-0.8, -1.3, 0.62), depan=False)


def tanah():
    """Tanah di depan bangku, dilihat menunduk."""
    world((0.42, 0.66, 0.98), 0.75)
    t = mat("tanah", (0.36, 0.30, 0.23), 0.95, 0.6, 14, vary=0.35)
    box((0, 0, -0.05), (4, 4, 0.1), t, bevel=0)
    g = random.Random(5)
    for i in range(130):
        s = 0.004 + g.random() ** 2 * 0.018
        ball((g.uniform(-0.6, 0.6), g.uniform(-0.8, 0.9), 0), (s, s * 1.3, s * 0.6), t if i % 3 else mat("krikil", (0.45, 0.43, 0.39), 0.9, 0.3, 30))
    for i in range(5):
        o = box((g.uniform(-0.45, 0.45), g.uniform(0.1, 0.75), 0.004), (0.05, 0.02, 0.002), mat("daun kering", (0.4, 0.22, 0.07), 0.8, 0.3, 30, vary=0.3), (g.random() * 0.3, 0.2, g.random() * 6), 0.001)
    sun((math.radians(48), math.radians(-12), math.radians(-38)), 4.2, (1, 0.86, 0.66))
    camera((0, -0.75, 1.15), (0, 0.12, 0), 34)


def meja_warung(waktu="siang"):
    kayu = wood("meja", (0.4, 0.22, 0.1), 0.5)
    world({"siang": (0.6, 0.7, 0.85), "sore": (0.85, 0.6, 0.45), "malam": (0.1, 0.12, 0.2)}[waktu], 0.6)
    for i in range(9):
        box((0, -0.8 + i * 0.2, -0.02), (3, 0.196, 0.04), kayu, bevel=0.005)
    a, c = {"siang": (46, (1, 0.92, 0.78)), "sore": (62, (1, 0.6, 0.32)), "malam": (30, (1, 0.7, 0.4))}[waktu]
    sun((math.radians(a), 0, math.radians(35)), 3.6, c, 0.06)


def lapis_meja():
    """Meja dan mi ayam di depan tokoh; latar transparan."""
    meja_warung()
    noodles((0, -0.1, 0))
    lathe([(0, 0), (0.03, 0), (0.036, 0.1), (0.032, 0.1), (0.028, 0.01), (0, 0.01)], mat("teh", (0.35, 0.13, 0.03), 0.1, coat=1), (0.24, 0.0, 0))
    camera((0, -0.95, 0.42), (0, 0.1, 0.36), 30)


def _mie_atas():
    meja_warung()
    noodles((0, 0, 0))


def layar_mie():
    _mie_atas()
    camera((0, -0.05, 0.5), (0, 0.0, 0.05), 48)


def insert_foto():
    """HP mengambil gambar mi: layar menampilkan mangkuk yang sama."""
    _mie_atas()
    awal = set(bpy.data.objects)
    phone("mie_layar.png", (0, 0), 0.0)
    m = mat("siluet", (0.10, 0.155, 0.2), 0.9)
    for i in range(4):
        z = -0.07 + i * 0.024
        tube([(0.11, z - 0.02, -0.03), (0.075, z, -0.012), (0.06, z, 0.012), (0.043, z + 0.002, 0.019)], 0.0105, m)
    tube([(0.13, -0.3, -0.06), (0.12, -0.16, -0.05), (0.11, -0.06, -0.035)], 0.045, m)
    r = Matrix.Translation((0.05, -0.1, 0.24)) @ Matrix.Rotation(0.42, 4, "X") @ Matrix.Rotation(-0.1, 4, "Z")
    bpy.context.view_layer.update()
    for o in set(bpy.data.objects) - awal:
        o.matrix_world = r @ o.matrix_world
    camera((0.0, -0.52, 0.62), (0.0, -0.02, 0.09), 40, 5, (0.05, -0.1, 0.24))


def _kaleng(n):
    meja_warung()
    k = mat("kaleng", (0.55, 0.56, 0.55), 0.35, 0.2, 14, metal=0.85, vary=0.35)
    lathe([(0, 0), (0.05, 0), (0.052, 0.004), (0.05, 0.02), (0.052, 0.045), (0.05, 0.07), (0.053, 0.088), (0.05, 0.09), (0.047, 0.086), (0.047, 0.006), (0, 0.006)], k)
    cyl((0, 0, 0.045), 0.0512, 0.05, mat("label", (0.72, 0.2, 0.12), 0.7, 0.2, 25, vary=0.35))
    for x, y, b, c in ((-0.022, 0.01, 0.28, 2.9), (0.018, 0.022, 0.24, 0.9), (0.0, -0.02, 0.2, 4.4), (0.026, -0.008, 0.3, -0.2))[:n]:
        rokok((x * 0.7, y * 0.7, 0.028), (0, b, c))
    camera((0.02, -0.36, 0.33), (0.0, 0.0, 0.065), 48, 4, (0, -0.02, 0.09))


def insert_kaleng3():
    _kaleng(3)


def insert_kaleng4():
    _kaleng(4)


def insert_kunci():
    """Kunci motor di bangku, helm di belakangnya."""
    meja_warung()
    besi = mat("besi kunci", (0.72, 0.7, 0.65), 0.28, metal=1)
    tube([(0.022 * math.cos(i * 0.55), 0.022 * math.sin(i * 0.55), 0.004) for i in range(12)], 0.0016, besi, True)
    box((0.05, -0.012, 0.006), (0.04, 0.026, 0.009), mat("kepala kunci", (0.03, 0.03, 0.035), 0.45), (0, 0, -0.25), 0.004)
    box((0.092, -0.023, 0.006), (0.05, 0.009, 0.0025), besi, (0, 0, -0.25), 0.001)
    box((-0.045, -0.022, 0.005), (0.055, 0.034, 0.006), mat("gantungan", (0.8, 0.28, 0.1), 0.4, 0.1, 40, coat=0.5), (0, 0, 0.4), 0.004)
    helm = mat("helm", (0.05, 0.2, 0.32), 0.18, coat=1, vary=0.1)
    ball((-0.03, 0.33, 0.11), (0.125, 0.14, 0.12), helm)
    box((-0.03, 0.205, 0.095), (0.18, 0.05, 0.07), mat("kaca helm", (0.02, 0.025, 0.03), 0.06, coat=1), bevel=0.02)
    cyl((-0.03, 0.33, 0.012), 0.122, 0.024, mat("karet helm", (0.03, 0.03, 0.03), 0.6), bevel=0.006)
    camera((0.03, -0.34, 0.29), (0.012, 0.1, 0.03), 38, 3.2, (0.03, 0, 0.0))


def insert_telur(telur=2):
    """Nasi bungkus dibuka: telur balado sebanyak `telur`."""
    meja_warung("sore")
    kertas = cloth((0, 0.18, 0.012), 0.4, 0.36, mat("kertas nasi", (0.5, 0.32, 0.15), 0.8, 0.3, 14, vary=0.2), 2.5, 0.004, (-math.pi / 2, 0, 0.12))
    nasi = mat("nasi", (0.9, 0.88, 0.8), 0.6)
    g = random.Random(3)
    ball((-0.01, 0.015, 0.005), (0.1, 0.085, 0.045), nasi)
    for i in range(520):
        a, r = g.random() * 6.28, g.random() ** 0.5
        ball((-0.01 + math.cos(a) * r * 0.1, 0.015 + math.sin(a) * r * 0.085, 0.006 + 0.046 * math.sqrt(max(0, 1 - r * r))), (0.0052, 0.0022, 0.0022), nasi, (0, 0, g.random() * 6))
    balado = mat("telur balado", (0.78, 0.27, 0.08), 0.22, 0.35, 45, vary=0.45, coat=0.8)
    for x, y, a in ((-0.036, -0.03, 0.5), (0.036, -0.024, -0.35))[:telur]:
        ball((x, y, 0.066), (0.027, 0.036, 0.026), balado, (0, 0, a), 0.0)
        for i in range(26):
            b, d = g.random() * 6.28, g.random()
            ball((x + math.cos(b) * d * 0.03, y + math.sin(b) * d * 0.036, 0.048 + 0.044 * math.sqrt(max(0, 1 - d * d))), (0.0045, 0.0032, 0.002), mat("cabai", (0.6, 0.06, 0.02), 0.3, coat=0.6), (0, 0, b))
    for i in range(4):
        cyl((0.075 - i * 0.004, 0.055 - i * 0.022, 0.04 + 0.004 * i), 0.021, 0.004, mat("timun", (0.55, 0.72, 0.32), 0.35, vary=0.1), (0.5, 0.3, 0))
    for i in range(3):
        box((-0.085 + i * 0.012, 0.06 - i * 0.012, 0.045 + 0.008 * i), (0.05, 0.04, 0.011), mat("tempe", (0.55, 0.33, 0.12), 0.7, 0.5, 45, vary=0.4), (0.2, 0.15, 0.3 * i), 0.004)
    camera((0.0, -0.36, 0.42), (0.0, 0.0, 0.03), 44, 5, (0, -0.03, 0.07))


def depan_siang():
    _warung("siang", (0.05, -2.5, 1.3), (0.1, 1.5, 1.05), 33)


def depan_sore():
    _warung("sore", (0.05, -2.5, 1.3), (0.1, 1.5, 1.05), 33)


def depan_sore_dekat():
    _warung("sore", (0.0, -0.95, 1.35), (0.15, 2.4, 1.38), 48, 1.2, (0.1, 0.2, 1.3))


def samping_sore():
    _warung("sore", (-1.5, 0.05, 1.2), (1.6, 0.95, 1.18), 32, 5, (0.6, 0.6, 1.2))


def samping_sore_dekat():
    _warung("sore", (-1.2, 0.0, 1.25), (1.2, 1.75, 1.36), 46, 1.4, (-0.3, 0.55, 1.3))


def insert_kopi():
    """Gelas kopi di bangku, dilihat dari atas oleh pemiliknya."""
    meja_warung()
    kaca = mat("kaca", (0.85, 0.92, 0.93), 0.04, coat=1)
    kaca.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.8
    lathe([(0, 0), (0.032, 0), (0.034, 0.004), (0.042, 0.1), (0.039, 0.1), (0.031, 0.008), (0, 0.008)], kaca)
    cyl((0, 0, 0.044), 0.0345, 0.068, mat("kopi", (0.055, 0.022, 0.01), 0.06, coat=1), bevel=0.002)
    lathe([(0.036, 0.0775), (0.0372, 0.0785), (0.036, 0.0795)], mat("buih", (0.35, 0.2, 0.1), 0.5, 0.3, 60))
    lathe([(0, 0.0), (0.05, 0.0), (0.075, 0.012), (0.076, 0.014), (0.05, 0.004), (0, 0.003)], mat("tatakan", (0.86, 0.86, 0.82), 0.15, coat=1), (0, 0, -0.001))
    camera((0.0, -0.27, 0.36), (0.0, 0.0, 0.055), 50, 5, (0, -0.02, 0.09))


def pegang_koin():
    studio_light()
    k = mat("koin", (0.78, 0.78, 0.8), 0.28, metal=1)
    cyl((0, 0, 0), 0.05, 0.007, k, (1.15, 0.2, 0), 0.002)
    lathe([(0.041, 0.0), (0.043, 0.0012), (0.045, 0.0)], k, (0, 0, 0)).rotation_euler = (1.15, 0.2, 0)
    camera((0, -0.9, 0.1), (0, 0, 0), 190)


def insert_telur1():
    insert_telur(1)


def insert_nasi0():
    insert_telur(0)


def pegang_telur():
    """Satu telur balado, untuk dipindahkan."""
    studio_light()
    g = random.Random(4)
    ball((0, 0, 0), (0.036, 0.03, 0.027), mat("telur balado", (0.78, 0.27, 0.08), 0.22, 0.35, 45, vary=0.45, coat=0.8), (0, 0.2, 0))
    for i in range(34):
        a, b = g.random() * 6.28, g.uniform(-0.2, 1.4)
        ball((math.cos(a) * math.cos(b) * 0.036, math.sin(a) * math.cos(b) * 0.03, math.sin(b) * 0.027), (0.0045, 0.0032, 0.002), mat("cabai", (0.6, 0.06, 0.02), 0.3, coat=0.6), (0, 0, a))
    camera((0, -0.7, 0.55), (0, 0, 0), 190)


def insert_surat():
    """Surat PHK di atas map, dengan kartu pegawai di sebelahnya."""
    meja_warung("malam")
    box((0.01, 0.0, 0.002), (0.25, 0.345, 0.004), mat("map", (0.55, 0.36, 0.16), 0.8, 0.1, 30, vary=0.1), (0, 0, 0.05), 0.001)
    textured(0.21, 0.297, "surat.png", (0, 0, 0.0055), (0, 0, 0.02), rough=0.9)
    light((-0.5, -0.4, 0.9), (0, 0, 0), 9, 0.35, (1, 0.86, 0.66))
    camera((0.0, -0.13, 0.5), (0.0, 0.028, 0.0), 47, 8)


def insert_chatibu1():
    _hp("chatibu1.png")


def insert_chatibu2():
    _hp("chatibu2.png")


def insert_riwayat():
    _hp("riwayat.png")


def insert_chatteman():
    _hp("chatteman.png")


def insert_chattunggu():
    _hp("chattunggu.png")


def insert_chatkabar():
    _hp("chatkabar.png")


def dinding_kos():
    """Dinding kamar dan paku gantungan, cahaya pagi dari jendela."""
    world((0.75, 0.8, 0.95), 0.35)
    box((0, 0.3, 1.3), (4, 0.1, 3), mat("tembok kos", (0.42, 0.55, 0.5), 0.9, 0.18, 9, vary=0.16), bevel=0)
    box((0, 0.24, 0.12), (4, 0.03, 0.24), wood("lis kos", (0.3, 0.18, 0.1), 0.6))
    cyl((0, 0.2, 2.18), 0.012, 0.13, mat("paku", (0.3, 0.3, 0.32), 0.3, metal=1), (math.pi / 2, 0, 0))
    textured(0.27, 0.365, "kalender.png", (-0.47, 0.245, 1.92), (math.pi / 2, 0, 0), rough=0.8)
    hitam = mat("kusen", (0.1, 0.07, 0.05), 0.8)
    for x in (-1.75, -1.2, -0.65):
        box((x, -2.0, 2.6), (0.05, 0.05, 1.5), hitam)
    for z in (1.9, 2.6, 3.3):
        box((-1.2, -2.0, z), (1.15, 0.05, 0.05), hitam)
    sun((math.radians(62), 0, math.radians(-28)), 4.0, (1, 0.8, 0.55), 0.01)
    camera((0, -2.6, 1.45), (0, 0.3, 1.45), 42)


def insert_pigura():
    """Foto anak Ibu di rak, dengan piring kosong yang tetap disiapkan."""
    meja_warung("sore")
    for i in range(12):
        box((-0.55 + i * 0.1, 0.32, 0.4), (0.097, 0.02, 0.9), mat("papan", (0.5, 0.32, 0.17), 0.7, 0.3, 7, vary=0.35, stretch=(9, 9, 1)), bevel=0.004)
    f = mat("pigura", (0.86, 0.6, 0.2), 0.45)
    box((0.0, 0.2, 0.155), (0.235, 0.018, 0.3), f, (-0.16, 0, 0.08), 0.008)
    textured(0.185, 0.25, "anak.png", (0.0008, 0.1885, 0.157), (math.pi / 2 - 0.16, 0, 0.08), rough=0.35)
    lathe([(0, 0.004), (0.05, 0.004), (0.06, 0.008), (0.092, 0.018), (0.094, 0.02), (0.06, 0.012), (0, 0.008)], mat("piring", (0.86, 0.86, 0.82), 0.12, coat=1), (0.03, 0.0, 0))
    metal = mat("sendok", (0.8, 0.8, 0.8), 0.18, metal=1)
    tube([(0.075, -0.075, 0.018), (0.06, -0.02, 0.014), (0.05, 0.03, 0.014)], 0.0032, metal)
    ball((0.046, 0.045, 0.014), (0.014, 0.02, 0.004), metal)
    camera((0.03, -0.66, 0.3), (0.0, 0.08, 0.13), 44, 3.2, (0, 0.19, 0.16))


def _jalan(isi, waktu="sore", balik=False, loc=(0, -1.6, 1.0), target=(0, 9, 0.58), lens=27, blur=0.0, focus=None, gang=True):
    """Jalan kampung dilihat memanjang. isi: "kosong", "air" (genangan), "lubang" (airnya surut), "tambal"."""
    d = -1 if balik else 1
    langit, terang, rot, kuat, warna = {
        "sore": ((0.50, 0.66, 0.92), 0.8, (58, 0, -62), 4.2, (1, 0.62, 0.34)),
        "pagi": ((0.55, 0.72, 0.95), 0.8, (55, 0, 48), 3.4, (1, 0.9, 0.76)),
        "siang": ((0.42, 0.66, 0.98), 0.8, (42, 0, -35), 4.2, (1, 0.9, 0.74))}[waktu]
    world(langit, terang)
    aspal = mat("aspal", (0.17, 0.165, 0.165), 0.88, 0.6, 60, vary=0.3)
    tanah = mat("tanah", (0.40, 0.32, 0.23), 0.95, 0.5, 14, vary=0.3)
    beton = mat("semen", (0.47, 0.45, 0.41), 0.9, 0.3, 12, vary=0.22)
    ly, rad = 2.1, 0.62  # pusat dan jari-jari lubang
    x0, x1, y0, y1 = -1.05, 1.05, ly - 1.05, ly + 1.05
    if isi in ("air", "lubang"):
        n = 220
        v, f, g = [], [], random.Random(11)
        ph = [g.random() * 6.28 for _ in range(6)]
        for j in range(n + 1):
            for i in range(n + 1):
                x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * j / n
                r, a = math.hypot(x, (y - ly) * 1.0), math.atan2(y - ly, x)
                tepi = rad * (1 + 0.1 * math.sin(3 * a + ph[0]) + 0.07 * math.sin(5 * a + ph[1]) + 0.045 * math.sin(11 * a + ph[2]) + 0.02 * math.sin(23 * a + ph[3]))
                q = max(0.0, min(1.0, (tepi - r) / 0.09))
                z = -0.34 * q * q * (3 - 2 * q) - 0.05 * max(0.0, min(1.0, (tepi + 0.16 - r) / 0.16)) * (1 if r < tepi + 0.16 else 0)
                z += 0.012 * math.sin(17 * x + ph[4]) * math.sin(19 * y + ph[5]) * q
                v.append((x, y, z))
        for j in range(n):
            for i in range(n):
                k = j * (n + 1) + i
                f.append((k, k + 1, k + n + 2, k + n + 1))
        me = bpy.data.meshes.new("lubang")
        me.from_pydata(v, [], f)
        o = bpy.data.objects.new("lubang", me)
        scene.collection.objects.link(o)
        done(o, aspal, True)
        o.data.materials.append(mat("lubang dalam", (0.13, 0.085, 0.055), 0.95, 0.8, 25, vary=0.4))
        for p in o.data.polygons:
            if v[p.vertices[0]][2] < -0.075:
                p.material_index = 1
        for a, b, c, e in ((-1.8, x0, -8, 60), (x1, 1.8, -8, 60), (x0, x1, -8, y0), (x0, x1, y1, 60)):
            box(((a + b) / 2, (c + e) / 2, -0.05), (b - a, e - c, 0.1), aspal, bevel=0)
        air = mat("air", (0.62, 0.56, 0.5) if isi == "air" else (0.16, 0.12, 0.09), 0.04, 0.05, 5, metal=0.75, coat=1)
        box((0, ly, -0.026 if isi == "air" else -0.31), (1.7, 1.7, 0.004), air, bevel=0)
        for i in range(46):
            a, r = g.random() * 6.28, rad * (1.12 + g.random() * 0.45)
            s = 0.008 + g.random() ** 2 * 0.03
            ball((math.cos(a) * r, ly + math.sin(a) * r, s * 0.2), (s, s * 1.3, s * 0.8), aspal if i % 3 else beton)
    else:
        box((0, 26, -0.05), (3.6, 68, 0.1), aspal, bevel=0)
    if isi == "tambal":
        g = random.Random(11)
        k = 26
        pts = [(rad * 1.3 * (1 + 0.1 * math.sin(3 * a + 1) + 0.06 * g.random()) * math.cos(a), ly + rad * 1.3 * (1 + 0.08 * math.sin(4 * a)) * math.sin(a)) for a in (i / k * 6.283 for i in range(k))]
        me = bpy.data.meshes.new("tambal")
        me.from_pydata([(x, y, 0.0) for x, y in pts] + [(x * 0.96, ly + (y - ly) * 0.96, 0.028) for x, y in pts], [], [tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)])
        o = bpy.data.objects.new("tambal", me)
        scene.collection.objects.link(o)
        done(o, mat("tambalan", (0.40, 0.375, 0.34), 0.95, 1.0, 40, vary=0.35))
    for s in (-1, 1):
        box((s * 10.9, 26, -0.09), (18.2, 70, 0.08), tanah, bevel=0)
    for s in (-1, 1):
        box((s * 1.87, 26, 0.0), (0.14, 68, 0.1), beton, bevel=0.015)
    # kiri: rumah kuning dan pagar bambu; kanan: tembok biru, warung bertenda, tiang listrik
    kusen = mat("kusen", (0.20, 0.36, 0.33), 0.55, 0.1, 30, vary=0.15)
    kaca = mat("kaca", (0.03, 0.05, 0.06), 0.12)
    bambu = mat("bambu", (0.55, 0.42, 0.2), 0.6, 0.2, 20, vary=0.35)
    genting = [mat(f"genting{i}", c, 0.85, 0.25, 25, vary=0.3) for i, c in enumerate(((0.52, 0.18, 0.09), (0.45, 0.15, 0.08), (0.58, 0.23, 0.12)))]

    def rumah(s, y, pj, tembok, tinggi=2.7):
        x = s * 4.4
        box((x, y, tinggi / 2), (2.6, pj, tinggi), mat("tembok", tembok, 0.85, 0.12, 9, vary=0.12), bevel=0.01)
        box((x, y, 0.3), (2.66, pj + 0.04, 0.6), mat("plint", (0.24, 0.40, 0.36), 0.8, 0.12, 12, vary=0.2), bevel=0.01)
        m = s * 3.08
        for dy in (-pj * 0.3, pj * 0.3):
            box((m, y + dy, 1.6), (0.08, 0.95, 1.05), kusen, bevel=0.02)
            box((m - s * 0.03, y + dy, 1.6), (0.06, 0.8, 0.9), kaca, bevel=0.01)
        box((m, y, 1.05), (0.08, 0.85, 2.1), kusen, bevel=0.02)
        for j in range(5):
            for i in range(int(pj / 0.2) + 3):
                cyl((s * (2.85 + j * 0.3), y - pj / 2 - 0.2 + i * 0.2, tinggi - 0.02 + j * 0.18), 0.1, 0.36, genting[(i * 7 + j * 5) % 3], (0, math.pi / 2 - s * 0.54, 0))

    rumah(-d, 5.2, 4.4, (0.86, 0.70, 0.42))
    rumah(-d, 13.5, 5.0, (0.74, 0.50, 0.40))
    rumah(d, 11.2, 4.6, (0.45, 0.62, 0.68))
    rumah(d, 19.0, 5.0, (0.80, 0.74, 0.60))
    rumah(-d, 22.0, 5.0, (0.55, 0.66, 0.5))
    # warung bertenda merah putih, tempat Farhan menunggu
    papan = wood("papan", (0.42, 0.24, 0.11), 0.6)
    box((d * 4.0, 5.6, 1.2), (1.8, 2.8, 2.4), papan, bevel=0.01)
    box((d * 2.95, 5.6, 0.5), (0.35, 2.7, 1.0), papan, bevel=0.02)
    box((d * 2.95, 5.6, 1.02), (0.45, 2.8, 0.06), kusen, bevel=0.01)
    for i in range(10):
        box((d * 2.75, 4.35 + i * 0.28, 2.38), (1.5, 0.28, 0.03), mat("terpal", ((0.75, 0.13, 0.1), (0.92, 0.9, 0.84))[i % 2], 0.8, 0.1, 40), (0, d * 0.28, 0), bevel=0)
        cloth((d * 2.03, 4.35 + i * 0.28, 2.19), 0.28, 0.2, mat("terpal2", ((0.75, 0.13, 0.1), (0.92, 0.9, 0.84))[i % 2], 0.8, 0.1, 40), 0.5, 0.008, (0, 0, math.pi / 2))
    for i in range(24):
        cyl((-d * 2.35, 7.9 + i * 0.13, 0.5 + 0.03 * math.sin(i * 2.1)), 0.04, 1.05, bambu)
    for i in range(22):
        cyl((d * 2.3, 0.2 + i * 0.13, 0.5 + 0.03 * math.sin(i * 1.7)), 0.04, 1.05, bambu)
    for z in (0.3, 0.8):
        cyl((d * 2.26, 1.6, z), 0.025, 3.0, bambu, (math.pi / 2, 0, 0))
    tiang(d * 2.2, 8.4)
    tiang(-d * 2.2, 17.5)
    for x, y, sc in ((-2.45, 2.6, 1.0), (-2.5, 4.1, 1.15), (-2.45, 6.6, 0.95), (2.45, 9.6, 1.1), (2.45, 13.0, 1.1), (-2.5, 12.0, 1.1)):
        plant((d * x, y, 0), sc, 8)
    for x, y, z, r, c in ((-5.6, 10.0, 3.9, 1.9, 1), (5.8, 8.6, 4.0, 2.0, 2), (5.4, 1.6, 2.7, 1.8, 3), (-5.2, 18.0, 4.2, 2.2, 4), (5.4, 16.0, 4.3, 2.1, 5), (-1.6, 34.0, 3.4, 2.8, 6), (2.4, 36.0, 3.6, 3.0, 7), (-5.8, 0.6, 2.8, 1.8, 8)):
        rimbun((d * x, y, z), r, (0.13, 0.30, 0.07), c)
    jemuran(-d * 2.7, 8.6, 2.0, 0.5, 0.7, (0.75, 0.25, 0.2))
    jemuran(-d * 2.75, 9.4, 2.0, 0.5, 0.7, (0.86, 0.85, 0.8))
    g = random.Random(6)
    for i in range(110):
        s = 0.006 + g.random() ** 2 * 0.02
        ball((g.choice((-1, 1)) * g.uniform(1.0, 2.2), g.uniform(-2, 7), 0.0), (s, s * 1.3, s * 0.6), beton if i % 2 else tanah)
    sun(tuple(math.radians(a) for a in rot), kuat, warna)
    camera(loc, target, lens, blur, focus)


def jalan_air():
    _jalan("air")


def jalan_air_dekat():
    _jalan("air", loc=(0, -1.0, 0.75), target=(0, 6, 0.45), lens=30)


def jalan_datang():
    _jalan("kosong", balik=True)


def jalan_lubang():
    _jalan("lubang", "pagi")


def jalan_lubang_sore():
    _jalan("lubang")


def jalan_tambal():
    _jalan("tambal", "siang")


def insert_genangan():
    _jalan("air", loc=(0, -0.2, 1.5), target=(0, 1.98, 0.02), lens=33)


def insert_lubang():
    _jalan("lubang", "pagi", loc=(0, -0.2, 1.5), target=(0, 1.98, 0.02), lens=33)


def _motor(cat, pita):
    """Motor bebek dari depan, latar transparan; pengendara digambar terpisah di belakangnya."""
    scene.render.film_transparent = True
    world((0.9, 0.85, 0.8), 0.9)
    bodi, garis = mat("cat motor", cat, 0.25, coat=1), mat("pita motor", pita, 0.3, coat=1)
    karet, besi = mat("ban", (0.03, 0.03, 0.033), 0.8, 0.3, 40), mat("besi", (0.7, 0.7, 0.7), 0.25, metal=1)
    hitam = mat("plastik", (0.05, 0.05, 0.055), 0.5)
    cyl((0, 0, 0.28), 0.28, 0.1, karet, (0, math.pi / 2, 0), 0.035)
    cyl((0, 0, 0.28), 0.17, 0.106, besi, (0, math.pi / 2, 0), 0.01)
    ball((0, -0.02, 0.44), (0.085, 0.27, 0.17), bodi)
    for s in (-1, 1):
        cyl((s * 0.085, 0.03, 0.45), 0.02, 0.5, besi)
        # sayap pelindung kaki
        pts = [(0.03, -0.1, 0.96), (0.2, -0.04, 0.97), (0.29, 0.04, 0.78), (0.3, 0.1, 0.55), (0.22, 0.14, 0.33), (0.11, 0.1, 0.36), (0.09, -0.06, 0.6)]
        me = bpy.data.meshes.new("sayap")
        me.from_pydata([(s * x, y, z) for x, y, z in pts] + [(s * 0.16, -0.08, 0.66)], [], [(i, (i + 1) % 7, 7) for i in range(7)])
        o = bpy.data.objects.new("sayap", me)
        scene.collection.objects.link(o)
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.03
        done(o, bodi)
        tube([(s * 0.11, -0.125, 0.88), (s * 0.2, -0.115, 0.72), (s * 0.235, -0.03, 0.5)], 0.02, garis)
        cyl((s * 0.27, 0.05, 1.03), 0.021, 0.18, hitam, (0, math.pi / 2, 0), 0.006)
        cyl((s * 0.375, 0.05, 1.03), 0.03, 0.03, hitam, (0, math.pi / 2, 0), 0.008)
        tube([(s * 0.23, 0.03, 1.05), (s * 0.27, 0.03, 1.16), (s * 0.33, 0.03, 1.24)], 0.009, hitam)
        ball((s * 0.35, 0.02, 1.27), (0.075, 0.02, 0.05), hitam)
        ball((s * 0.155, -0.1, 0.93), (0.045, 0.04, 0.03), mat("sein", (0.95, 0.4, 0.05), 0.2, coat=1))
        tube([(s * 0.26, 0.0, 1.0), (s * 0.33, -0.05, 0.985), (s * 0.38, -0.05, 0.98)], 0.007, besi)
    box((0, -0.06, 0.8), (0.16, 0.1, 0.34), bodi, (0.15, 0, 0), 0.03)
    box((0, -0.115, 0.71), (0.2, 0.012, 0.075), hitam, (0.1, 0, 0), 0.004)
    ball((0, 0.0, 1.04), (0.17, 0.12, 0.1), bodi)
    ball((0, -0.085, 1.045), (0.1, 0.06, 0.065), besi)
    lampu = mat("lampu", (1, 0.95, 0.8), 0.1, coat=1)
    b = lampu.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (1, 0.93, 0.72, 1), 1.1
    ball((0, -0.11, 1.045), (0.082, 0.045, 0.052), lampu)
    box((0, 0.6, 0.55), (0.24, 0.9, 0.22), hitam, bevel=0.05)
    for s in (-1, 1):
        cyl((s * 0.2, 0.45, 0.3), 0.022, 0.16, hitam, (0, math.pi / 2, 0))
    sun((math.radians(52), 0, math.radians(-35)), 3.4, (1, 0.9, 0.78), 0.05)
    light((1.6, -2.4, 1.8), (0, 0, 0.7), 40, 1.5, (0.8, 0.88, 1))
    camera((0, -4, 1.25), (0, 0, 0.67), 94)


def pegang_motor():
    _motor((0.06, 0.36, 0.22), (0.95, 0.75, 0.1))


def pegang_motor_raka():
    _motor((0.86, 0.82, 0.74), (0.75, 0.1, 0.08))


SCENES = {f.__name__: f for f in (jalan_air, jalan_air_dekat, jalan_datang, jalan_lubang, jalan_lubang_sore, jalan_tambal, insert_genangan, insert_lubang, pegang_motor, pegang_motor_raka, depan_siang, depan_sore, depan_sore_dekat, samping_sore, samping_sore_dekat, insert_kopi, pegang_koin, insert_telur1, insert_nasi0, pegang_telur, insert_surat, insert_chatibu1, insert_chatibu2, insert_riwayat, insert_chatteman, insert_chattunggu, insert_chatkabar, dinding_kos, warung_siang, warung_siang_dekat, warung_sore, warung_sore_dekat, seberang, malam_kosong, lapis_bangku0, lapis_bangku1, lapis_bangku2, pegang_bungkus, pegang_rokok, malam_dekat, insert_titipan, kampung_kiri, trotoar, tanah, lapis_meja, layar_mie, insert_foto, insert_kaleng3, insert_kaleng4, insert_kunci, insert_telur, insert_pigura, kampung, kampung_brosur, kampung_tiang, kampung_dekat, bus, insert_darto, insert_ricecooker, insert_tiket, insert_iklan, insert_tawar, insert_tawar2, insert_cod, insert_amplop, insert_uang, insert_mamabus, pegang_ricecooker, pegang_amplop, puskes, puskes_turun, pasien_kompor, pasien_batuk, pasien_ayam, puskes_dapur, puskes_sepi, loket, insert_kulkas, insert_antre, insert_dering, insert_chat2, pegang_ayam1, pegang_pancibuka, insert_ayam1, insert_ayam2, pegang_ayam, pegang_bubur, insert_sop, insert_rendang, insert_bubur, insert_ketik, insert_panggilan, pegang_sop, pegang_rendang, pegang_tumpuk, pegang_panci, teras, kamar, dapur, insert_mi, insert_obat, insert_buku, insert_chat, insert_kontrol, insert_mentah, pegang_buku, pegang_pulpen, pegang_hp, pegang_sutil)}
ANGLE = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0
teras(ANGLE) if NAME == "teras" else SCENES[NAME]()
held = NAME.startswith("pegang_")
lapis = NAME.startswith("lapis_")  # lapisan depan: seukuran layar, latar transparan
scene.render.film_transparent = scene.render.film_transparent or lapis
r = scene.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y = (700, 700) if held else (1188, 2112)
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
r.image_settings.color_mode = "RGBA" if held or lapis else "RGB"
r.filepath = OUT
bpy.ops.render.render(write_still=True)
print("SELESAI", NAME)
