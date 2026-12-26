# -*- coding: utf-8 -*-
"""Rebuild emitter, receiver and base to the approved appearance renders, then render drawing views."""

import json
import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
DRAW = os.path.join(ROOT, "drawings")
EXPORT = os.path.join(ROOT, "exports")
VIEW = os.path.join(ROOT, "views")
ORTHO = os.path.join(VIEW, "ortho")
for folder in (DRAW, EXPORT, VIEW, ORTHO):
    os.makedirs(folder, exist_ok=True)

BLEND_OUT = os.path.join(ROOT, "shihuan-appearance-production.blend")
MEASURE_OUT = os.path.join(ROOT, "appearance-measure.json")

EM_L, EM_H, EM_W = 210.0, 140.0, 36.0
RX, RX_D = 128.0, 42.0
FACE_D = 80.0
BASE_S = 240.0
POLE_D = 32.0
TARGET_Z = 1200.0


def reset():
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Production"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = False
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
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def mat(name, color, rough=0.42, metal=0.0):
    m = bpy.data.materials.new(name)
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
    return relink(obj, collection)


def box(name, size, loc, material, collection, bevel=1.0, rot=(0, 0, 0), segments=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return finish(obj, material, collection, bevel, segments)


def cyl(name, radius, depth, loc, rot, material, collection, verts=48, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return finish(obj, material, collection, bevel, 2)


def torus(name, major, minor, loc, rot, material, collection):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major, minor_radius=minor, major_segments=72, minor_segments=8, location=loc, rotation=rot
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

    # Slide: long, softly radiused, muzzle face at X=210. Matches the reference pistol mass.
    slide = [
        (0, 112), (6, 108), (16, 106), (186, 106), (200, 108), (208, 114),
        (210, 120), (208, 127), (198, 131), (186, 132), (14, 132), (4, 128), (0, 122),
    ]
    objs.append(prism("SM_Emitter_Slide", slide, -15.4, 15.4, pearl, collection, 2.2))

    # Frame sits under the slide and stops before the muzzle, so the slide overhangs.
    frame = [
        (18, 92), (24, 82), (40, 78), (148, 78), (162, 84), (168, 94),
        (168, 106), (30, 106), (20, 100), (18, 94),
    ]
    objs.append(prism("SM_Emitter_Frame", frame, -17.6, 17.6, pearl, collection, 2.0))

    dust = [
        (108, 80), (118, 76), (168, 76), (176, 82), (176, 94), (168, 98), (118, 98), (108, 92),
    ]
    objs.append(prism("SM_Emitter_DustCover", dust, -13.6, 13.6, pearl, collection, 1.6))
    objs.append(box("SM_Emitter_FrameGroove", (78, 0.6, 1.4), (128, -17.7, 90), gray, collection, 0.1))

    # Grip rakes backward, as in the reference.
    grip = [
        (22, 100), (56, 102), (68, 92), (72, 76), (66, 54),
        (56, 36), (42, 24), (26, 26), (14, 40), (10, 62), (12, 84),
    ]
    objs.append(prism("SM_Emitter_Grip", grip, -16.8, 16.8, pearl, collection, 2.4))

    mag = rounded_profile(22, 56, 0, 32, 4.5, 3)
    objs.append(prism("SM_Emitter_Magazine", mag, -13.2, 13.2, pearl, collection, 1.2))
    objs.append(box("SM_Emitter_MagFloor", (38, 28, 4.0), (39, 0, 2.2), pearl, collection, 1.0))
    objs.append(box("SM_Emitter_MagWindow", (10, 0.7, 6), (39, -13.4, 16), gray, collection, 0.2))
    objs.append(box("SM_Emitter_MagButton", (8, 0.8, 3.2), (39, -13.5, 8), gray, collection, 0.2))

    guard = prism("SM_Emitter_TriggerGuard", rounded_profile(84, 132, 48, 80, 8, 4), -4.4, 4.4, pearl, collection, 1.0)
    cutter = prism("SM_Cutter_Guard", rounded_profile(94, 122, 56, 74, 5, 4), -6.0, 6.0, None, collection, 0)
    boolean_diff(guard, cutter)
    objs.append(guard)
    trigger = [(104, 74), (112, 73), (114, 66), (111, 58), (105, 57), (102, 64)]
    objs.append(prism("SM_Emitter_Trigger", trigger, -2.2, 2.2, dark, collection, 0.6))

    objs.append(box("SM_Emitter_FrontSight", (3.2, 5.2, 7.2), (200, 0, 136.2), dark, collection, 0.3))
    objs.append(box("SM_Emitter_RearSightBase", (9, 13.5, 2.4), (12, 0, 133.4), dark, collection, 0.3))
    objs.append(box("SM_Emitter_RearSightL", (5.5, 3.0, 6.4), (12, -4.4, 136.4), dark, collection, 0.25))
    objs.append(box("SM_Emitter_RearSightR", (5.5, 3.0, 6.4), (12, 4.4, 136.4), dark, collection, 0.25))

    objs.append(cyl("SM_Emitter_LaserPort", 4.0, 1.2, (209.2, 0, 123.4), (0, math.radians(90), 0), dark, collection, 36))
    objs.append(cyl("SM_Emitter_RangePort", 3.8, 1.2, (209.2, 0, 112.6), (0, math.radians(90), 0), dark, collection, 36))
    objs.append(cyl("SM_Emitter_LaserBezel", 5.2, 0.6, (208.8, 0, 123.4), (0, math.radians(90), 0), steel, collection, 36))
    objs.append(cyl("SM_Emitter_RangeBezel", 5.0, 0.6, (208.8, 0, 112.6), (0, math.radians(90), 0), steel, collection, 36))

    objs.append(box("SM_Emitter_CalFrame", (11.5, 0.8, 9.0), (186, -15.5, 121.5), cyan, collection, 0.3))
    objs.append(box("SM_Emitter_CalWindow", (8.6, 0.9, 6.4), (186, -15.7, 121.5), dark, collection, 0.2))
    objs.append(box("SM_Emitter_StatusStrip", (128, 0.7, 1.5), (108, -15.5, 111.4), cyan, collection, 0.12))
    objs.append(box("SM_Emitter_FrontCyan", (6.5, 0.8, 2.2), (198, -15.5, 108.5), cyan, collection, 0.15))
    objs.append(cyl("SM_Emitter_RearLamp", 1.5, 0.8, (8, -15.4, 122), (math.radians(90), 0, 0), red, collection, 16))

    for i, x in enumerate((108, 112, 116, 120, 124)):
        for j, z in enumerate((90.5, 93.2, 95.9)):
            objs.append(cyl(f"SM_Emitter_SpeakerHole_{i}{j}", 0.55, 0.7, (x, -17.7, z), (math.radians(90), 0, 0), dark, collection, 10))

    objs.append(box("SM_Emitter_SlideStop", (12, 1.1, 3.6), (92, -17.7, 100.5), steel, collection, 0.3))
    objs.append(box("SM_Emitter_SlideStopPin", (3.2, 1.2, 3.2), (84, -17.6, 96), steel, collection, 0.2))
    objs.append(box("SM_Emitter_MagRelease", (6.4, 1.1, 6.4), (66, -17.2, 78), gray, collection, 0.4))

    objs.append(box("SM_Emitter_GripCheckFront", (10, 0.7, 28), (64, -17.0, 58), gray, collection, 0.2))
    objs.append(box("SM_Emitter_GripPanelL", (22, 0.7, 30), (40, -17.1, 58), gray, collection, 0.25))
    objs.append(box("SM_Emitter_GripPanelR", (22, 0.7, 30), (40, 17.1, 58), gray, collection, 0.25))
    objs.append(box("SM_Emitter_GripWeight", (12, 0.6, 5), (40, -17.2, 46), gray, collection, 0.15))
    objs.append(box("SM_Emitter_SlideWeight", (42, 11, 0.8), (108, 0, 132.2), gray, collection, 0.15))

    for i, x in enumerate((22, 27, 32, 37, 42, 47)):
        objs.append(box(f"SM_Emitter_SerrRear_{i:02d}", (1.3, 0.7, 14), (x, -15.5, 119), gray, collection, 0.08, (0, math.radians(18), 0)))
        objs.append(box(f"SM_Emitter_SerrRearR_{i:02d}", (1.3, 0.7, 14), (x, 15.5, 119), gray, collection, 0.08, (0, math.radians(-18), 0)))
    for i, x in enumerate((158, 163, 168, 173, 178)):
        objs.append(box(f"SM_Emitter_SerrFront_{i:02d}", (1.3, 0.7, 14), (x, -15.5, 119), gray, collection, 0.08, (0, math.radians(18), 0)))
        objs.append(box(f"SM_Emitter_SerrFrontR_{i:02d}", (1.3, 0.7, 14), (x, 15.5, 119), gray, collection, 0.08, (0, math.radians(-18), 0)))

    for i in range(6):
        objs.append(box(f"SM_Emitter_Backstrap_{i:02d}", (1.2, 10, 1.6), (18.5, 0, 40 + i * 6), gray, collection, 0.08))

    for i, x in enumerate((60, 63.5, 67)):
        for j, z in enumerate((46, 52, 58, 64, 70)):
            objs.append(box(f"SM_Emitter_GripTex_{i}{j}", (1.6, 0.45, 1.6), (x, -17.3, z), gray, collection, 0.05))
    return objs


def build_receiver(collection, mats, origin=(0.0, 0.0, 0.0), face="-X"):
    pearl, gray, cyan, dark, face_mat, ring = (
        mats["pearl"], mats["gray"], mats["cyan"], mats["dark"], mats["face"], mats["ring"]
    )
    ox, oy, oz = origin
    objs = []
    # Housing depth along X, face toward -X when face == "-X".
    objs.append(box("SM_Receiver_Housing", (RX_D, RX, RX), (ox + RX_D / 2, oy, oz + RX / 2), pearl, collection, 8.0, segments=4))
    objs.append(box("SM_Receiver_SideL", (RX_D - 10, 6.5, RX - 16), (ox + RX_D / 2, oy - RX / 2 + 3.25, oz + RX / 2), cyan, collection, 1.4))
    objs.append(box("SM_Receiver_SideR", (RX_D - 10, 6.5, RX - 16), (ox + RX_D / 2, oy + RX / 2 - 3.25, oz + RX / 2), cyan, collection, 1.4))
    for i in range(7):
        z = oz + 24 + i * 12
        objs.append(box(f"SM_Receiver_RibL_{i:02d}", (RX_D - 12, 1.0, 2.6), (ox + RX_D / 2, oy - RX / 2 + 0.6, z), cyan, collection, 0.15))
        objs.append(box(f"SM_Receiver_RibR_{i:02d}", (RX_D - 12, 1.0, 2.6), (ox + RX_D / 2, oy + RX / 2 - 0.6, z), cyan, collection, 0.15))

    objs.append(box("SM_Receiver_StatusStrip", (1.4, 78, 3.6), (ox + 0.2, oy, oz + RX - 12), cyan, collection, 0.25))
    objs.append(box("SM_Receiver_RangeWindow", (1.5, 22, 10), (ox - 0.1, oy, oz + RX - 30), dark, collection, 0.3))
    for i, y in enumerate((-6, -2, 2, 6)):
        objs.append(cyl(f"SM_Receiver_Speaker_{i}", 0.7, 1.4, (ox - 0.2, oy + y, oz + RX - 20), (0, math.radians(90), 0), dark, collection, 10))

    face_z = oz + 54
    objs.append(cyl("SM_Receiver_Recess", 48, 4.0, (ox + 1.6, oy, face_z), (0, math.radians(90), 0), gray, collection, 64))
    objs.append(cyl("SM_Receiver_Bezel", 46.5, 2.2, (ox + 0.4, oy, face_z), (0, math.radians(90), 0), pearl, collection, 64))
    objs.append(cyl("SM_Receiver_Face", FACE_D / 2, 1.4, (ox - 0.4, oy, face_z), (0, math.radians(90), 0), face_mat, collection, 72))
    for i, radius in enumerate((4, 8, 12, 16, 20, 24, 28, 32, 36, 40)):
        objs.append(torus(f"SM_Receiver_Ring_{i:02d}", radius, 0.32, (ox - 1.2, oy, face_z), (0, math.radians(90), 0), ring, collection))
    objs.append(text_mesh("SM_Receiver_Ten", "10", (ox - 1.6, oy, face_z), (math.radians(90), 0, math.radians(-90)), 7.2, ring, collection))
    objs.append(box("SM_Receiver_Mount", (16, 36, 22), (ox + RX_D + 6, oy, oz + 14), gray, collection, 1.2))
    return objs


def build_base(collection, mats, with_receiver=False, prefix=""):
    pearl, gray, cyan, dark, steel, rubber = (
        mats["pearl"], mats["gray"], mats["cyan"], mats["dark"], mats["steel"], mats["rubber"]
    )
    objs = []
    p = prefix
    objs.append(box(p + "SM_Base_Plinth", (BASE_S, BASE_S, 28), (0, 0, 34), pearl, collection, 10.0, segments=4))
    objs.append(box(p + "SM_Base_TopDeck", (BASE_S - 20, BASE_S - 20, 3), (0, 0, 50.2), pearl, collection, 3.0))
    for i, (x, y) in enumerate(((-102, -102), (-102, 102), (102, -102), (102, 102))):
        objs.append(cyl(p + f"SM_Base_Foot_{i:02d}", 18, 16, (x, y, 12), (0, 0, 0), pearl, collection, 40, 1.0))
        objs.append(cyl(p + f"SM_Base_Pad_{i:02d}", 16, 4, (x, y, 2), (0, 0, 0), rubber, collection, 32))
    objs.append(cyl(p + "SM_Base_Collar", 24, 18, (0, 0, 58), (0, 0, 0), pearl, collection, 48, 0.8))
    objs.append(cyl(p + "SM_Base_Pole", POLE_D / 2, 1088, (0, 0, 604), (0, 0, 0), steel, collection, 48))
    objs.append(cyl(p + "SM_Base_HeightLock", 23, 28, (0, 0, 620), (0, 0, 0), cyan, collection, 48, 0.6))
    objs.append(box(p + "SM_Base_HeightKnob", (16, 12, 14), (28, 0, 620), dark, collection, 0.5))
    objs.append(cyl(p + "SM_Base_YokeNeck", 18, 22, (0, 0, 1156), (0, 0, 0), gray, collection, 40))
    objs.append(box(p + "SM_Base_Yoke", (28, 52, 24), (8, 0, 1168), gray, collection, 1.4))
    objs.append(cyl(p + "SM_Base_PitchLock", 7.5, 14, (8, 30, 1168), (math.radians(90), 0, 0), dark, collection, 24))
    objs.append(cyl(p + "SM_Base_PowerJack", 6, 8, (36, -BASE_S / 2 - 1, 34), (math.radians(90), 0, 0), dark, collection, 24))
    if with_receiver:
        rx = coll(p + "COL_ReceiverOnBase", collection)
        built = build_receiver(rx, mats, origin=(0, 0, 0))
        pivot = bpy.data.objects.new(p + "EMPTY_ReceiverPivot", None)
        collection.objects.link(pivot)
        # Built face looks toward -X. +90 deg Z turns that face toward -Y, at the shooter.
        pivot.rotation_euler.z = math.radians(90)
        pivot.location = (0, 8, TARGET_Z - 54)
        for obj in built:
            obj.parent = pivot
        objs.extend(built)
        objs.append(pivot)
    return objs


def look_at(cam, target):
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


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
        obj.hide_render = not visible
        obj.hide_viewport = not visible


def render_persp(scene, path, loc, target, res):
    cam = ensure_camera(scene)
    cam.location = loc
    look_at(cam, target)
    cam.data.type = "PERSP"
    cam.data.lens = 50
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
        if obj.type != "MESH":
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


def main():
    scene = reset()
    mats = {
        "pearl": mat("MAT_Pearl", (0.96, 0.95, 0.93, 1), 0.34),
        "gray": mat("MAT_CoolGray", (0.55, 0.58, 0.62, 1), 0.42),
        "cyan": mat("MAT_Cyan", (0.00, 0.72, 0.82, 1), 0.28),
        "dark": mat("MAT_Dark", (0.07, 0.08, 0.09, 1), 0.36),
        "steel": mat("MAT_Steel", (0.62, 0.65, 0.68, 1), 0.28, 0.75),
        "red": mat("MAT_StatusRed", (0.82, 0.12, 0.10, 1), 0.32),
        "rubber": mat("MAT_Rubber", (0.12, 0.12, 0.13, 1), 0.72),
        "face": mat("MAT_Face", (0.10, 0.11, 0.12, 1), 0.48),
        "ring": mat("MAT_Ring", (0.86, 0.87, 0.88, 1), 0.40),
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

    apply_mods(em + rx + bs + assembly)

    em_box = bbox(em)
    rx_box = bbox([o for o in rx if o.name.startswith("SM_Receiver_")])
    bs_box = bbox(bs)
    as_box = bbox(assembly)

    set_visible(bs + assembly, False)
    # Reference view: muzzle on the left, left side visible, slightly elevated 3/4.
    render_persp(scene, os.path.join(VIEW, "emitter-appearance.png"), (360, -340, 155), (100, 0, 68), (1800, 1200))
    set_visible(em, False)
    set_visible(rx, True)
    render_persp(scene, os.path.join(VIEW, "receiver-appearance.png"), (250, -200, 150), (341, 0, 64), (1400, 1200))
    set_visible(rx + bs, False)
    set_visible(assembly, True)
    render_persp(scene, os.path.join(VIEW, "assembly-appearance.png"), (-280, -1680, 640), (0, 0, 620), (1400, 1900))

    # Orthographic drawing views, 8 px/mm.
    set_visible(em, True)
    set_visible(rx + bs + assembly, False)
    render_ortho(scene, os.path.join(ORTHO, "em-side.png"), (108, -260, 70), (108, 0, 70), 260, (2080, 1280))
    render_ortho(scene, os.path.join(ORTHO, "em-front.png"), (360, 0, 70), (108, 0, 70), 80, (640, 1280))
    render_ortho(scene, os.path.join(ORTHO, "em-top.png"), (108, 0, 280), (108, 0, 70), 260, (2080, 480))

    set_visible(em, False)
    set_visible(rx, True)
    render_ortho(scene, os.path.join(ORTHO, "rx-front.png"), (250, 0, 64), (341, 0, 64), 160, (1280, 1280))
    render_ortho(scene, os.path.join(ORTHO, "rx-side.png"), (341, -260, 64), (341, 0, 64), 160, (1280, 1280))
    render_ortho(scene, os.path.join(ORTHO, "rx-rear.png"), (450, 0, 64), (341, 0, 64), 160, (1280, 1280))

    set_visible(rx, False)
    set_visible(assembly, True)
    render_ortho(scene, os.path.join(ORTHO, "sys-front.png"), (0, -1600, 640), (0, 0, 640), 1400, (1120, 1600))
    set_visible(assembly, False)
    set_visible(bs, True)
    render_ortho(scene, os.path.join(ORTHO, "bs-top.png"), (0, 0, 400), (0, 0, 30), 280, (1120, 1120))

    set_visible(em + rx + bs + assembly, True)
    export_stl(scene, em, os.path.join(EXPORT, "emitter-appearance.stl"))
    export_stl(scene, rx, os.path.join(EXPORT, "receiver-appearance.stl"))
    export_stl(scene, bs, os.path.join(EXPORT, "base-appearance.stl"))
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)

    measure = {
        "emitter": em_box,
        "receiver": rx_box,
        "base": bs_box,
        "assembly": as_box,
        "blend": BLEND_OUT,
    }
    with open(MEASURE_OUT, "w", encoding="utf-8") as fh:
        json.dump(measure, fh, ensure_ascii=False, indent=2)
    print(json.dumps(measure, ensure_ascii=False))
    return measure


result = main()
