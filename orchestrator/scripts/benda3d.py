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


def teras(angle=0.0, rumah=False):
    """Teras kos sore: pintu kayu yang bisa dibuka (angle derajat), jendela terali, jemuran, sandal, galon.
    rumah=True: teras rumah Mama, pagi, tembok krem, pintu biru, banyak pot, tanpa jemuran."""
    world((0.55, 0.68, 0.9), 0.55)
    tiles(4.8, 4.0, 0.4, mat("keramik", (0.42, 0.2, 0.13) if rumah else (0.52, 0.42, 0.34), 0.28, 0.05, 12, vary=0.22), mat("nat", (0.2, 0.17, 0.15), 0.9), y0=0.2)
    wall = mat("tembok", (0.72, 0.56, 0.36) if rumah else (0.38, 0.55, 0.47), 0.88, 0.18, 9, vary=0.2)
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
    box((-0.75, 3.1, 0.16), (1.2, 0.75, 0.24), mat("kasur", (0.42, 0.2, 0.09) if rumah else (0.12, 0.22, 0.45), 0.95, 0.3, 40), bevel=0.05)
    box((-1.0, 3.53, 1.65), (0.42, 0.02, 0.56), mat("poster", (0.12, 0.35, 0.25) if rumah else (0.75, 0.45, 0.15), 0.6), bevel=0.002)
    bulb((-0.9, 2.6, 2.35), 26, (1, 0.74, 0.46), 0.07)
    skirt = mat("plint", (0.32, 0.13, 0.09) if rumah else (0.22, 0.32, 0.28), 0.8, 0.2, 14, vary=0.35)
    box(((-3 + left) / 2, 1.49, 0.22), (left + 3, 0.03, 0.44), skirt, bevel=0.004)
    box(((3 + right) / 2, 1.49, 0.22), (3 - right, 0.03, 0.44), skirt, bevel=0.004)
    w = wood("daun_pintu", (0.07, 0.2, 0.3)) if rumah else wood()
    leaf = [box((-0.95, 1.47, 1.05), (0.86, 0.06, 2.1), w)]
    for dz in (0.55, 1.5):
        leaf.append(box((-0.95, 1.43, dz), (0.6, 0.03, 0.66), wood("panel", (0.05, 0.15, 0.23) if rumah else (0.24, 0.115, 0.05)), bevel=0.02))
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
    if rumah:
        for x, y, c, n in ((1.72, 1.1, 1.3, 9), (1.25, 1.2, 0.8, 7), (0.45, 1.22, 0.95, 8), (-1.75, 1.15, 1.1, 8), (0.02, 1.25, 0.6, 6)):
            plant((x, y, 0), c, n)
        for x in (0.2, 1.75):  # pot gantung
            tube([(x, 1.3, 3.0), (x, 1.3, 2.42)], 0.005, mat("tali", (0.3, 0.25, 0.2), 0.8))
            plant((x, 1.3, 2.2), 0.62, 7)
        box((-0.95, 1.12, 0.008), (0.8, 0.42, 0.016), mat("keset", (0.3, 0.2, 0.1), 1.0, 0.6, 90, vary=0.4))
        sandal((-1.62, 0.85, 0), 0.2, (0.5, 0.12, 0.3))
    else:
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


def insert_obatjatuh():
    """Kantong obat, strip, dan kartu kontrol jatuh di lantai teras Mama."""
    world((0.6, 0.62, 0.66), 0.4)
    m = mat("keramik", (0.42, 0.2, 0.13), 0.3, 0.05, 12, vary=0.22)
    box((0, 0, -0.03), (3, 3, 0.04), mat("nat", (0.2, 0.17, 0.15), 0.9), bevel=0)
    for i in range(-3, 4):
        for j in range(-3, 4):
            box((i * 0.3 + 0.06, j * 0.3 + 0.1, -0.008), (0.294, 0.294, 0.016), m, bevel=0.003)
    light((-0.9, 0.7, 1.1), (0, 0, 0), 22, 0.35, (1, 0.9, 0.76))
    light((1.2, -0.6, 1.0), (0, 0, 0), 6, 0.8, (0.7, 0.8, 1))
    textured(0.15, 0.2, "kontrol.png", (0.045, 0.075, 0.003), (0, 0, -0.3), rough=0.7, curl=0.004)
    textured(0.13, 0.163, "kantong.png", (-0.045, -0.045, 0.012), (0, 0, 0.22), 0.008, 0.0006, 0.45)
    foil = mat("foil", (0.82, 0.82, 0.84), 0.28, 0.35, 90, metal=0.9)
    for ox, oy, r in ((0.085, -0.085, 0.5), (0.06, -0.15, -0.35)):
        box((ox, oy, 0.004), (0.11, 0.045, 0.003), foil, (0, 0, r), 0.001)
        c, sn = math.cos(r), math.sin(r)
        for i in range(5):
            for j in range(2):
                x, y = (i - 2) * 0.02, (j - 0.5) * 0.02
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.007, location=(ox + x * c - y * sn, oy + x * sn + y * c, 0.0055))
                bpy.context.object.scale = (1, 1, 0.55)
                done(bpy.context.object, mat("pil", (0.9, 0.55, 0.5), 0.25, coat=1), True)
    camera((0.0, -0.3, 0.6), (0.0, -0.01, 0.0), 44, 6)


def insert_kartuisi():
    """Kartu kontrol, kolom pendamping sudah diisi Tevin."""
    table()
    textured(0.18, 0.24, "kontrol2.png", (-0.005, 0.0, 0.003), (0, 0, 0.07), rough=0.7, curl=0.003)
    pen((0.075, -0.1, 0.012), (math.pi / 2 - 0.05, 0, -0.5))
    camera((0.0, -0.22, 0.5), (0.0, -0.012, 0.0), 46, 6)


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


def sheet(w, h, z, m, folds, edge=0.0, n=170):
    """Kain rebah dilihat dari atas; folds = [(arah, rapat, tinggi, geser)]."""
    v, f = [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = (i / n - 0.5) * w, (j / n - 0.5) * h
            k = sum(a * (0.5 + 0.5 * math.sin((x * math.cos(d) + y * math.sin(d)) * r + s + 1.3 * math.sin(x * 3.1 + y * 2.3 + s))) ** 3 for d, r, a, s in folds)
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
    sheet(1.5, 1.2, 0, mat("selimut", (0.5, 0.17, 0.13), 0.98, 0.35, 45, vary=0.15), [(0.25, 8, 0.05, 1), (2.8, 9, 0.045, 3), (1.5, 6, 0.03, 0)], 0.008)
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


def pegang_garpu(isi=True):
    """Garpu dengan mi melilit; gagang di tengah gambar."""
    studio_light()
    metal = mat("garpu", (0.8, 0.8, 0.82), 0.18, metal=1)
    tube([(0, 0, -0.13), (0, 0, 0.0), (0, 0, 0.08), (0, 0, 0.11)], 0.0045, metal)
    box((0, 0, 0.125), (0.045, 0.008, 0.03), metal, bevel=0.004)
    for i in range(4):
        tube([(-0.018 + i * 0.012, 0, 0.135), (-0.018 + i * 0.012, 0, 0.165), (-0.018 + i * 0.012, 0, 0.19)], 0.0028, metal)
    ms = [mat(f"mi{i}", c, 0.28, coat=0.5) for i, c in enumerate(((0.72, 0.38, 0.09), (0.8, 0.48, 0.14), (0.62, 0.3, 0.06)))]
    for i in range(34 if isi else 0):
        z, w = 0.15 + rnd.uniform(-0.028, 0.03), 0.04 * rnd.uniform(0.75, 1.1)
        tube([(w * math.cos(a), 0.03 * math.sin(a), z + 0.008 * math.sin(a * 2 + i)) for a in [k * 0.785 for k in range(8)]], 0.0042, ms[i % 3], True)
    for i in range(7 if isi else 0):
        x = -0.035 + i * 0.012
        d = rnd.uniform(0.05, 0.1)
        tube([(x, -0.02, 0.14), (x + 0.008, -0.026, 0.14 - d * 0.5), (x - 0.004, -0.022, 0.14 - d)], 0.0042, ms[i % 3])
    camera((0, -1.3, 0.0), (0, 0, 0.0), 95)


def pegang_garpu_kosong():
    pegang_garpu(False)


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


def pegang_kartu():
    studio_light()
    textured(0.15, 0.2, "kontrol.png", (0, 0, 0), (math.pi / 2, 0, 0), rough=0.7, curl=0.004)
    camera((0, -0.9, 0.02), (0, 0, 0), 120)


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
    for i in range(2600):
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
    ball(loc, (r * 0.78, r * 0.62, r * 0.54), mat("rimbun dalam", tuple(c * 0.35 for c in color), 0.9))


# ---------- kampung malam dan rumah nenek ----------
def kabut(y, kuat, w=60, h=9, warna=(0.10, 0.17, 0.34), seed=0.0):
    """Lapis kabut tipis tegak lurus jalan; lebih tebal di dekat tanah."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, y, h / 2 - 0.2), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object
    o.scale = (w, h, 1)
    m = bpy.data.materials.new("kabut")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out, mix, tr, em = (n.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeEmission"))
    em.inputs[0].default_value, em.inputs[1].default_value = (*warna, 1), 1.0
    co, sep, mul, inv, pw, nz, mp = (n.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeTexNoise", "ShaderNodeMapping"))
    mp.inputs["Location"].default_value, mp.inputs["Scale"].default_value = (seed, seed * 2, 0), (14, 3, 1)
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.2, 4
    inv.operation, inv.inputs[0].default_value = "SUBTRACT", 1.0
    pw.operation, pw.inputs[1].default_value = "POWER", 1.8
    mul.operation = "MULTIPLY"
    l.new(co.outputs["Generated"], sep.inputs[0])
    l.new(sep.outputs["Y"], inv.inputs[1])
    l.new(inv.outputs[0], pw.inputs[0])
    l.new(co.outputs["Generated"], mp.inputs[0])
    l.new(mp.outputs[0], nz.inputs["Vector"])
    l.new(pw.outputs[0], mul.inputs[0])
    l.new(nz.outputs[0], mul.inputs[1])
    k = n.new("ShaderNodeMath")
    k.operation, k.inputs[1].default_value = "MULTIPLY", kuat * 2
    l.new(mul.outputs[0], k.inputs[0])
    l.new(k.outputs[0], mix.inputs[0])
    l.new(tr.outputs[0], mix.inputs[1])
    l.new(em.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs[0])
    o.data.materials.append(m)


def buah_nangka(loc, s=0.2, tidur=False, sudut=0.0, seed=0):
    """Nangka utuh: elips berduri tumpul, dengan tangkai."""
    g = random.Random(seed)
    v, f = [], []
    n = 520
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a = i * 2.39996
        r = math.sqrt(1 - z * z)
        d = Vector((r * math.cos(a), r * math.sin(a), z))
        u = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
        w = d.cross(u)
        k = len(v)
        for j in range(6):
            q = (d * 0.985 + (u * math.cos(j * 1.0472) + w * math.sin(j * 1.0472)) * 0.085)
            v.append(tuple(q))
        v.append(tuple(d * (1.05 + 0.02 * g.random())))
        f += [(k + j, k + (j + 1) % 6, k + 6) for j in range(6)]
    me = bpy.data.meshes.new("nangka")
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new("nangka", me)
    scene.collection.objects.link(o)
    kulit = mat("kulit nangka", (0.36, 0.40, 0.10), 0.7, 0.2, 9, vary=0.45)
    done(o, kulit)
    rot = Matrix.Rotation(sudut, 4, "Y") @ (Matrix.Rotation(math.pi / 2, 4, "Y") if tidur else Matrix.Identity(4))
    m = Matrix.Translation(loc) @ rot @ Matrix.Diagonal((s * 0.72, s * 0.72, s, 1))
    o.matrix_world = m
    dalam = ball((0, 0, 0), (1, 1, 1), kulit)
    dalam.matrix_world = m @ Matrix.Scale(0.97, 4)
    t = cyl((0, 0, 0), 0.09, 0.4, mat("tangkai", (0.25, 0.16, 0.07), 0.8, 0.3, 30, vary=0.3))
    t.matrix_world = m @ Matrix.Translation((0, 0, 1.12))


def genangan(x, y, a, b):
    """Air tergenang: datar, tepinya tak beraturan, memantulkan langit."""
    n = 40
    v = [(x, y, 0.0125)]
    for i in range(n):
        t = i * 2 * math.pi / n
        k = 1 + 0.16 * math.sin(3 * t + x * 5) + 0.10 * math.sin(5 * t + y * 3)
        v.append((x + a * k * math.cos(t), y + b * k * math.sin(t), 0.0125))
    me = bpy.data.meshes.new("genangan")
    me.from_pydata(v, [], [(0, i + 1, (i + 1) % n + 1) for i in range(n)])
    o = bpy.data.objects.new("genangan", me)
    scene.collection.objects.link(o)
    done(o, mat("genangan", (0.035, 0.035, 0.04), 0.08))


def bulan_purnama(loc, r, kuat=1.5):
    """Bulan bertekstur dengan pendar lembut di sekelilingnya."""
    m = emit((0.80, 0.87, 1.0), kuat)
    n, l = m.node_tree.nodes, m.node_tree.links
    co, nz, rp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.7, 5
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = 0.40, 0.62
    rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (0.42, 0.50, 0.66, 1), (0.86, 0.92, 1.0, 1)
    l.new(co.outputs["Object"], nz.inputs["Vector"])
    l.new(nz.outputs["Fac"], rp.inputs[0])
    l.new(rp.outputs[0], n["Principled BSDF"].inputs["Emission Color"])
    ball(loc, (r, r, r), m)
    bpy.ops.mesh.primitive_plane_add(size=2, location=(loc[0], loc[1] + (r + 1 if loc[1] > 0 else -r - 1), loc[2]), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object
    o.scale = (r * 5, r * 5, 1)
    p = bpy.data.materials.new("pendar")
    p.use_nodes = True
    n, l = p.node_tree.nodes, p.node_tree.links
    n.clear()
    out, mix, tr, em, co, mp, gr, pw = (n.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexGradient", "ShaderNodeMath"))
    em.inputs[0].default_value, em.inputs[1].default_value = (0.32, 0.45, 0.8, 1), 0.9
    gr.gradient_type = "SPHERICAL"
    pw.operation, pw.inputs[1].default_value = "POWER", 2.2
    l.new(co.outputs["Object"], gr.inputs[0])
    l.new(gr.outputs["Fac"], pw.inputs[0])
    l.new(pw.outputs[0], mix.inputs[0])
    l.new(tr.outputs[0], mix.inputs[1])
    l.new(em.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs[0])
    o.data.materials.append(p)


def pohon_nangka(x, y, s=1.0, buah=True):
    kulit = mat("kulit pohon", (0.17, 0.115, 0.075), 0.95, 1.0, 7, vary=0.55, stretch=(1, 1, 0.35))
    tube([(x, y, -0.2), (x - 0.05 * s, y, 0.9 * s), (x + 0.12 * s, y, 2.0 * s), (x - 0.05 * s, y, 3.3 * s), (x + 0.1 * s, y, 5.2 * s)], 0.36 * s, kulit)
    for i in range(7):
        a = i * 0.9 + 0.3
        tube([(x + 0.12 * math.cos(a) * s, y + 0.12 * math.sin(a) * s, 0.85 * s), (x + 0.42 * math.cos(a) * s, y + 0.42 * math.sin(a) * s, 0.26 * s), (x + 0.85 * math.cos(a) * s, y + 0.85 * math.sin(a) * s, 0.02), (x + 1.25 * math.cos(a) * s, y + 1.25 * math.sin(a) * s, -0.3)], 0.13 * s, kulit)
    for (a, b, c), r in ((((-0.1, 0, 3.2), (-1.3, -0.2, 3.9), (-3.0, -0.3, 4.3)), 0.17), (((0.1, 0, 3.5), (1.2, 0.2, 4.4), (2.6, 0.2, 4.9)), 0.16), (((0, 0, 4.2), (-0.7, 0.4, 5.3), (-1.6, 0.6, 6.4)), 0.13), (((0.05, 0, 4.6), (0.6, -0.4, 5.6), (1.0, -0.5, 6.8)), 0.12)):
        tube([tuple(Vector((x, y, 0)) + Vector(q) * s) for q in (a, b, c)], r * s, kulit)
    for i, (dx, dy, dz, r) in enumerate(((-2.7, 0, 4.7, 1.15), (-1.4, -0.3, 5.3, 1.25), (0, 0.3, 5.9, 1.5), (1.5, 0, 5.4, 1.3), (2.7, 0.2, 5.0, 1.1), (-0.8, 0.5, 6.9, 1.4), (1.0, 0.2, 7.1, 1.4), (-2.0, 0.6, 6.0, 1.1), (0.2, -0.5, 4.7, 0.8))):
        rimbun((x + dx * s, y + dy * s, dz * s), r * s, (0.055, 0.15, 0.05), i + 31)
    if buah:
        for i, (dx, dz, r) in enumerate(((-0.42, 1.55, 0.27), (-0.3, 2.35, 0.3), (0.46, 1.95, 0.24), (0.1, 2.75, 0.22), (-0.95, 3.35, 0.24), (-2.0, 3.65, 0.2))):
            buah_nangka((x + dx * s, y - 0.34 * s, dz * s), r * s, seed=i)


def pisang(x, y, s=1.0, seed=0):
    g = random.Random(seed)
    cyl((x, y, 0.75 * s), 0.09 * s, 1.6 * s, mat("batang pisang", (0.22, 0.27, 0.11), 0.6, 0.2, 12, vary=0.3))
    daun = mat("daun pisang", (0.08, 0.22, 0.06), 0.5, 0.15, 14, vary=0.4)
    for i in range(7):
        a = i * 0.9 + g.random()
        v, f = [], []
        L = (1.1 + 0.5 * g.random()) * s
        for j in range(9):
            t = j / 8
            r, z = L * t, (1.55 + 0.75 * math.sin(t * 2.3) - 0.35 * t * t) * s
            w = 0.21 * s * math.sin(min(1, t * 1.25 + 0.08) * math.pi * 0.93) + 0.01
            for k in (-1, 0, 1):
                v.append((x + r * math.cos(a) - k * w * math.sin(a), y + r * math.sin(a) + k * w * math.cos(a), z - abs(k) * 0.07 * s))
        for j in range(8):
            for k in range(2):
                q = j * 3 + k
                f.append((q, q + 1, q + 4, q + 3))
        me = bpy.data.meshes.new("daun")
        me.from_pydata(v, [], f)
        o = bpy.data.objects.new("daun", me)
        scene.collection.objects.link(o)
        done(o, daun, True)


def rumput(x0, x1, y0, y1, n, seed=0):
    g = random.Random(seed)
    v, f = [], []
    for _ in range(n):
        x, y = g.uniform(x0, x1), g.uniform(y0, y1)
        for _ in range(5):
            a, h, w = g.random() * 6.3, 0.08 + 0.2 * g.random(), 0.008 + 0.006 * g.random()
            dx, dy = math.cos(a), math.sin(a)
            k = len(v)
            v += [(x - dy * w, y + dx * w, 0), (x + dy * w, y - dx * w, 0), (x + dx * h * 0.5, y + dy * h * 0.5, h)]
            f.append((k, k + 1, k + 2))
    me = bpy.data.meshes.new("rumput")
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new("rumput", me)
    scene.collection.objects.link(o)
    done(o, mat("rumput", (0.09, 0.19, 0.06), 0.8, 0, 3, vary=0.4))


def pagar_bambu(x, y0, y1, seed=3):
    g = random.Random(seed)
    bambu = mat("bambu", (0.42, 0.32, 0.16), 0.7, 0.25, 20, vary=0.4)
    n = int((y1 - y0) / 0.13)
    for i in range(n):
        if g.random() < 0.05:
            continue
        cyl((x + g.uniform(-0.02, 0.02), y0 + i * 0.13, 0.48 + g.uniform(-0.05, 0.05)), 0.035, 1.05, bambu, (g.uniform(-0.05, 0.05), g.uniform(-0.05, 0.05), 0))
    for z in (0.3, 0.78):
        cyl((x + 0.05, (y0 + y1) / 2, z), 0.025, y1 - y0, bambu, (math.pi / 2, 0, 0))


def rumah_jauh(x, y, w=4.0, hadap=0.0, nyala=2.2, warna=(0.42, 0.36, 0.26)):
    k = bpy.data.objects.new("rumah", None)
    scene.collection.objects.link(k)
    sebelum = set(scene.objects)
    box((0, 0, 1.35), (w, 2.6, 2.7), mat("dinding jauh", warna, 0.9, 0.2, 7, vary=0.2), bevel=0.01)
    atap = mat("atap jauh", (0.2, 0.09, 0.06), 0.85, 0.4, 14, vary=0.3)
    for d in (-1, 1):
        box((0, d * 0.95, 3.1), (w + 0.8, 2.3, 0.1), atap, (-d * 0.5, 0, 0), 0.01)
    window(-w * 0.22, -1.31, 1.5, 0.8, 0.9, wood("kusen jauh", (0.14, 0.08, 0.05)), emit((1.0, 0.58, 0.22), nyala))
    box((w * 0.2, -1.33, 1.02), (0.85, 0.05, 2.04), wood("pintu jauh", (0.2, 0.1, 0.05)))
    for o in set(scene.objects) - sebelum:
        o.parent = k
    k.location, k.rotation_euler = (x, y, 0), (0, 0, hadap)


def lampu_jalan(x, y, daya=260, arah=1):
    pole = mat("tiang bambu", (0.33, 0.27, 0.17), 0.8, 0.3, 14, vary=0.4)
    cyl((x, y, 1.9), 0.05, 3.8, pole)
    tube([(x, y, 3.6), (x + arah * 0.35, y, 3.75), (x + arah * 0.7, y, 3.6)], 0.02, pole)
    lathe([(0.02, 0.1), (0.05, 0.08), (0.19, 0)], mat("kap", (0.12, 0.2, 0.17), 0.5, metal=0.5), (x + arah * 0.7, y, 3.5), 0.006)
    ball((x + arah * 0.7, y, 3.46), (0.055, 0.055, 0.07), emit((1.0, 0.66, 0.3), 30))
    bulb((x + arah * 0.7, y, 3.35), daya, (1, 0.66, 0.34), 0.08)


def _malam(loc, target, lens, blur=0.0, focus=None, terang=1.0, bulan=True, tebal=1.0, balik=False):
    """Jalan kampung malam menuju warung; pohon nangka di kanan (y=6), rumah nenek di belakang (y=-13)."""
    world((0.022, 0.045, 0.13), 0.9 * terang)
    box((0, 15, -0.06), (70, 90, 0.1), mat("tanah rumput", (0.07, 0.10, 0.045), 0.95, 0.6, 5, vary=0.45), bevel=0)
    box((0, 15, -0.045), (3.1, 90, 0.1), mat("jalan tanah", (0.24, 0.17, 0.115), 0.92, 0.9, 5, vary=0.45), bevel=0.03)
    for x in (-0.62, 0.62):
        box((x, 15, -0.042), (0.42, 90, 0.1), mat("bekas roda", (0.17, 0.12, 0.085), 0.8, 0.7, 7, vary=0.4), bevel=0.03)
    for x, y, a, b in ((-0.6, 1.9, 0.30, 0.62), (0.75, 4.4, 0.26, 0.5), (-0.5, 9.0, 0.34, 0.8), (0.5, -4.5, 0.3, 0.6), (-0.7, -7.5, 0.26, 0.5)):
        genangan(x, y, a, b)
    g = random.Random(9)
    batu = mat("batu", (0.3, 0.27, 0.23), 0.9, 0.4, 14, vary=0.3)
    for i in range(260):
        s = 0.012 + 0.035 * g.random() ** 3
        ball((g.uniform(-1.7, 1.7), g.uniform(-16, 14), 0.004), (s, s * 1.3, s * 0.6), batu)
    rumput(-2.4, -1.5, -14, 16, 900, 1)
    rumput(1.5, 2.6, -14, 16, 900, 2)
    pagar_bambu(-2.35, -6, 14)
    pagar_bambu(2.5, -7, 3.2, 8)
    pohon_nangka(2.35, 6.0)
    pisang(-3.4, 4.2, 1.35, 1)
    pisang(-3.9, 8.6, 1.5, 2)
    pisang(3.6, 0.4, 1.3, 3)
    for i, (x, y, r) in enumerate(((-5.2, 12, 2.0), (-6.5, 18, 2.6), (5.5, 14, 2.4), (7.0, 21, 3.0), (-3.6, 26, 2.0), (4.4, 28, 2.4), (-5.0, 1.0, 1.4), (5.6, 3.5, 1.5))):
        rimbun((x, y, r * 0.95), r, (0.04, 0.11, 0.05), i + 60)
    # warung di ujung jalan
    kayu = wood("warung", (0.28, 0.16, 0.08))
    box((-1.5, 25, 1.2), (3.2, 2.2, 2.4), kayu, bevel=0.01)
    box((-1.5, 23.86, 1.45), (2.4, 0.05, 0.95), emit((1.0, 0.58, 0.22), 2.4), bevel=0)
    g2 = random.Random(3)
    barang = [mat(f"barang{i}", c, 0.7) for i, c in enumerate(((0.35, 0.08, 0.05), (0.1, 0.2, 0.12), (0.45, 0.3, 0.08), (0.1, 0.12, 0.25)))]
    for i in range(16):
        h = g2.uniform(0.16, 0.4)
        box((-2.6 + i * 0.147, 23.78, 0.98 + h / 2), (0.12, 0.06, h), barang[i % 4], bevel=0.01)
    for i in range(9):
        for j in range(3):
            box((-2.5 + i * 0.26, 23.76, 1.84 - j * 0.12), (0.09, 0.02, 0.1), barang[(i + j) % 4], bevel=0.004)
    box((-1.5, 23.4, 2.55), (3.9, 1.9, 0.07), mat("seng warung", (0.3, 0.2, 0.15), 0.6, 0.3, 10, vary=0.4), (0.22, 0, 0))
    bulb((-1.4, 22.9, 2.0), 420, (1, 0.62, 0.28), 0.1)
    rumah_jauh(-6.0, 6.0, 4.2, 1.2, 1.2)
    # sisi rumah nenek
    rumah_jauh(-4.6, -13.5, 5.2, 0.9 + math.pi / 2, 4.0, (0.55, 0.5, 0.34))
    lampu_jalan(1.95, -5.0, 300, -1)
    rimbun((5.5, -14, 2.2), 2.4, (0.05, 0.13, 0.05), 80)
    rimbun((3.8, -10.5, 1.5), 1.5, (0.05, 0.13, 0.05), 81)
    rimbun((-5.8, -8.0, 1.6), 1.7, (0.05, 0.13, 0.05), 82)
    pisang(3.2, -8.4, 1.4, 6)
    if balik:
        for i, y in enumerate((1.0, -4.5, -10, -17, -24)):
            kabut(y, 0.10 * tebal, seed=i * 3.1)
    else:
        for i, y in enumerate((8.4, 11.5, 15.5, 20.5, 27, 34)):
            kabut(y, (0.10 + 0.03 * i) * tebal, seed=i * 3.1)
    if bulan:
        bulan_purnama((-9.5, 62, 27) if not balik else (9, -60, 27), 2.3)
    if balik:
        sun((math.radians(-52), 0, math.radians(18)), 0.95 * terang, (0.48, 0.62, 1.0), 0.02)
        light((-3.4, 9.5, 4.2), (0.2, 3.5, 1.0), 90 * terang, 2.5, (0.5, 0.64, 1))
    else:
        sun((math.radians(56), 0, math.radians(196)), 1.25 * terang, (0.48, 0.62, 1.0), 0.02)
        light((-3.6, -3.0, 4.6), (1.2, 5.0, 1.4), 150 * terang, 2.8, (0.5, 0.64, 1))
    camera(loc, target, lens, blur, focus)


def jalan_nangka():
    _malam((-0.25, -5.4, 1.5), (0.35, 6, 2.15), 28)


def nangka_bawah():
    """Pohon nangka dari bawah, menjulang."""
    _malam((0.1, 2.2, 0.75), (1.75, 6, 3.5), 26, terang=1.15)


def nangka_dekat():
    _malam((-0.2, 0.7, 1.45), (0.75, 6, 1.45), 34, terang=1.1)


def jalan_balik():
    """Arah sebaliknya: rumah nenek dan lampu jalan di kejauhan, buram di belakang wajah."""
    _malam((0.2, 7.4, 1.5), (-0.1, -3, 1.55), 40, 1.6, (0.2, 4.2, 1.5), balik=True)


def jalan_pulang():
    """Lingkar cahaya lampu jalan; pohon nangka tertinggal jauh di belakang."""
    _malam((-0.05, -10.2, 1.5), (0.35, 6, 2.0), 36, terang=1.05)


def dahan_nangka():
    """Di atas pohon: dahan besar, buah nangka, bulan di balik daun."""
    world((0.022, 0.05, 0.15), 1.0)
    kulit = mat("kulit pohon", (0.17, 0.115, 0.075), 0.95, 1.0, 7, vary=0.55, stretch=(0.35, 1, 1))
    tube([(-3.2, 0.2, 0.25), (-1.4, 0.05, 0.52), (0.2, 0.0, 0.58), (1.6, 0.05, 0.74), (3.2, 0.2, 1.3)], 0.17, kulit)
    tube([(1.35, 0.5, -3), (1.5, 0.45, -1), (1.45, 0.5, 1.4), (1.8, 0.6, 4.2)], 0.36, kulit)
    tube([(1.45, 0.5, 1.8), (0.4, 0.9, 2.6), (-1.4, 1.1, 3.2)], 0.11, kulit)
    tube([(-0.9, 0.05, 0.5), (-1.3, 0.3, 1.3), (-1.9, 0.4, 2.1)], 0.07, kulit)
    buah_nangka((1.02, 0.1, -0.1), 0.27, seed=1)
    buah_nangka((-1.0, 0.0, 0.0), 0.24, seed=2)
    buah_nangka((1.12, 0.12, 1.65), 0.22, seed=3)
    for i, (x, y, z, r) in enumerate(((-2.1, 1.6, 2.7, 0.95), (0.2, 2.0, 3.3, 1.1), (2.2, 1.7, 2.9, 1.0), (-1.7, 1.7, -0.7, 0.7), (2.4, 1.4, 0.4, 0.8), (-2.4, 1.2, 0.9, 0.55), (0.7, 2.6, -1.4, 1.0), (-0.9, 2.8, -1.9, 1.0), (-1.5, -0.7, 2.6, 0.35), (1.7, -0.7, 2.75, 0.35))):
        rimbun((x, y, z), r, (0.07, 0.19, 0.06), i + 11)
    bulan_purnama((-4.6, 30, 8.8), 2.5, 1.3)
    sun((math.radians(60), 0, math.radians(200)), 1.6, (0.5, 0.64, 1.0), 0.02)
    light((-2.6, -3.0, -1.2), (0, 0.4, 0.9), 150, 0.9, (1, 0.86, 0.62))
    camera((0, -4.4, 0.65), (0, 0.4, 1.12), 38)


def jaga_sandal():
    """Dua pasang sandal berjajar rapi di kaki pohon."""
    world((0.022, 0.045, 0.13), 1.2)
    box((0, 5, -0.05), (40, 40, 0.1), mat("tanah", (0.2, 0.145, 0.095), 0.95, 0.9, 5, vary=0.45), bevel=0)
    pohon_nangka(-1.35, 2.3, 1.0, False)
    buah_nangka((-0.92, 1.8, 1.5), 0.26, seed=4)
    rumput(-3, -0.9, 0.6, 5, 500, 4)
    rumput(0.9, 3.4, 1.0, 6, 700, 5)
    pagar_bambu(2.6, 1.5, 9, 5)
    pisang(2.0, 5.2, 1.4, 4)
    for i, (x, y, r) in enumerate(((-3.6, 8, 2.0), (1.0, 13, 2.4), (4.5, 10, 2.2))):
        rimbun((x, y, r * 0.95), r, (0.04, 0.12, 0.05), i + 70)
    g = random.Random(2)
    for i in range(90):
        s = 0.008 + 0.02 * g.random() ** 2
        ball((g.uniform(-1.3, 1.3), g.uniform(-1.5, 1.2), 0), (s, s * 1.2, s * 0.6), mat("batu", (0.3, 0.27, 0.23), 0.9, 0.4, 14, vary=0.3))
    # kotak parkir digambar di tanah
    garis = mat("garis", (0.62, 0.56, 0.46), 0.95, 0.4, 30)
    for x in (-0.62, 0.0, 0.62):
        box((x, -0.62, 0.004), (0.028, 0.8, 0.012), garis, (0, 0, g.uniform(-0.03, 0.03)), 0.003)
    box((0, -0.22, 0.004), (1.27, 0.028, 0.012), garis, (0, 0, 0.01), 0.003)
    for x, c in ((-0.31, (0.05, 0.30, 0.14)), (0.31, (0.36, 0.17, 0.06))):
        sebelum = set(scene.objects)
        sandal((0, 0, 0), 0.0, c)
        pasang = bpy.data.objects.new("pasang", None)
        scene.collection.objects.link(pasang)
        for o in set(scene.objects) - sebelum - {pasang}:
            o.parent = pasang
        pasang.location, pasang.scale = (x, -0.62, 0), (1.9, 1.9, 1.9)
    for i, y in enumerate((4.5, 8, 12)):
        kabut(y, 0.12 + 0.05 * i, seed=i * 2.0)
    sun((math.radians(56), 0, math.radians(200)), 1.3, (0.48, 0.62, 1.0), 0.02)
    light((-1.6, -2.6, 2.7), (0.1, -0.1, 0.3), 95, 0.7, (1, 0.86, 0.62))
    light((2.6, -1.6, 2.2), (0, 0.6, 0.6), 34, 1.2, (0.5, 0.64, 1))
    camera((0, -3.5, 1.05), (0, 0.6, 0.62), 36)


def _pano():
    """Tepi jalan dilihat dari samping, untuk kamera yang ikut berlari."""
    world((0.022, 0.045, 0.13), 1.0)
    box((0, 5, -0.05), (60, 40, 0.1), mat("tanah rumput", (0.07, 0.10, 0.045), 0.95, 0.6, 5, vary=0.45), bevel=0)
    box((0, -0.5, -0.045), (60, 2.6, 0.1), mat("jalan tanah", (0.24, 0.17, 0.115), 0.92, 0.9, 5, vary=0.45), bevel=0.03)
    g = random.Random(12)
    batu = mat("batu", (0.3, 0.27, 0.23), 0.9, 0.4, 14, vary=0.3)
    for i in range(300):
        s = 0.012 + 0.03 * g.random() ** 3
        ball((g.uniform(-9, 9), g.uniform(-1.8, 0.9), 0.004), (s * 1.3, s, s * 0.6), batu)
    rumput(-9, 9, 0.8, 1.7, 2300, 6)
    bambu = mat("bambu", (0.42, 0.32, 0.16), 0.7, 0.25, 20, vary=0.4)
    for a, b in ((-8.5, -4.2), (-0.6, 3.6), (6.2, 9.0)):
        for i in range(int((b - a) / 0.13)):
            cyl((a + i * 0.13, 1.8, 0.48 + g.uniform(-0.05, 0.05)), 0.035, 1.05, bambu, (g.uniform(-0.05, 0.05), g.uniform(-0.05, 0.05), 0))
        for z in (0.3, 0.78):
            cyl(((a + b) / 2, 1.75, z), 0.025, b - a, bambu, (0, math.pi / 2, 0))
    for i, (x, y, s) in enumerate(((-7.6, 2.8, 1.3), (-2.6, 2.4, 1.4), (1.6, 3.1, 1.5), (5.0, 2.5, 1.35), (8.0, 3.0, 1.4))):
        pisang(x, y, s, i + 20)
    rumah_jauh(-4.6, 6.0, 4.6, 0.12, 3.0, (0.5, 0.44, 0.3))
    rumah_jauh(4.2, 7.0, 4.2, -0.1, 2.2, (0.32, 0.4, 0.42))
    for i, x in enumerate((-9, -1.0, 0.9, 8.6)):
        rimbun((x, 7.5, 2.4), 2.1, (0.04, 0.12, 0.05), i + 90)
    lampu_jalan(-1.6, 1.4, 170, 1)
    kabut(4.2, 0.16, seed=1)
    kabut(9.5, 0.4, seed=5)
    sun((math.radians(54), 0, math.radians(165)), 1.2, (0.48, 0.62, 1.0), 0.02)
    light((-4, -9, 6), (-3, 0, 0.8), 420, 4, (0.5, 0.64, 1))
    light((5, -9, 6), (4, 0, 0.8), 420, 4, (0.5, 0.64, 1))
    rumput(-9, 9, -3.6, -1.9, 2600, 7)
    camera((0, -23.6, 4.9), (0, 1, 0.80), 72)


def pano_kampung():
    _pano()


def jam_dinding(x, y, z, r, jam=9, menit=0):
    cyl((x, y, z), r, 0.05, wood("bingkai jam", (0.3, 0.15, 0.07)), (math.pi / 2, 0, 0), 0.008)
    cyl((x, y - 0.022, z), r * 0.88, 0.02, mat("muka jam", (0.9, 0.86, 0.74), 0.4, coat=0.4), (math.pi / 2, 0, 0))
    hitam = mat("jarum", (0.03, 0.03, 0.03), 0.4)
    for i in range(12):
        a = i * math.pi / 6
        box((x + r * 0.76 * math.sin(a), y - 0.036, z + r * 0.76 * math.cos(a)), (r * (0.05 if i % 3 else 0.075), 0.006, r * (0.1 if i % 3 else 0.17)), hitam, (0, a, 0), 0.001)
    for a, p, w in (((jam % 12 + menit / 60) * math.pi / 6, 0.46, 0.075), (menit * math.pi / 30, 0.68, 0.05)):
        box((x + r * p / 2 * math.sin(a), y - 0.046, z + r * p / 2 * math.cos(a)), (r * w, 0.006, r * p), hitam, (0, a, 0), 0.001)
    cyl((x, y - 0.05, z), r * 0.06, 0.012, hitam, (math.pi / 2, 0, 0))


def _ruang(lampu=1.0, sudut=0.0, loc=(0, -4.6, 1.45), target=(0, 1.0, 1.32), lens=38, blur=0.0, focus=None, slot=1.0):
    """Ruang tengah rumah nenek, menghadap pintu depan. sudut: pintu terbuka ke dalam (derajat). slot: 1 terkunci."""
    world((0.03, 0.055, 0.15), 0.35)
    a, b = mat("tegel kuning", (0.52, 0.36, 0.17), 0.3, 0.06, 12, vary=0.2), mat("tegel merah", (0.33, 0.10, 0.06), 0.3, 0.06, 12, vary=0.2)
    box((0, 0.2, -0.03), (6, 4.4, 0.04), mat("nat", (0.16, 0.12, 0.09), 0.9), bevel=0)
    for i in range(20):
        for j in range(15):
            box((-2.85 + i * 0.3, -1.85 + j * 0.3, -0.008), (0.292, 0.292, 0.016), a if (i + j) % 2 else b, bevel=0.003)
    tembok = mat("tembok", (0.62, 0.68, 0.48), 0.9, 0.15, 9, vary=0.14)
    kiri, kanan, atas = -0.98, -0.12, 2.1
    box(((-3 + kiri) / 2, 1.55, 2.4), (kiri + 3, 0.1, 5.0), tembok, bevel=0)
    box(((3 + kanan) / 2, 1.55, 2.4), (3 - kanan, 0.1, 5.0), tembok, bevel=0)
    box(((kiri + kanan) / 2, 1.55, (atas + 4.9) / 2), (kanan - kiri, 0.1, 4.9 - atas), tembok, bevel=0)
    bawah = mat("cat bawah", (0.15, 0.30, 0.25), 0.7, 0.15, 12, vary=0.25)
    box(((-3 + kiri) / 2, 1.492, 0.48), (kiri + 2.94, 0.02, 0.96), bawah, bevel=0.003)
    box(((3 + kanan) / 2, 1.492, 0.48), (2.94 - kanan, 0.02, 0.96), bawah, bevel=0.003)
    k = wood("kusen", (0.20, 0.095, 0.045))
    for x in (kiri - 0.03, kanan + 0.03):
        box((x, 1.48, 1.05), (0.09, 0.14, 2.1), k)
    box(((kiri + kanan) / 2, 1.48, 2.15), (kanan - kiri + 0.15, 0.14, 0.09), k)
    w = wood("daun pintu", (0.33, 0.17, 0.08))
    daun = [box(((kiri + kanan) / 2, 1.47, 1.05), (kanan - kiri - 0.02, 0.05, 2.08), w)]
    for z, h in ((0.5, 0.72), (1.5, 0.95)):
        daun.append(box(((kiri + kanan) / 2, 1.44, z), (0.58, 0.03, h), wood("panel", (0.25, 0.12, 0.055)), bevel=0.02))
    besi = mat("besi", (0.5, 0.5, 0.52), 0.3, 0.05, 40, metal=1)
    # grendel: plat, batang, tombol
    zx, zz = kanan - 0.17, 1.12
    daun.append(box((zx, 1.428, zz), (0.17, 0.012, 0.075), besi, bevel=0.004))
    geser = 0.075 * slot
    for q in ((zx - 0.05, 0.022), (zx + 0.05, 0.022)):
        daun.append(box((q[0], 1.412, zz), (q[1], 0.03, 0.06), besi, bevel=0.004))
    daun.append(cyl((zx - 0.02 + geser, 1.408, zz), 0.013, 0.19, besi, (0, math.pi / 2, 0)))
    daun.append(cyl((zx - 0.03 + geser, 1.38, zz), 0.012, 0.05, besi, (math.pi / 2, 0, 0)))
    box((kanan + 0.03, 1.40, zz), (0.06, 0.035, 0.07), besi, bevel=0.004)
    if sudut:
        engsel = Matrix.Translation((kiri, 1.5, 0)) @ Matrix.Rotation(math.radians(-sudut), 4, "Z") @ Matrix.Translation((-kiri, -1.5, 0))
        bpy.context.view_layer.update()
        for o in daun:
            o.matrix_world = engsel @ o.matrix_world
        # halaman gelap di luar
        box((0, 9, -0.12), (30, 15, 0.1), mat("halaman", (0.12, 0.10, 0.07), 0.95, 0.8, 5, vary=0.4), bevel=0)
        pagar = mat("bambu", (0.42, 0.32, 0.16), 0.7, 0.25, 20, vary=0.4)
        for i in range(34):
            x = -4.4 + i * 0.14
            if not -0.95 < x < 0.2:
                cyl((x, 6.2, 0.42), 0.035, 1.05, pagar)
        for i, (x, y, r) in enumerate(((-3.0, 9, 1.8), (2.2, 10, 2.0), (-0.4, 15, 2.6))):
            rimbun((x, y, r), r, (0.04, 0.12, 0.05), i + 50)
        pisang(-2.1, 5.2, 1.2, 9)
        for i, y in enumerate((5.5, 8, 11.5)):
            kabut(y, 0.2 + 0.08 * i, seed=i * 2.3)
        sun((math.radians(56), 0, math.radians(196)), 1.4, (0.48, 0.62, 1.0), 0.02)
        light((-0.5, 12, 6), (-0.5, 4, 0), 160, 2, (0.5, 0.64, 1))
    # jendela bergorden
    window(1.0, 1.5, 1.5, 0.95, 1.0, wood("jendela", (0.22, 0.10, 0.05)), emit((0.05, 0.1, 0.28), 0.5))
    for x in (0.66, 1.36):
        cloth((x, 1.38, 2.12), 0.38, 1.2, mat("gorden", (0.62, 0.20, 0.14), 0.95, 0.1, 50, vary=0.25), 4, 0.03)
    cyl((1.0, 1.38, 2.13), 0.012, 1.3, mat("rel", (0.6, 0.5, 0.3), 0.3, metal=1), (0, math.pi / 2, 0))
    # foto keluarga
    for x, z, p, q, c in ((-1.5, 1.95, 0.4, 0.3, (0.55, 0.42, 0.28)), (-1.52, 1.5, 0.26, 0.34, (0.42, 0.44, 0.36))):
        box((x, 1.485, z), (p, 0.03, q), wood("pigura", (0.35, 0.2, 0.07)), bevel=0.005)
        box((x, 1.468, z), (p - 0.06, 0.004, q - 0.06), mat("foto", c, 0.35, coat=0.6), bevel=0)
        for i in range(3 if p > 0.3 else 1):
            xx = x + (i - 1) * 0.09 if p > 0.3 else x
            cyl((xx, 1.464, z + 0.02), 0.03, 0.004, mat("wajah foto", (0.2, 0.13, 0.09), 0.5), (math.pi / 2, 0, 0))
            box((xx, 1.464, z - 0.06), (0.07, 0.004, 0.08), mat("baju foto", ((0.5, 0.2, 0.15), (0.2, 0.3, 0.4), (0.7, 0.6, 0.35))[i], 0.5), bevel=0)
    # kursi kayu dan meja kecil
    kursi = wood("kursi", (0.36, 0.2, 0.09))
    for x in (0.95, 1.65):
        for y in (0.75, 1.2):
            box((x, y, 0.32), (0.05, 0.05, 0.64), kursi)
        box((x, 0.98, 0.64), (0.06, 0.56, 0.04), kursi, bevel=0.012)
    box((1.3, 0.98, 0.36), (0.72, 0.5, 0.05), kursi)
    box((1.3, 0.96, 0.42), (0.6, 0.44, 0.09), mat("bantalan", (0.5, 0.14, 0.12), 0.95, 0.3, 26, vary=0.2), bevel=0.035)
    for i in range(6):
        box((1.02 + i * 0.112, 1.24, 0.72), (0.03, 0.025, 0.66), kursi)
    box((1.3, 1.24, 1.07), (0.76, 0.04, 0.09), kursi, bevel=0.015)
    plant((-1.68, 1.15, 0), 1.25, 9)
    box((-0.55, 0.75, 0.006), (0.8, 0.5, 0.012), mat("keset", (0.28, 0.2, 0.12), 1.0, 0.8, 60, vary=0.4), bevel=0.004)
    if lampu > 0.5:
        tube([(0.35, 0.3, 4.5), (0.35, 0.3, 2.9)], 0.006, mat("kabel", (0.03, 0.03, 0.03), 0.6))
        bulb((0.35, 0.1, 2.75), 95 * lampu, (1, 0.78, 0.5), 0.12)
        light((-2.6, -2.8, 3.2), (0, 0.8, 0.9), 150 * lampu, 1.6, (1, 0.84, 0.62))
    else:
        light((-2.6, -2.8, 3.2), (0, 0.8, 0.9), 26 + 120 * lampu, 1.6, (0.55, 0.68, 1))
        bulb((2.6, -1.2, 1.6), 14 + 60 * lampu, (1, 0.6, 0.3), 0.1)
    camera(loc, target, lens, blur, focus)


def ruang_terang():
    _ruang(1.0)


def ruang_gelap():
    _ruang(0.0)


def ruang_sedang():
    _ruang(0.35)


def ruang_buka():
    """Pintu depan terbuka ke halaman malam, sudut dari baris perintah."""
    _ruang(0.8, ANGLE if len(sys.argv) > 6 else 86.0, (-0.5, -3.4, 1.4), (-0.52, 1.5, 1.28), 38, slot=0.0)


def insert_slot():
    """Grendel pintu dari dekat; ANGLE 0..1 = seberapa terkunci."""
    _ruang(0.55, 0.0, (-0.36, 0.72, 1.2), (-0.21, 1.44, 1.13), 46, slot=ANGLE)


def _dapur_pintu(loc=(0, -4.6, 1.45), target=(0, 1.0, 1.32), lens=38, blur=0.0, focus=None):
    """Sisi lain ruang tengah: pintu ke dapur bertirai, jam dinding, lemari."""
    world((0.03, 0.055, 0.15), 0.35)
    a, b = mat("tegel kuning", (0.52, 0.36, 0.17), 0.3, 0.06, 12, vary=0.2), mat("tegel merah", (0.33, 0.10, 0.06), 0.3, 0.06, 12, vary=0.2)
    box((0, 0.2, -0.03), (6, 4.4, 0.04), mat("nat", (0.16, 0.12, 0.09), 0.9), bevel=0)
    for i in range(20):
        for j in range(15):
            box((-2.85 + i * 0.3, -1.85 + j * 0.3, -0.008), (0.292, 0.292, 0.016), a if (i + j) % 2 else b, bevel=0.003)
    tembok = mat("tembok", (0.62, 0.68, 0.48), 0.9, 0.15, 9, vary=0.14)
    kiri, kanan, atas = -0.55, 0.55, 2.15
    box(((-3 + kiri) / 2, 1.55, 2.4), (kiri + 3, 0.1, 5.0), tembok, bevel=0)
    box(((3 + kanan) / 2, 1.55, 2.4), (3 - kanan, 0.1, 5.0), tembok, bevel=0)
    box((0, 1.55, (atas + 4.9) / 2), (kanan - kiri, 0.1, 4.9 - atas), tembok, bevel=0)
    bawah = mat("cat bawah", (0.15, 0.30, 0.25), 0.7, 0.15, 12, vary=0.25)
    for d in (-1, 1):
        box((d * (3 + kanan) / 2, 1.492, 0.48), (3 - kanan - 0.06, 0.02, 0.96), bawah, bevel=0.003)
    k = wood("kusen", (0.20, 0.095, 0.045))
    for x in (kiri - 0.03, kanan + 0.03):
        box((x, 1.48, 1.077), (0.09, 0.14, 2.154), k)
    box((0, 1.62, 0.0), (1.1, 0.5, 0.03), k)
    box((0, 1.48, 2.2), (1.25, 0.14, 0.09), k)
    # dapur di baliknya
    dalam = mat("dinding dapur", (0.45, 0.32, 0.2), 0.9, 0.2, 8, vary=0.25)
    box((0, 4.2, 1.5), (4, 0.1, 3.2), dalam, bevel=0)
    for x in (-1.6, 1.6):
        box((x, 2.9, 1.5), (0.1, 2.6, 3.2), dalam, bevel=0)
    box((0, 3.05, -0.02), (3.4, 2.6, 0.06), mat("lantai dapur", (0.22, 0.17, 0.13), 0.8, 0.3, 10, vary=0.3), bevel=0)
    box((0.2, 3.8, 0.42), (2.6, 0.6, 0.84), mat("tungku", (0.3, 0.24, 0.19), 0.9, 0.4, 8, vary=0.3), bevel=0.02)
    hitam = mat("panci", (0.06, 0.06, 0.065), 0.45, 0.2, 20, metal=0.6)
    lathe([(0, 0), (0.17, 0), (0.19, 0.03), (0.19, 0.24), (0.2, 0.25)], hitam, (-0.2, 3.75, 0.86), 0.008)
    lathe([(0, 0), (0.1, 0), (0.12, 0.06), (0.1, 0.15), (0.03, 0.19), (0, 0.19)], hitam, (0.42, 3.75, 0.86))
    for i, x in enumerate((-0.45, -0.15, 0.18, 0.48)):
        cyl((x, 4.12, 1.75), 0.11 + 0.02 * (i % 2), 0.03, mat("wajan gantung", (0.45, 0.42, 0.38), 0.35, 0.1, 30, metal=0.9), (math.pi / 2, 0, 0))
    bulb((-0.1, 3.0, 2.3), 60, (1, 0.6, 0.28), 0.08)
    # tirai diikat ke kiri dan kanan
    tirai = mat("tirai", (0.58, 0.22, 0.12), 0.95, 0.12, 50, vary=0.3)
    cloth((-0.40, 1.42, 2.12), 0.30, 1.75, tirai, 3, 0.035)
    cloth((0.42, 1.42, 2.12), 0.26, 1.75, tirai, 3, 0.035)
    cyl((0, 1.42, 2.13), 0.012, 1.2, mat("rel", (0.6, 0.5, 0.3), 0.3, metal=1), (0, math.pi / 2, 0))
    jam_dinding(1.12, 1.47, 2.12, 0.19, 9, 0)
    # lemari piring kayu di kiri, meja kecil di kanan
    lem = wood("lemari", (0.34, 0.19, 0.09))
    box((-1.35, 1.25, 0.62), (1.0, 0.42, 1.24), lem, bevel=0.012)
    for x in (-1.59, -1.11):
        box((x, 1.032, 0.62), (0.42, 0.02, 1.02), wood("pintu lemari", (0.26, 0.14, 0.065)), bevel=0.012)
        cyl((x + (0.15 if x < -1.3 else -0.15), 1.01, 0.66), 0.014, 0.03, mat("kenop", (0.7, 0.55, 0.25), 0.3, metal=1), (math.pi / 2, 0, 0))
    lathe([(0, 0), (0.07, 0), (0.075, 0.2), (0.055, 0.26), (0.055, 0.29), (0, 0.29)], mat("termos", (0.6, 0.15, 0.1), 0.3, coat=0.6), (-1.62, 1.2, 1.24))
    can = mat("kaleng", (0.12, 0.3, 0.45), 0.35, coat=0.5)
    cyl((-1.2, 1.22, 1.38), 0.12, 0.28, can, bevel=0.01)
    cyl((-1.2, 1.22, 1.53), 0.125, 0.03, mat("tutup", (0.6, 0.6, 0.6), 0.3, metal=1), bevel=0.006)
    box((1.3, 1.2, 0.74), (0.9, 0.5, 0.04), lem)
    for x in (0.92, 1.68):
        for y in (1.02, 1.38):
            box((x, y, 0.37), (0.045, 0.045, 0.74), lem)
    # obat nyamuk bakar yang sudah habis: tinggal kaki seng dan abu
    seng = mat("seng", (0.6, 0.6, 0.6), 0.35, metal=1)
    cyl((1.25, 1.1, 0.765), 0.1, 0.008, mat("tatakan", (0.75, 0.72, 0.66), 0.4, coat=0.4))
    box((1.25, 1.1, 0.79), (0.012, 0.004, 0.05), seng, bevel=0.001)
    for i in range(16):
        a = i * 0.35
        ball((1.25 + (0.03 + 0.0025 * i) * math.cos(a), 1.1 + (0.03 + 0.0025 * i) * math.sin(a), 0.772), (0.007, 0.005, 0.004), mat("abu", (0.4, 0.4, 0.4), 1.0))
    bulb((0.35, 0.1, 2.75), 90, (1, 0.78, 0.5), 0.12)
    light((-2.6, -2.8, 3.2), (0, 0.8, 0.9), 140, 1.6, (1, 0.84, 0.62))
    camera(loc, target, lens, blur, focus)


def dapur_pintu():
    _dapur_pintu()


def insert_jam():
    """Jam dinding menunjuk pukul sembilan, dari dekat."""
    _dapur_pintu((1.02, 0.35, 2.02), (1.12, 1.45, 2.09), 52)
    light((0.5, 0.2, 2.6), (1.12, 1.45, 2.12), 5, 0.4, (1, 0.8, 0.55))


def pegang_nangka():
    buah_nangka((0, 0, 0), 0.5, True, 0.12, seed=7)
    studio_light()
    camera((0, -3.2, 0.25), (0.06, 0, 0), 85)


def pegang_senter():
    """Senter plastik merah, menghadap kanan."""
    merah = mat("plastik", (0.72, 0.07, 0.05), 0.3, coat=0.7)
    o = lathe([(0, -0.55), (0.12, -0.55), (0.125, -0.5), (0.115, 0.2), (0.2, 0.42), (0.21, 0.55), (0.19, 0.55)], merah, (0, 0, 0))
    o.rotation_euler = (0, math.pi / 2, 0)
    cyl((0.53, 0, 0), 0.185, 0.02, emit((1, 0.9, 0.62), 6), (0, math.pi / 2, 0))
    for x in (-0.44, -0.36, -0.28):
        cyl((x, 0, 0), 0.128, 0.03, mat("karet", (0.05, 0.05, 0.05), 0.7), (0, math.pi / 2, 0))
    box((-0.02, -0.118, 0.02), (0.14, 0.03, 0.05), mat("tombol", (0.9, 0.85, 0.7), 0.4), bevel=0.01)
    studio_light()
    camera((0, -3.6, 0.5), (0, 0, 0), 85)


def pegang_uang():
    """Dua lembar uang kertas karangan, terlipat."""
    for i, c in enumerate(((0.16, 0.42, 0.28), (0.20, 0.50, 0.34))):
        k = mat("uang", c, 0.8, 0.12, 40, vary=0.15)
        box((0.02 * i, 0.012 * i, 0.03 * i), (0.9, 0.012, 0.42), k, (0.12, 0.06 * i, -0.05 + 0.1 * i), 0.003)
    cyl((0.0, -0.022, 0.03), 0.12, 0.006, mat("lambang", (0.62, 0.72, 0.52), 0.8), (math.pi / 2 + 0.12, 0, 0))
    studio_light()
    camera((0, -3.6, 0.4), (0, 0, 0), 85)


def pegang_nasi():
    """Sepiring nasi, telur ceplok, timun, sambal: isi doa yang keliru."""
    lathe([(0, 0), (0.42, 0), (0.62, 0.09), (0.66, 0.11), (0.6, 0.1), (0.4, 0.03), (0, 0.03)], mat("piring", (0.86, 0.88, 0.9), 0.2, coat=0.8))
    nasi = mat("nasi", (0.92, 0.9, 0.84), 0.7, 0.2, 60)
    ball((-0.12, 0.05, 0.05), (0.3, 0.28, 0.2), nasi)
    g = random.Random(4)
    for i in range(420):
        a, b = g.random() * 6.28, math.acos(g.random())
        o = Vector((-0.12 + 0.3 * math.sin(b) * math.cos(a), 0.05 + 0.28 * math.sin(b) * math.sin(a), 0.05 + 0.2 * math.cos(b)))
        cyl(tuple(o), 0.0085, 0.045, nasi, (g.random() * 3, g.random() * 3, 0))
    ball((0.02, -0.2, 0.15), (0.3, 0.24, 0.028), mat("putih telur", (0.95, 0.94, 0.9), 0.35, 0.3, 7, coat=0.4), (0.42, 0.06, 0))
    ball((0.03, -0.24, 0.18), (0.115, 0.11, 0.07), mat("kuning telur", (1.0, 0.42, 0.02), 0.2, coat=0.8), (0.42, 0, 0))
    kulit, isi = mat("kulit timun", (0.05, 0.3, 0.05), 0.4), mat("isi timun", (0.55, 0.8, 0.35), 0.4, 0.2, 30)
    for k in range(3):
        cyl((0.36 + 0.055 * k, 0.12 - 0.13 * k, 0.12), 0.115, 0.022, kulit, (0.5, 0.25, 0))
        cyl((0.36 + 0.055 * k, 0.12 - 0.13 * k, 0.128), 0.1, 0.024, isi, (0.5, 0.25, 0))
    ball((-0.42, -0.18, 0.08), (0.12, 0.1, 0.055), mat("sambal", (0.6, 0.03, 0.01), 0.35, 0.8, 30, coat=0.5))
    studio_light()
    camera((0, -3.0, 2.0), (0, 0, 0.08), 85)


SCENES = {f.__name__: f for f in (jalan_nangka, nangka_bawah, nangka_dekat, jalan_balik, jalan_pulang, dahan_nangka, jaga_sandal, pano_kampung, ruang_terang, ruang_gelap, ruang_sedang, ruang_buka, insert_slot, dapur_pintu, insert_jam, pegang_nangka, pegang_senter, pegang_uang, pegang_nasi, kasur_atas, lapis_selimut, dapur_kos, lapis_meja_mi, pegang_garpu, pegang_garpu_kosong, teras, kamar, kamar_kos, kamar_raka, gang_malam, insert_jalan, jalan_kota, kafe, insert_meja, lapis_motor, dapur, insert_telepon, pegang_hairdryer, insert_mi, insert_obat, insert_buku, insert_chat, insert_kontrol, insert_mentah, pegang_buku, pegang_pulpen, pegang_hp, pegang_sutil, bus, insert_darto, insert_ricecooker, insert_tiket, insert_iklan, insert_tawar, insert_tawar2, insert_cod, insert_amplop, insert_uang, insert_mamabus, pegang_ricecooker, pegang_amplop, puskes, puskes_turun, pasien_kompor, pasien_batuk, pegang_kartu, insert_obatjatuh, insert_kartuisi, pasien_ayam, puskes_dapur, puskes_sepi, loket, insert_kulkas, insert_antre, insert_dering, insert_chat2, pegang_ayam1, pegang_pancibuka, insert_ayam1, insert_ayam2, pegang_ayam, pegang_bubur, insert_sop, insert_rendang, insert_bubur, insert_ketik, insert_panggilan, pegang_sop, pegang_rendang, pegang_tumpuk, pegang_panci)}
ANGLE = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0
teras(ANGLE, NAME == "rumah") if NAME in ("teras", "rumah") else SCENES[NAME]()
held = NAME.startswith(("pegang_", "lapis_"))
r = scene.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y = (7200, 2112) if NAME.startswith("pano_") else (1000, 1000) if NAME.startswith("lapis_") else (700, 700) if held else (1188, 2112)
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
