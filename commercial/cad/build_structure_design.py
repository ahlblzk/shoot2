# -*- coding: utf-8 -*-
"""Build appearance-matched physical structure models and render drawing views."""

import json
import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "structure")
ORTHO = os.path.join(OUT, "ortho")
EXPORT = os.path.join(ROOT, "exports")
for folder in (OUT, ORTHO, EXPORT):
    os.makedirs(folder, exist_ok=True)

BLEND = os.path.join(ROOT, "shihuan-structure-design.blend")
MEASURE = os.path.join(OUT, "structure-measure.json")

EM_L, EM_H, EM_W = 210.0, 140.0, 36.0
RX, RX_D = 128.0, 42.0
FACE_D = 80.0
BASE_S = 240.0
POLE_D = 32.0
TARGET_Z = 1200.0
WALL = 2.2


def reset():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for curve in list(bpy.data.curves):
        bpy.data.curves.remove(curve)
    scene = bpy.context.scene
    scene.name = "StructureDesign"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = True
    scene.display.shading.background_type = "VIEWPORT"
    scene.display.shading.background_color = (0.93, 0.94, 0.95)
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.resolution_percentage = 100
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.color = (0.93, 0.94, 0.95)
    return scene


def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    if c.name not in parent.children:
        parent.children.link(c)
    return c


def mat(name, color, rough=0.42, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    m.diffuse_color = color
    return m


def relink(obj, collection):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def finish(obj, material, collection, bevel=0.0, segments=3):
    if material and obj.data.materials.find(material.name) < 0:
        obj.data.materials.append(material)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(40)
    mesh = obj.data
    if hasattr(mesh, "shade_smooth"):
        mesh.shade_smooth()
    return relink(obj, collection)


def box(name, size, loc, material, collection, bevel=1.0, rot=(0, 0, 0)):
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


def torus(name, major, minor, loc, rot, material, collection):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major, minor_radius=minor, major_segments=72, minor_segments=8,
        location=loc, rotation=rot,
    )
    obj = bpy.context.object
    obj.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return finish(obj, material, collection, 0)


def prism(name, xz, y0, y1, material, collection, bevel=1.2):
    n = len(xz)
    verts = [(x, y0, z) for x, z in xz] + [(x, y1, z) for x, z in xz]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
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
    return finish(obj, material, collection, bevel)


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
        if obj.type != "MESH":
            continue
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        for mod in list(obj.modifiers):
            try:
                bpy.ops.object.modifier_apply(modifier=mod.name)
            except RuntimeError:
                pass
        obj.select_set(False)


def text_mesh(name, body, loc, rot, size, material, collection):
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = body
    curve.size = size
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.extrude = 0.15
    obj = bpy.data.objects.new(name, curve)
    obj.location = loc
    obj.rotation_euler = rot
    collection.objects.link(obj)
    if material:
        curve.materials.append(material)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.object
    obj.name = name
    obj.select_set(False)
    return obj


def rounded_profile(x0, x1, z0, z1, radius, steps=4):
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


def build_emitter(collection, mats):
    pearl, gray, cyan, dark, steel, red = (
        mats["pearl"], mats["gray"], mats["cyan"], mats["dark"], mats["steel"], mats["red"]
    )
    objs = []

    slide = [
        (0, 110), (6, 106), (18, 104), (192, 104), (204, 107), (210, 114),
        (210, 128), (202, 132), (16, 132), (4, 128), (0, 122),
    ]
    objs.append(prism("SM_EM_Slide", slide, -15.2, 15.2, pearl, collection, 1.8))

    frame = [
        (20, 94), (28, 84), (46, 80), (150, 80), (164, 86), (170, 96),
        (170, 106), (32, 106), (22, 100),
    ]
    objs.append(prism("SM_EM_Frame", frame, -17.4, 17.4, pearl, collection, 1.6))

    dust = [
        (112, 82), (122, 78), (168, 78), (176, 84), (176, 96), (168, 100), (122, 100), (112, 94),
    ]
    objs.append(prism("SM_EM_DustCover", dust, -13.4, 13.4, pearl, collection, 1.4))
    objs.append(box("SM_EM_FrameGroove", (72, 0.6, 1.3), (132, -17.5, 91), gray, collection, 0.1))

    grip = [
        (34, 102), (68, 104), (80, 90), (76, 70), (66, 48),
        (52, 28), (32, 24), (16, 34), (10, 56), (14, 80), (24, 94),
    ]
    objs.append(prism("SM_EM_Grip", grip, -16.6, 16.6, pearl, collection, 2.2))

    mag = rounded_profile(24, 58, 0, 34, 4.2, 3)
    objs.append(prism("SM_EM_Magazine", mag, -13.0, 13.0, pearl, collection, 1.1))
    objs.append(box("SM_EM_MagFloor", (40, 28, 4.2), (41, 0, 2.2), pearl, collection, 1.0))
    objs.append(box("SM_EM_MagWindow", (10, 0.7, 6), (41, -13.3, 16), gray, collection, 0.2))
    objs.append(box("SM_EM_MagButton", (8, 0.8, 3.2), (41, -13.4, 8), gray, collection, 0.2))

    guard = prism(
        "SM_EM_TriggerGuard", rounded_profile(86, 134, 50, 82, 8, 4),
        -4.6, 4.6, pearl, collection, 1.0,
    )
    cutter = prism("SM_Cutter_Guard", rounded_profile(96, 124, 58, 76, 5, 4), -6.2, 6.2, None, collection, 0)
    boolean_diff(guard, cutter)
    objs.append(guard)
    trigger = [(106, 76), (114, 75), (116, 68), (113, 59), (107, 58), (104, 66)]
    objs.append(prism("SM_EM_Trigger", trigger, -2.2, 2.2, dark, collection, 0.5))

    objs.append(box("SM_EM_FrontSight", (3.4, 5.4, 7.4), (200, 0, 136.4), dark, collection, 0.3))
    objs.append(box("SM_EM_RearSightBase", (9.2, 13.6, 2.4), (12, 0, 133.4), dark, collection, 0.3))
    objs.append(box("SM_EM_RearSightL", (5.6, 3.0, 6.4), (12, -4.4, 136.4), dark, collection, 0.25))
    objs.append(box("SM_EM_RearSightR", (5.6, 3.0, 6.4), (12, 4.4, 136.4), dark, collection, 0.25))

    objs.append(cyl("SM_EM_LaserPort", 4.0, 1.4, (209.4, 0, 123.6), (0, math.radians(90), 0), dark, collection, 36))
    objs.append(cyl("SM_EM_RangePort", 3.8, 1.4, (209.4, 0, 112.8), (0, math.radians(90), 0), dark, collection, 36))
    objs.append(cyl("SM_EM_LaserBezel", 5.3, 0.6, (208.9, 0, 123.6), (0, math.radians(90), 0), steel, collection, 36))
    objs.append(cyl("SM_EM_RangeBezel", 5.0, 0.6, (208.9, 0, 112.8), (0, math.radians(90), 0), steel, collection, 36))

    objs.append(box("SM_EM_CalFrame", (11.6, 0.8, 9.0), (186, -15.4, 121.6), cyan, collection, 0.3))
    objs.append(box("SM_EM_CalWindow", (8.6, 0.9, 6.4), (186, -15.6, 121.6), dark, collection, 0.2))
    objs.append(box("SM_EM_StatusStrip", (126, 0.7, 1.6), (108, -15.4, 111.2), cyan, collection, 0.12))
    objs.append(box("SM_EM_FrontCyan", (6.4, 0.8, 2.2), (198, -15.4, 108.4), cyan, collection, 0.15))
    objs.append(cyl("SM_EM_RearLamp", 1.5, 0.8, (8, -15.3, 122), (math.radians(90), 0, 0), red, collection, 16))

    for i, x in enumerate((110, 114, 118, 122, 126)):
        for j, z in enumerate((90.6, 93.3, 96.0)):
            objs.append(cyl(
                f"SM_EM_SpeakerHole_{i}{j}", 0.55, 0.7, (x, -17.6, z),
                (math.radians(90), 0, 0), dark, collection, 10,
            ))

    objs.append(box("SM_EM_SlideStop", (12, 1.1, 3.6), (92, -17.6, 100.6), steel, collection, 0.3))
    objs.append(box("SM_EM_SlideStopPin", (3.2, 1.2, 3.2), (84, -17.5, 96), steel, collection, 0.2))
    objs.append(box("SM_EM_MagRelease", (6.4, 1.1, 6.4), (66, -17.1, 78), gray, collection, 0.4))
    objs.append(box("SM_EM_GripCheckFront", (10, 0.7, 28), (64, -16.9, 58), gray, collection, 0.2))
    objs.append(box("SM_EM_GripPanelL", (22, 0.7, 30), (40, -17.0, 58), gray, collection, 0.25))
    objs.append(box("SM_EM_GripPanelR", (22, 0.7, 30), (40, 17.0, 58), gray, collection, 0.25))

    for i, x in enumerate((22, 27, 32, 37, 42, 47)):
        objs.append(box(
            f"SM_EM_SerrRear_{i:02d}", (1.3, 0.7, 14), (x, -15.4, 119),
            gray, collection, 0.08, (0, math.radians(18), 0),
        ))
        objs.append(box(
            f"SM_EM_SerrRearR_{i:02d}", (1.3, 0.7, 14), (x, 15.4, 119),
            gray, collection, 0.08, (0, math.radians(-18), 0),
        ))
    for i, x in enumerate((158, 163, 168, 173, 178)):
        objs.append(box(
            f"SM_EM_SerrFront_{i:02d}", (1.3, 0.7, 14), (x, -15.4, 119),
            gray, collection, 0.08, (0, math.radians(18), 0),
        ))
        objs.append(box(
            f"SM_EM_SerrFrontR_{i:02d}", (1.3, 0.7, 14), (x, 15.4, 119),
            gray, collection, 0.08, (0, math.radians(-18), 0),
        ))
    for i in range(6):
        objs.append(box(f"SM_EM_Backstrap_{i:02d}", (1.2, 10, 1.6), (18.2, 0, 40 + i * 6), gray, collection, 0.08))
    for i, x in enumerate((60, 63.5, 67)):
        for j, z in enumerate((46, 52, 58, 64, 70)):
            objs.append(box(f"SM_EM_GripTex_{i}{j}", (1.6, 0.45, 1.6), (x, -17.2, z), gray, collection, 0.05))

    # Internal structure, shown on the section view.
    objs.append(box("SM_EM_PCB", (96.0, 34.0, 1.6), (108, 0, 92.4), mats["pcb"], collection, 0.2))
    objs.append(box("SM_EM_Battery", (30, 22, 28), (41, 0, 18), mats["battery"], collection, 0.6))
    objs.append(box("SM_EM_GripWeight", (18, 12, 26), (42, 0, 58), steel, collection, 0.4))
    objs.append(box("SM_EM_SlideWeight", (36, 12, 8), (118, 0, 120), steel, collection, 0.4))
    objs.append(cyl("SM_EM_LaserModule", 5.0, 28, (188, 0, 123.6), (0, math.radians(90), 0), dark, collection))
    objs.append(box("SM_EM_Ranger", (16, 12, 8), (190, 0, 112.8), dark, collection, 0.3))
    return objs


def build_receiver(collection, mats, origin=(0.0, 0.0, 0.0)):
    pearl, gray, cyan, dark, face_mat, ring = (
        mats["pearl"], mats["gray"], mats["cyan"], mats["dark"], mats["face"], mats["ring"]
    )
    ox, oy, oz = origin
    objs = []
    objs.append(box("SM_RX_Housing", (RX_D, RX, RX), (ox + RX_D / 2, oy, oz + RX / 2), pearl, collection, 10.0))
    objs.append(box("SM_RX_SideL", (RX_D - 10, 6.8, RX - 16), (ox + RX_D / 2, oy - RX / 2 + 3.4, oz + RX / 2), cyan, collection, 1.4))
    objs.append(box("SM_RX_SideR", (RX_D - 10, 6.8, RX - 16), (ox + RX_D / 2, oy + RX / 2 - 3.4, oz + RX / 2), cyan, collection, 1.4))
    for i in range(7):
        z = oz + 24 + i * 12
        objs.append(box(f"SM_RX_RibL_{i:02d}", (RX_D - 12, 1.1, 2.4), (ox + RX_D / 2, oy - RX / 2 + 0.4, z), pearl, collection, 0.12))
        objs.append(box(f"SM_RX_RibR_{i:02d}", (RX_D - 12, 1.1, 2.4), (ox + RX_D / 2, oy + RX / 2 - 0.4, z), pearl, collection, 0.12))

    objs.append(box("SM_RX_StatusStrip", (1.5, 78, 3.6), (ox + 0.2, oy, oz + RX - 12), cyan, collection, 0.25))
    objs.append(box("SM_RX_TopStrip", (28, 78, 1.6), (ox + 16, oy, oz + RX - 0.4), cyan, collection, 0.2))
    objs.append(box("SM_RX_RangeWindow", (1.6, 22, 10), (ox - 0.1, oy, oz + RX - 30), dark, collection, 0.3))
    for i, y in enumerate((-6, -2, 2, 6)):
        objs.append(cyl(f"SM_RX_Speaker_{i}", 0.7, 1.4, (ox - 0.2, oy + y, oz + RX - 20), (0, math.radians(90), 0), dark, collection, 10))

    face_z = oz + 54
    objs.append(cyl("SM_RX_Recess", 48, 4.0, (ox + 1.6, oy, face_z), (0, math.radians(90), 0), gray, collection, 64))
    objs.append(cyl("SM_RX_Bezel", 46.5, 2.2, (ox + 0.4, oy, face_z), (0, math.radians(90), 0), pearl, collection, 64))
    objs.append(cyl("SM_RX_Face", FACE_D / 2, 1.4, (ox - 0.4, oy, face_z), (0, math.radians(90), 0), face_mat, collection, 72))
    for i, radius in enumerate((4, 8, 12, 16, 20, 24, 28, 32, 36, 40)):
        objs.append(torus(f"SM_RX_Ring_{i:02d}", radius, 0.32, (ox - 1.2, oy, face_z), (0, math.radians(90), 0), ring, collection))
    objs.append(text_mesh("SM_RX_Ten", "10", (ox - 1.6, oy, face_z), (math.radians(90), 0, math.radians(-90)), 7.2, ring, collection))
    objs.append(box("SM_RX_Mount", (16, 36, 22), (ox + RX_D + 6, oy, oz + 14), gray, collection, 1.2))

    objs.append(box("SM_RX_PCB", (1.6, 98, 98), (ox + 24, oy, oz + 64), mats["pcb"], collection, 0.2))
    objs.append(cyl("SM_RX_Diffuser", 41, 2.0, (ox + 4.0, oy, face_z), (0, math.radians(90), 0), mats["face"], collection, 48))
    objs.append(box("SM_RX_Camera", (12, 18, 18), (ox + 28, oy, face_z), dark, collection, 0.4))
    objs.append(cyl("SM_RX_Filter", 8, 2.0, (ox + 20, oy, face_z), (0, math.radians(90), 0), mats["cyan"], collection, 24))
    return objs


def build_base(collection, mats, with_receiver=False, prefix=""):
    pearl, gray, cyan, dark, steel, rubber = (
        mats["pearl"], mats["gray"], mats["cyan"], mats["dark"], mats["steel"], mats["rubber"]
    )
    objs = []
    p = prefix
    objs.append(box(p + "SM_BS_Plinth", (BASE_S, BASE_S, 28), (0, 0, 34), pearl, collection, 12.0))
    objs.append(box(p + "SM_BS_TopDeck", (BASE_S - 18, BASE_S - 18, 3.2), (0, 0, 50.4), pearl, collection, 3.0))
    for i, (x, y) in enumerate(((-108, -108), (-108, 108), (108, -108), (108, 108))):
        objs.append(cyl(p + f"SM_BS_Foot_{i:02d}", 20, 16, (x, y, 12), (0, 0, 0), pearl, collection, 40, 1.0))
        objs.append(cyl(p + f"SM_BS_Pad_{i:02d}", 17, 4, (x, y, 2), (0, 0, 0), rubber, collection, 32))
    objs.append(cyl(p + "SM_BS_Collar", 24, 18, (0, 0, 58), (0, 0, 0), pearl, collection, 48, 0.8))
    objs.append(cyl(p + "SM_BS_Pole", POLE_D / 2, 1088, (0, 0, 604), (0, 0, 0), steel, collection, 48))
    objs.append(cyl(p + "SM_BS_HeightLock", 23, 28, (0, 0, 620), (0, 0, 0), cyan, collection, 48, 0.6))
    objs.append(box(p + "SM_BS_HeightKnob", (16, 12, 14), (28, 0, 620), dark, collection, 0.5))
    objs.append(cyl(p + "SM_BS_YokeNeck", 18, 22, (0, 0, 1156), (0, 0, 0), gray, collection, 40))
    objs.append(box(p + "SM_BS_Yoke", (28, 52, 24), (8, 0, 1168), gray, collection, 1.4))
    objs.append(cyl(p + "SM_BS_PitchLock", 7.5, 14, (8, 30, 1168), (math.radians(90), 0, 0), dark, collection, 24))
    objs.append(cyl(p + "SM_BS_PowerJack", 6, 8, (36, -BASE_S / 2 - 1, 34), (math.radians(90), 0, 0), dark, collection, 24))
    objs.append(box(p + "SM_BS_PCB", (84, 56, 1.6), (0, 0, 28), mats["pcb"], collection, 0.2))
    if with_receiver:
        rx = coll(p + "COL_ReceiverOnBase", collection)
        built = build_receiver(rx, mats, origin=(0, 0, 0))
        pivot = bpy.data.objects.new(p + "EMPTY_ReceiverPivot", None)
        collection.objects.link(pivot)
        pivot.rotation_euler.z = math.radians(90)
        pivot.location = (0, 8, TARGET_Z - 54)
        for obj in built:
            obj.parent = pivot
        objs.extend(built)
        objs.append(pivot)
    return objs


def look_at(cam, target):
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()


def ensure_camera(scene):
    if scene.camera is None:
        data = bpy.data.cameras.new("CAM_Hero")
        cam = bpy.data.objects.new("CAM_Hero", data)
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam = scene.camera
    cam.data.clip_start = 1
    cam.data.clip_end = 20000
    cam.data.sensor_fit = "HORIZONTAL"
    return cam


def set_visible(objects, visible):
    for obj in objects:
        if obj is None:
            continue
        obj.hide_render = not visible
        obj.hide_viewport = not visible


def hide_named(objects, keys, hide):
    for obj in objects:
        if any(k in obj.name for k in keys):
            obj.hide_render = hide
            obj.hide_viewport = hide


def render_persp(scene, path, loc, target, res, lens=50):
    cam = ensure_camera(scene)
    cam.location = loc
    look_at(cam, target)
    cam.data.type = "PERSP"
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    scene.display.shading.background_color = (0.93, 0.94, 0.95)
    bpy.ops.render.render(write_still=True)


def render_ortho(scene, path, loc, target, ortho_scale, res):
    cam = ensure_camera(scene)
    cam.location = loc
    look_at(cam, target)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ortho_scale
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    scene.display.shading.light = "STUDIO"
    scene.display.shading.background_color = (1, 1, 1)
    scene.world.color = (1, 1, 1)
    bpy.ops.render.render(write_still=True)
    scene.display.shading.background_color = (0.93, 0.94, 0.95)
    scene.world.color = (0.93, 0.94, 0.95)


def bbox(objects):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    bpy.context.view_layer.update()
    for obj in objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        for corner in obj.bound_box:
            w = obj.matrix_world @ Vector(corner)
            mins.x, mins.y, mins.z = min(mins.x, w.x), min(mins.y, w.y), min(mins.z, w.z)
            maxs.x, maxs.y, maxs.z = max(maxs.x, w.x), max(maxs.y, w.y), max(maxs.z, w.z)
    return [list(mins), list(maxs)]


def export_stl(scene, objects, path):
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        if obj.name in scene.objects and obj.type == "MESH":
            obj.hide_set(False)
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)


INTERNAL = ("PCB", "Battery", "Weight", "LaserModule", "Ranger", "Cavity", "Camera", "Diffuser", "Filter")
SHELL = ("Slide", "Frame", "Grip", "DustCover", "Housing", "Plinth", "TopDeck", "Magazine")


def main():
    scene = reset()
    mats = {
        "pearl": mat("MAT_Pearl", (0.93, 0.92, 0.88, 1), 0.36),
        "gray": mat("MAT_CoolGray", (0.52, 0.56, 0.60, 1), 0.44),
        "cyan": mat("MAT_Cyan", (0.00, 0.74, 0.84, 1), 0.28),
        "dark": mat("MAT_Dark", (0.07, 0.08, 0.09, 1), 0.36),
        "steel": mat("MAT_Steel", (0.62, 0.65, 0.68, 1), 0.28, 0.78),
        "red": mat("MAT_StatusRed", (0.82, 0.12, 0.10, 1), 0.32),
        "rubber": mat("MAT_Rubber", (0.12, 0.12, 0.13, 1), 0.72),
        "face": mat("MAT_Face", (0.10, 0.11, 0.12, 1), 0.48),
        "ring": mat("MAT_Ring", (0.86, 0.87, 0.88, 1), 0.40),
        "pcb": mat("MAT_PCB", (0.12, 0.42, 0.24, 1), 0.45),
        "battery": mat("MAT_Battery", (0.16, 0.16, 0.18, 1), 0.5),
        "cavity": mat("MAT_Cavity", (0.78, 0.80, 0.82, 1), 0.55),
    }
    root = scene.collection
    em_col = coll("COL_Emitter", root)
    rx_col = coll("COL_Receiver", root)
    bs_col = coll("COL_Base", root)
    as_col = coll("COL_Assembly", root)

    em = build_emitter(em_col, mats)
    rx = build_receiver(rx_col, mats, origin=(320, 0, 0))
    bs = build_base(bs_col, mats, with_receiver=False)
    assembly = build_base(as_col, mats, with_receiver=True, prefix="ASM_")
    apply_mods([o for o in em + rx + bs + assembly if o.type == "MESH"])

    hide_named(em + rx + bs + assembly, INTERNAL, True)
    em_box = bbox(em)
    rx_box = bbox([o for o in rx if o.name.startswith("SM_RX_")])
    bs_box = bbox(bs)
    as_box = bbox(assembly)

    set_visible(bs + assembly, False)
    # Reference camera: left side visible, muzzle toward the left of frame.
    render_persp(scene, os.path.join(OUT, "emitter-hero.png"), (-70, -300, 148), (108, 0, 68), (1800, 1200), 50)
    render_persp(scene, os.path.join(OUT, "emitter-side-hero.png"), (105, -400, 72), (105, 0, 68), (1800, 1200), 50)
    set_visible(em, False)
    set_visible(rx, True)
    render_persp(scene, os.path.join(OUT, "receiver-hero.png"), (250, -210, 150), (341, 0, 64), (1400, 1200), 50)
    set_visible(rx + bs, False)
    set_visible(assembly, True)
    render_persp(scene, os.path.join(OUT, "assembly-hero.png"), (-220, -1500, 620), (0, 0, 640), (1400, 1900), 45)

    set_visible(em, True)
    set_visible(rx + bs + assembly, False)
    render_ortho(scene, os.path.join(ORTHO, "em-side.png"), (105, -280, 70), (105, 0, 70), 250, (2000, 1280))
    render_ortho(scene, os.path.join(ORTHO, "em-front.png"), (360, 0, 70), (105, 0, 70), 90, (720, 1280))
    render_ortho(scene, os.path.join(ORTHO, "em-top.png"), (105, 0, 300), (105, 0, 70), 250, (2000, 480))
    hide_named(em, SHELL, True)
    hide_named(em, INTERNAL, False)
    render_ortho(scene, os.path.join(ORTHO, "em-section.png"), (105, -280, 70), (105, 0, 70), 250, (2000, 1280))
    hide_named(em, SHELL, False)
    hide_named(em, INTERNAL, True)

    set_visible(em, False)
    set_visible(rx, True)
    render_ortho(scene, os.path.join(ORTHO, "rx-front.png"), (250, 0, 64), (341, 0, 64), 160, (1280, 1280))
    render_ortho(scene, os.path.join(ORTHO, "rx-side.png"), (341, -260, 64), (341, 0, 64), 160, (1280, 1280))
    render_ortho(scene, os.path.join(ORTHO, "rx-rear.png"), (460, 0, 64), (341, 0, 64), 160, (1280, 1280))
    hide_named(rx, ("Housing", "SideL", "SideR", "RibL", "RibR"), True)
    hide_named(rx, INTERNAL, False)
    render_ortho(scene, os.path.join(ORTHO, "rx-section.png"), (341, -260, 64), (341, 0, 64), 160, (1280, 1280))
    hide_named(rx, ("Housing", "SideL", "SideR", "RibL", "RibR"), False)
    hide_named(rx, INTERNAL, True)

    set_visible(rx, False)
    set_visible(assembly, True)
    render_ortho(scene, os.path.join(ORTHO, "sys-front.png"), (0, -1700, 640), (0, 0, 640), 1420, (1120, 1680))
    set_visible(assembly, False)
    set_visible(bs, True)
    render_ortho(scene, os.path.join(ORTHO, "bs-side.png"), (0, -700, 620), (0, 0, 620), 1420, (1120, 1680))
    render_ortho(scene, os.path.join(ORTHO, "bs-top.png"), (0, 0, 420), (0, 0, 30), 320, (1280, 1280))
    hide_named(bs, ("Plinth", "TopDeck"), True)
    hide_named(bs, ("PCB",), False)
    render_ortho(scene, os.path.join(ORTHO, "bs-section.png"), (0, 0, 420), (0, 0, 30), 320, (1280, 1280))
    hide_named(bs, ("Plinth", "TopDeck"), False)
    hide_named(bs, INTERNAL, True)

    set_visible(em + rx + bs + assembly, True)
    hide_named(em + rx + bs + assembly, INTERNAL, True)
    export_stl(scene, [o for o in em if o.type == "MESH" and not any(k in o.name for k in INTERNAL)], os.path.join(EXPORT, "emitter-structure.stl"))
    export_stl(scene, [o for o in rx if o.type == "MESH" and not any(k in o.name for k in INTERNAL)], os.path.join(EXPORT, "receiver-structure.stl"))
    export_stl(scene, [o for o in bs if o.type == "MESH" and not any(k in o.name for k in INTERNAL)], os.path.join(EXPORT, "base-structure.stl"))
    hide_named(em + rx + bs + assembly, INTERNAL, False)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)

    measure = {
        "emitter": em_box,
        "receiver": rx_box,
        "base": bs_box,
        "assembly": as_box,
        "wall": WALL,
        "blend": BLEND,
    }
    with open(MEASURE, "w", encoding="utf-8") as fh:
        json.dump(measure, fh, ensure_ascii=False, indent=2)
    print(json.dumps(measure, ensure_ascii=False))
    return measure


result = main()
