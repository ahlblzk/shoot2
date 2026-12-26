# -*- coding: utf-8 -*-
"""Rebuild emitter, receiver and base to the approved youth renders."""

import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "structure")
os.makedirs(OUT, exist_ok=True)
BLEND = os.path.join(ROOT, "shihuan-youth-match.blend")


def reset():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    scene = bpy.context.scene
    scene.name = "YouthMatch"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.color = (0.92, 0.93, 0.94)
    return scene


def coll(name, parent):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in parent.children:
        parent.children.link(c)
    return c


def mat(name, color, rough=0.38, metal=0.0, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = color
        bsdf.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = color
    return m


def relink(obj, collection):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def shade(obj):
    mesh = obj.data
    if hasattr(mesh, "shade_smooth"):
        mesh.shade_smooth()
    else:
        for poly in mesh.polygons:
            poly.use_smooth = True


def finish(obj, material, collection, bevel=0.0, segments=4):
    if material and obj.data.materials.find(material.name) < 0:
        obj.data.materials.append(material)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(32)
    shade(obj)
    return relink(obj, collection)


def box(name, size, loc, material, collection, bevel=0.6, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return finish(obj, material, collection, bevel)


def cyl(name, radius, depth, loc, rot, material, collection, verts=48, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot
    )
    obj = bpy.context.object
    obj.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return finish(obj, material, collection, bevel, 2)


def mesh_object(name, verts, faces, material, collection):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.validate()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)
    if material:
        obj.data.materials.append(material)
    shade(obj)
    return obj


def loft(name, sections, material, collection):
    rings = len(sections)
    n = len(sections[0])
    verts = [p for ring in sections for p in ring]
    faces = []
    for r in range(rings - 1):
        for i in range(n):
            j = (i + 1) % n
            a = r * n + i
            b = r * n + j
            c = (r + 1) * n + j
            d = (r + 1) * n + i
            faces.append([a, b, c, d])
    faces.append(list(range(n - 1, -1, -1)))
    faces.append(list(range((rings - 1) * n, rings * n)))
    return mesh_object(name, verts, faces, material, collection)


def rounded_rect_yz(x, half_w, z0, z1, radius, steps=5):
    r = min(radius, half_w - 0.3, (z1 - z0) / 2 - 0.3)
    pts = []
    corners = (
        (half_w - r, z0 + r, -90, 0),
        (half_w - r, z1 - r, 0, 90),
        (-half_w + r, z1 - r, 90, 180),
        (-half_w + r, z0 + r, 180, 270),
    )
    for cy, cz, a0, a1 in corners:
        for i in range(steps):
            ang = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((x, cy + r * math.cos(ang), cz + r * math.sin(ang)))
    return pts


def prism(name, xz, y0, y1, material, collection, bevel=1.4):
    n = len(xz)
    verts = [(x, y0, z) for x, z in xz] + [(x, y1, z) for x, z in xz]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
    obj = mesh_object(name, verts, faces, material, collection)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 4
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(34)
    return obj


def rounded_profile(x0, x1, z0, z1, radius, steps=7):
    r = min(radius, (x1 - x0) / 2 - 0.2, (z1 - z0) / 2 - 0.2)
    pts = []
    corners = (
        (x1 - r, z0 + r, -90, 0),
        (x1 - r, z1 - r, 0, 90),
        (x0 + r, z1 - r, 90, 180),
        (x0 + r, z0 + r, 180, 270),
    )
    for cx, cz, a0, a1 in corners:
        for i in range(steps + 1):
            ang = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + r * math.cos(ang), cz + r * math.sin(ang)))
    return pts


def boolean_diff(target, cutter):
    mod = target.modifiers.new("Cut", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    target.select_set(False)
    bpy.data.objects.remove(cutter, do_unlink=True)


def apply_mods(objects):
    for obj in objects:
        if obj is None or obj.type != "MESH":
            continue
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        for mod in list(obj.modifiers):
            try:
                bpy.ops.object.modifier_apply(modifier=mod.name)
            except RuntimeError:
                pass
        obj.select_set(False)


def build_emitter(collection, mats):
    pearl, gray, cyan, dark, steel, red = (
        mats["pearl"], mats["gray"], mats["cyan"], mats["dark"], mats["steel"], mats["red"]
    )
    objs = []

    stations = [
        (0.0, 13.4, 111.0, 127.5, 3.6),
        (8.0, 14.6, 107.4, 131.0, 3.8),
        (22.0, 14.8, 106.4, 131.6, 3.4),
        (188.0, 14.8, 106.4, 131.6, 3.4),
        (202.0, 14.4, 107.2, 130.6, 3.6),
        (210.0, 13.6, 108.0, 129.4, 3.0),
    ]
    objs.append(loft(
        "SM_EM_Slide",
        [rounded_rect_yz(x, hw, z0, z1, r) for x, hw, z0, z1, r in stations],
        pearl, collection,
    ))
    objs.append(box("SM_EM_SlideGroove", (118, 6.4, 0.7), (108, 0, 131.5), gray, collection, 0.15))
    objs.append(box("SM_EM_SidePanel", (86, 0.45, 8.5), (108, -15.15, 122.4), mats["panel"], collection, 0.12))

    # Frame, dust cover, raked grip and open trigger guard follow the reference silhouette.
    body = [
        (16, 107), (178, 107), (184, 101), (182, 90), (172, 86),
        (136, 85), (130, 76), (128, 64), (132, 54), (124, 50),
        (92, 50), (84, 55), (78, 66), (76, 78), (72, 90),
        (66, 100), (56, 86), (46, 64), (36, 42), (24, 28),
        (10, 32), (2, 46), (0, 66), (4, 86), (10, 100),
    ]
    frame = prism("SM_EM_Frame", body, -17.2, 17.2, pearl, collection, 0)
    cutter = prism("SM_Cutter_Guard", rounded_profile(84, 118, 54, 78, 8, 8), -20.5, 20.5, None, collection, 0)
    boolean_diff(frame, cutter)
    bevel = frame.modifiers.new("Bevel", "BEVEL")
    bevel.width = 2.0
    bevel.segments = 3
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(34)
    objs.append(frame)

    objs.append(box("SM_EM_DustGrooveA", (46, 0.4, 1.2), (156, -17.25, 96.5), gray, collection, 0.06))
    objs.append(box("SM_EM_DustGrooveB", (46, 0.4, 1.2), (156, -17.25, 90.5), gray, collection, 0.06))

    mag = [
        (8, 38), (34, 40), (36, 26), (32, 4),
        (10, 2), (4, 8), (4, 28),
    ]
    objs.append(prism("SM_EM_Magazine", mag, -12.2, 12.2, pearl, collection, 1.6))
    objs.append(box("SM_EM_MagFloor", (40, 27.6, 4.0), (22, 0, 2.0), pearl, collection, 1.0))
    objs.append(box("SM_EM_MagPanel", (20, 0.4, 18), (22, -12.7, 20), mats["panel"], collection, 0.1))
    objs.append(box("SM_EM_MagWindow", (11, 0.45, 6.5), (22, -12.9, 22), gray, collection, 0.08))
    objs.append(box("SM_EM_MagSlot", (9, 0.45, 2.2), (22, -12.95, 12), gray, collection, 0.06))

    trigger = [
        (94, 76), (102, 75), (106, 68), (104, 59),
        (96, 56), (91, 62), (91, 70),
    ]
    objs.append(prism("SM_EM_Trigger", trigger, -2.0, 2.0, dark, collection, 0.4))

    objs.append(box("SM_EM_FrontSight", (3.0, 4.6, 7.2), (200, 0, 136.0), dark, collection, 0.22))
    objs.append(box("SM_EM_RearSightBase", (10, 12.6, 2.2), (14, 0, 132.6), dark, collection, 0.22))
    objs.append(box("SM_EM_RearSightL", (6.0, 2.7, 6.2), (14, -4.2, 136.0), dark, collection, 0.18))
    objs.append(box("SM_EM_RearSightR", (6.0, 2.7, 6.2), (14, 4.2, 136.0), dark, collection, 0.18))

    objs.append(cyl("SM_EM_LaserBezel", 5.5, 0.5, (209.7, 0, 122.8), (0, math.radians(90), 0), steel, collection, 48))
    objs.append(cyl("SM_EM_RangeBezel", 5.2, 0.5, (209.7, 0, 113.0), (0, math.radians(90), 0), steel, collection, 48))
    objs.append(cyl("SM_EM_LaserPort", 4.2, 0.9, (210.05, 0, 122.8), (0, math.radians(90), 0), dark, collection, 48))
    objs.append(cyl("SM_EM_RangePort", 4.0, 0.9, (210.05, 0, 113.0), (0, math.radians(90), 0), dark, collection, 48))

    objs.append(box("SM_EM_CalFrame", (11.4, 0.6, 8.8), (184, -15.25, 121.2), cyan, collection, 0.18))
    objs.append(box("SM_EM_CalWindow", (8.4, 0.7, 6.2), (184, -15.45, 121.2), dark, collection, 0.1))
    objs.append(box("SM_EM_StatusStrip", (132, 0.45, 1.45), (106, -15.25, 111.0), cyan, collection, 0.05))
    objs.append(box("SM_EM_FrontCyan", (7.0, 0.5, 2.0), (200, -15.15, 108.4), cyan, collection, 0.06))
    objs.append(cyl("SM_EM_RearLamp", 1.4, 0.6, (10, -15.15, 121.6), (math.radians(90), 0, 0), red, collection, 16))

    for i, x in enumerate((130, 134.2, 138.4, 142.6, 146.8)):
        for j, z in enumerate((94.0, 96.6, 99.2)):
            objs.append(cyl(
                f"SM_EM_SpeakerHole_{i}{j}", 0.46, 0.5, (x, -17.55, z),
                (math.radians(90), 0, 0), dark, collection, 10,
            ))

    objs.append(box("SM_EM_SlideStop", (13.2, 0.85, 3.3), (76, -17.3, 100.4), steel, collection, 0.18))
    objs.append(box("SM_EM_MagRelease", (6.2, 0.85, 6.2), (56, -17.25, 82), gray, collection, 0.25))
    objs.append(box("SM_EM_GripCheck", (7.0, 0.32, 28), (52, -17.2, 64), gray, collection, 0.06))
    objs.append(box("SM_EM_GripPanelL", (18, 0.32, 30), (30, -17.2, 64), mats["panel"], collection, 0.08))
    objs.append(box("SM_EM_GripPanelR", (18, 0.32, 30), (30, 17.2, 64), mats["panel"], collection, 0.08))

    for i, x in enumerate((24, 29, 34, 39, 44, 49)):
        objs.append(box(
            f"SM_EM_SerrRear_{i:02d}", (1.05, 0.42, 12.2), (x, -15.2, 118.6),
            gray, collection, 0.03, (0, math.radians(16), 0),
        ))
        objs.append(box(
            f"SM_EM_SerrRearR_{i:02d}", (1.05, 0.42, 12.2), (x, 14.8, 118.6),
            gray, collection, 0.03, (0, math.radians(-16), 0),
        ))
    for i, x in enumerate((154, 159, 164, 169, 174, 179)):
        objs.append(box(
            f"SM_EM_SerrFront_{i:02d}", (1.05, 0.42, 12.2), (x, -15.2, 118.6),
            gray, collection, 0.03, (0, math.radians(16), 0),
        ))
        objs.append(box(
            f"SM_EM_SerrFrontR_{i:02d}", (1.05, 0.42, 12.2), (x, 14.8, 118.6),
            gray, collection, 0.03, (0, math.radians(-16), 0),
        ))
    for i in range(8):
        objs.append(box(f"SM_EM_Backstrap_{i:02d}", (1.05, 8.6, 1.3), (10.4, 0, 44 + i * 6.2), gray, collection, 0.04))
    for i, dx in enumerate((-2.2, 0.4, 3.0)):
        for j, z in enumerate((52, 57, 62, 67, 72, 77)):
            objs.append(box(f"SM_EM_GripTex_{i}{j}", (1.15, 0.26, 1.15), (48 + dx, -17.25, z), gray, collection, 0.02))

    objs.append(box("SM_EM_PCB", (96.0, 34.0, 1.6), (108, 0, 92.0), mats["pcb"], collection, 0.2))
    objs.append(box("SM_EM_Battery", (28, 20, 26), (27, 0, 18), mats["battery"], collection, 0.5))
    objs.append(box("SM_EM_GripWeight", (16, 10, 24), (30, 0, 58), steel, collection, 0.3))
    objs.append(box("SM_EM_SlideWeight", (34, 10, 7), (116, 0, 120), steel, collection, 0.3))
    objs.append(cyl("SM_EM_LaserModule", 4.8, 26, (190, 0, 122.8), (0, math.radians(90), 0), dark, collection))
    objs.append(box("SM_EM_Ranger", (15, 11, 7.5), (192, 0, 113.0), dark, collection, 0.25))
    return objs


def build_receiver(collection, mats, origin=(0.0, 0.0, 0.0)):
    pearl, gray, cyan, dark = mats["pearl"], mats["gray"], mats["cyan"], mats["dark"]
    ox, oy, oz = origin
    objs = []
    objs.append(box("SM_RX_Housing", (42, 128, 128), (ox + 21, oy, oz + 64), pearl, collection, 14.0))
    objs.append(box("SM_RX_SideL", (30, 10, 112), (ox + 24, oy - 62, oz + 64), cyan, collection, 2.2))
    objs.append(box("SM_RX_SideR", (30, 10, 112), (ox + 24, oy + 62, oz + 64), cyan, collection, 2.2))
    for i in range(8):
        z = oz + 22 + i * 12
        objs.append(box(f"SM_RX_GrooveL_{i:02d}", (26, 1.2, 2.2), (ox + 24, oy - 67.2, z), pearl, collection, 0.1))
        objs.append(box(f"SM_RX_GrooveR_{i:02d}", (26, 1.2, 2.2), (ox + 24, oy + 67.2, z), pearl, collection, 0.1))

    objs.append(box("SM_RX_TopStrip", (18, 72, 1.8), (ox + 12, oy, oz + 127.4), cyan, collection, 0.2))
    objs.append(box("SM_RX_FrontStrip", (1.4, 70, 3.2), (ox + 0.3, oy, oz + 116), cyan, collection, 0.15))
    objs.append(box("SM_RX_RangeWindow", (1.5, 20, 9), (ox - 0.1, oy, oz + 100), dark, collection, 0.25))
    for i, y in enumerate((-5.5, -1.8, 1.8, 5.5)):
        objs.append(cyl(f"SM_RX_Speaker_{i}", 0.65, 1.2, (ox - 0.15, oy + y, oz + 108), (0, math.radians(90), 0), dark, collection, 10))

    face_z = oz + 56
    objs.append(cyl("SM_RX_Recess", 47, 3.2, (ox + 1.4, oy, face_z), (0, math.radians(90), 0), gray, collection, 72))
    objs.append(cyl("SM_RX_Face", 40, 1.5, (ox - 0.3, oy, face_z), (0, math.radians(90), 0), mats["face"], collection, 72))
    for i, radius in enumerate((4, 8, 12, 16, 20, 24, 28, 32, 36)):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=radius, minor_radius=0.28, major_segments=72, minor_segments=8,
            location=(ox - 1.15, oy, face_z), rotation=(0, math.radians(90), 0),
        )
        ring = bpy.context.object
        ring.name = f"SM_RX_Ring_{i:02d}"
        ring.data.materials.append(mats["ring"])
        objs.append(relink(ring, collection))
    curve = bpy.data.curves.new("SM_RX_Ten", "FONT")
    curve.body = "10"
    curve.size = 7.0
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.extrude = 0.12
    ten = bpy.data.objects.new("SM_RX_Ten", curve)
    ten.location = (ox - 1.4, oy, face_z)
    ten.rotation_euler = (math.radians(90), 0, math.radians(-90))
    collection.objects.link(ten)
    curve.materials.append(mats["ring"])
    bpy.context.view_layer.objects.active = ten
    ten.select_set(True)
    bpy.ops.object.convert(target="MESH")
    ten = bpy.context.object
    ten.name = "SM_RX_Ten"
    ten.select_set(False)
    objs.append(ten)
    objs.append(box("SM_RX_Mount", (18, 34, 20), (ox + 50, oy, oz + 16), gray, collection, 1.4))
    objs.append(box("SM_RX_PCB", (1.6, 98, 98), (ox + 24, oy, oz + 64), mats["pcb"], collection, 0.2))
    objs.append(cyl("SM_RX_Diffuser", 40.5, 1.8, (ox + 3.6, oy, face_z), (0, math.radians(90), 0), mats["face"], collection, 48))
    objs.append(box("SM_RX_Camera", (11, 16, 16), (ox + 28, oy, face_z), dark, collection, 0.3))
    return objs


def build_base(collection, mats, with_receiver=False, prefix=""):
    pearl, gray, cyan, dark, steel, rubber = (
        mats["pearl"], mats["gray"], mats["cyan"], mats["dark"], mats["steel"], mats["rubber"]
    )
    objs = []
    p = prefix
    objs.append(box(p + "SM_BS_Plinth", (240, 240, 26), (0, 0, 33), pearl, collection, 16.0))
    objs.append(box(p + "SM_BS_Chamfer", (228, 228, 6), (0, 0, 47.5), pearl, collection, 8.0))
    for i, (x, y) in enumerate(((-104, -104), (-104, 104), (104, -104), (104, 104))):
        objs.append(cyl(p + f"SM_BS_Foot_{i:02d}", 18, 18, (x, y, 13), (0, 0, 0), pearl, collection, 40, 1.2))
        objs.append(cyl(p + f"SM_BS_Pad_{i:02d}", 16, 4, (x, y, 2), (0, 0, 0), rubber, collection, 32))
    objs.append(cyl(p + "SM_BS_Flange", 26, 10, (0, 0, 54), (0, 0, 0), pearl, collection, 48, 0.6))
    objs.append(cyl(p + "SM_BS_Collar", 22, 16, (0, 0, 64), (0, 0, 0), pearl, collection, 48, 0.5))
    objs.append(box(p + "SM_BS_FlangeBolt", (4, 4, 3), (16, 0, 60), steel, collection, 0.2))
    objs.append(cyl(p + "SM_BS_Pole", 16, 1080, (0, 0, 608), (0, 0, 0), steel, collection, 48))
    objs.append(cyl(p + "SM_BS_HeightLock", 22, 26, (0, 0, 620), (0, 0, 0), cyan, collection, 48, 0.5))
    objs.append(box(p + "SM_BS_HeightKnob", (14, 10, 12), (26, 0, 620), cyan, collection, 0.4))
    objs.append(cyl(p + "SM_BS_YokeNeck", 16, 28, (0, 0, 1154), (0, 0, 0), pearl, collection, 40))
    objs.append(box(p + "SM_BS_Yoke", (22, 40, 18), (6, 0, 1168), pearl, collection, 1.6))
    objs.append(cyl(p + "SM_BS_PitchLock", 6.5, 12, (6, 24, 1168), (math.radians(90), 0, 0), dark, collection, 24))
    objs.append(cyl(p + "SM_BS_PowerJack", 5.5, 7, (28, -121, 33), (math.radians(90), 0, 0), dark, collection, 24))
    objs.append(box(p + "SM_BS_PCB", (84, 56, 1.6), (0, 0, 28), mats["pcb"], collection, 0.2))
    if with_receiver:
        rx = coll(p + "COL_ReceiverOnBase", collection)
        built = build_receiver(rx, mats, origin=(0, 0, 0))
        pivot = bpy.data.objects.new(p + "EMPTY_ReceiverPivot", None)
        collection.objects.link(pivot)
        pivot.rotation_euler.z = math.radians(90)
        pivot.location = (0, 10, 1146)
        for obj in built:
            obj.parent = pivot
        objs.extend(built)
        objs.append(pivot)
    return objs


def look_at(cam, target):
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()


def render(scene, path, loc, target, res, lens=50):
    cam = scene.camera
    cam.location = loc
    look_at(cam, target)
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.data.clip_start = 1
    cam.data.clip_end = 20000
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


def hide_internals(objects, hide):
    keys = ("PCB", "Battery", "Weight", "LaserModule", "Ranger", "Camera", "Diffuser")
    for obj in objects:
        if obj.type == "MESH" and any(k in obj.name for k in keys):
            obj.hide_render = hide
            obj.hide_viewport = hide


def main():
    scene = reset()
    mats = {
        "pearl": mat("MAT_Pearl", (0.93, 0.92, 0.88, 1), 0.34),
        "panel": mat("MAT_Panel", (0.78, 0.79, 0.80, 1), 0.46),
        "gray": mat("MAT_CoolGray", (0.55, 0.58, 0.62, 1), 0.42),
        "cyan": mat("MAT_Cyan", (0.05, 0.78, 0.88, 1), 0.22, 0.0, 2.4),
        "dark": mat("MAT_Dark", (0.05, 0.055, 0.06, 1), 0.32),
        "steel": mat("MAT_Steel", (0.70, 0.72, 0.74, 1), 0.24, 0.88),
        "red": mat("MAT_StatusRed", (0.82, 0.12, 0.10, 1), 0.3, 0.0, 1.2),
        "rubber": mat("MAT_Rubber", (0.10, 0.10, 0.11, 1), 0.7),
        "face": mat("MAT_Face", (0.08, 0.085, 0.09, 1), 0.42),
        "ring": mat("MAT_Ring", (0.82, 0.83, 0.84, 1), 0.36),
        "pcb": mat("MAT_PCB", (0.12, 0.40, 0.22, 1), 0.45),
        "battery": mat("MAT_Battery", (0.14, 0.14, 0.16, 1), 0.5),
    }
    root = scene.collection
    em = build_emitter(coll("COL_Emitter", root), mats)
    rx = build_receiver(coll("COL_Receiver", root), mats, origin=(340, 0, 0))
    bs = build_base(coll("COL_Base", root), mats, with_receiver=False)
    assembly = build_base(coll("COL_Assembly", root), mats, with_receiver=True, prefix="ASM_")
    apply_mods([o for o in em + rx + bs + assembly if getattr(o, "type", None) == "MESH"])

    cam_data = bpy.data.cameras.new("CAM_Hero")
    cam = bpy.data.objects.new("CAM_Hero", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    hide_internals(em + rx + bs + assembly, True)
    for obj in bs + assembly:
        if hasattr(obj, "hide_render"):
            obj.hide_render = True
            obj.hide_viewport = True
    for obj in rx:
        obj.hide_render = True
        obj.hide_viewport = True
    # Reference framing: muzzle on the left, left side visible.
    render(scene, os.path.join(OUT, "emitter-hero.png"), (340, -210, 132), (112, 0, 68), (1800, 1200), 48)
    render(scene, os.path.join(OUT, "emitter-side-hero.png"), (108, -360, 72), (108, 0, 68), (1800, 1200), 55)

    for obj in em:
        obj.hide_render = True
        obj.hide_viewport = True
    for obj in rx:
        obj.hide_render = False
        obj.hide_viewport = False
    hide_internals(rx, True)
    render(scene, os.path.join(OUT, "receiver-hero.png"), (250, -200, 140), (361, 0, 64), (1400, 1200), 50)

    for obj in rx:
        obj.hide_render = True
        obj.hide_viewport = True
    for obj in assembly:
        if hasattr(obj, "hide_render"):
            obj.hide_render = False
            obj.hide_viewport = False
    hide_internals(assembly, True)
    render(scene, os.path.join(OUT, "assembly-hero.png"), (-420, -1680, 640), (0, 0, 640), (1400, 1900), 40)

    for obj in scene.objects:
        if obj.type == "MESH":
            obj.hide_render = False
            obj.hide_viewport = False
    hide_internals([o for o in scene.objects if o.type == "MESH"], False)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    return {"blend": BLEND, "emitter": len(em), "receiver": len(rx), "base": len(bs)}


result = main()
