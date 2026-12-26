# -*- coding: utf-8 -*-
"""Appearance-matched structure models for emitter, receiver, and base."""

import math
import os

import bmesh
import bpy
from mathutils import Vector

ROOT = os.path.dirname(bpy.data.filepath) if bpy.data.filepath else r"d:\十环科技\十环科技\hardware\commercial\cad"
OUT = os.path.join(ROOT, "structure")
os.makedirs(OUT, exist_ok=True)
BLEND = os.path.join(ROOT, "shihuan-structure-match.blend")


def reset():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.color = (0.86, 0.87, 0.88)
    return scene


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    elif c.name not in (parent or bpy.context.scene.collection).children:
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def mat(name, color, rough=0.42, metal=0.0, emit=0.0):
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


def link(obj, collection):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def shade(obj):
    mesh = obj.data
    if hasattr(mesh, "use_auto_smooth"):
        mesh.use_auto_smooth = True
    for p in mesh.polygons:
        p.use_smooth = True


def bevel(obj, width=1.2, segments=3):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(30)
    return obj


def box(name, size, loc, material, collection, bev=1.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    obj.data.materials.append(material)
    if bev:
        bevel(obj, bev)
    shade(obj)
    return link(obj, collection)


def cyl(name, radius, depth, loc, rot, material, collection, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)
    shade(obj)
    return link(obj, collection)


def profile(name, pts, y0, y1, material, collection, bev=1.0):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    left = [bm.verts.new((x, y0, z)) for x, z in pts]
    right = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(left)
    bm.faces.new(list(reversed(right)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((left[i], left[j], right[j], right[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.data.materials.append(material)
    if bev:
        bevel(obj, bev, 3)
    shade(obj)
    return obj


def build_emitter(collection, mats):
    pearl, gray, cyan, dark, steel = mats["pearl"], mats["gray"], mats["cyan"], mats["dark"], mats["steel"]
    objs = []
    # Slide: long upper mass, muzzle at +X.
    objs.append(profile(
        "SM_EM_Slide",
        [(6, 104), (196, 104), (208, 110), (208, 126), (198, 132), (16, 132), (6, 124)],
        -16.5, 16.5, pearl, collection, 1.4,
    ))
    # Frame under the slide.
    objs.append(profile(
        "SM_EM_Frame",
        [(22, 78), (168, 76), (176, 84), (176, 106), (24, 106), (18, 96)],
        -17.5, 17.5, pearl, collection, 1.3,
    ))
    # Raked grip.
    objs.append(profile(
        "SM_EM_Grip",
        [(34, 28), (78, 34), (86, 78), (78, 96), (40, 92), (28, 70)],
        -17.0, 17.0, pearl, collection, 1.6,
    ))
    objs.append(profile(
        "SM_EM_Magazine",
        [(40, 0), (74, 4), (78, 36), (42, 32)],
        -13.5, 13.5, pearl, collection, 1.2,
    ))
    objs.append(box("SM_EM_GuardBottom", (42, 7, 4), (112, 0, 54), pearl, collection, 0.8))
    objs.append(box("SM_EM_GuardFront", (4, 7, 24), (131, 0, 66), pearl, collection, 0.7))
    objs.append(box("SM_EM_GuardRear", (4, 7, 16), (94, 0, 70), pearl, collection, 0.6))
    objs.append(box("SM_EM_Trigger", (7, 5, 16), (108, 0, 68), dark, collection, 0.6))
    objs.append(box("SM_EM_FrontSight", (10, 7, 8), (190, 0, 136), dark, collection, 0.5))
    objs.append(box("SM_EM_RearSight", (12, 14, 8), (24, 0, 136), dark, collection, 0.5))
    objs.append(cyl("SM_EM_LaserPort", 4.2, 3.0, (208.2, 0, 122), (0, math.radians(90), 0), dark, collection))
    objs.append(cyl("SM_EM_RangePort", 4.6, 3.0, (208.2, 0, 110), (0, math.radians(90), 0), dark, collection))
    objs.append(box("SM_EM_LightStrip", (118, 1.2, 2.0), (112, -16.8, 114), cyan, collection, 0.2))
    objs.append(box("SM_EM_CalWindow", (12, 1.4, 8), (176, -16.6, 120), cyan, collection, 0.3))
    objs.append(box("SM_EM_Speaker", (14, 1.2, 8), (96, -17.6, 92), gray, collection, 0.2))
    objs.append(box("SM_EM_SlideStop", (12, 2.0, 5), (78, -17.2, 100), steel, collection, 0.3))
    objs.append(box("SM_EM_MagRelease", (7, 2.2, 6), (80, -16.6, 42), dark, collection, 0.3))
    objs.append(box("SM_EM_GripPanelL", (22, 1.4, 34), (54, -17.2, 58), gray, collection, 0.3))
    objs.append(box("SM_EM_GripPanelR", (22, 1.4, 34), (54, 17.2, 58), gray, collection, 0.3))
    objs.append(box("SM_EM_RearLamp", (3.2, 3.2, 3.2), (10, 0, 120), cyan, collection, 0.2))
    # Serrations.
    for i, x in enumerate((28, 34, 40, 46, 168, 174, 180, 186)):
        objs.append(box(f"SM_EM_Serration_{i}", (2.0, 1.0, 16), (x, -16.6, 118), gray, collection, 0.15))
        objs.append(box(f"SM_EM_SerrationR_{i}", (2.0, 1.0, 16), (x, 16.6, 118), gray, collection, 0.15))
    # Internal structure, kept as separate parts for the section drawing.
    objs.append(box("SM_EM_PCB", (96, 34, 1.6), (108, 0, 92), mats["pcb"], collection, 0.2))
    objs.append(box("SM_EM_Battery", (30, 22, 28), (56, 0, 18), mats["battery"], collection, 0.6))
    objs.append(box("SM_EM_GripWeight", (18, 10, 28), (56, 0, 58), steel, collection, 0.4))
    objs.append(box("SM_EM_SlideWeight", (32, 12, 8), (120, 0, 120), steel, collection, 0.4))
    objs.append(cyl("SM_EM_LaserModule", 5.0, 28, (186, 0, 122), (0, math.radians(90), 0), dark, collection))
    objs.append(box("SM_EM_Ranger", (16, 12, 8), (188, 0, 110), dark, collection, 0.3))
    return objs


def build_receiver(collection, mats, origin=(0.0, 0.0, 0.0)):
    pearl, gray, cyan, dark = mats["pearl"], mats["gray"], mats["cyan"], mats["dark"]
    ox, oy, oz = origin
    objs = []
    objs.append(box("SM_RX_Housing", (42, 128, 128), (ox + 21, oy, oz + 64), pearl, collection, 6.0))
    objs.append(box("SM_RX_SideL", (34, 8, 108), (ox + 22, oy - 62, oz + 64), cyan, collection, 1.2))
    objs.append(box("SM_RX_SideR", (34, 8, 108), (ox + 22, oy + 62, oz + 64), cyan, collection, 1.2))
    for i, z in enumerate((28, 40, 52, 64, 76, 88)):
        objs.append(box(f"SM_RX_GrooveL_{i}", (30, 1.2, 2.0), (ox + 22, oy - 66.2, oz + z), pearl, collection, 0.1))
        objs.append(box(f"SM_RX_GrooveR_{i}", (30, 1.2, 2.0), (ox + 22, oy + 66.2, oz + z), pearl, collection, 0.1))
    objs.append(box("SM_RX_StatusStrip", (2.0, 70, 4), (ox + 1.2, oy, oz + 116), cyan, collection, 0.3))
    objs.append(box("SM_RX_TopStrip", (36, 70, 2.0), (ox + 21, oy, oz + 127.2), cyan, collection, 0.2))
    objs.append(box("SM_RX_SensorWindow", (2.2, 22, 12), (ox + 0.8, oy, oz + 100), dark, collection, 0.4))
    objs.append(cyl("SM_RX_TargetRing", 46, 3.0, (ox + 1.0, oy, oz + 58), (0, math.radians(90), 0), gray, collection))
    objs.append(cyl("SM_RX_Diffuser", 40, 1.6, (ox - 0.2, oy, oz + 58), (0, math.radians(90), 0), mats["face"], collection))
    for i, r in enumerate((4, 8, 12, 16, 20, 24, 28, 32, 36, 40)):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=r, minor_radius=0.45, major_segments=64, minor_segments=8,
            location=(ox - 1.1, oy, oz + 58), rotation=(0, math.radians(90), 0),
        )
        ring = bpy.context.object
        ring.name = f"SM_RX_Ring_{i}"
        ring.data.materials.append(mats["ring"])
        objs.append(link(ring, collection))
    objs.append(cyl("SM_RX_Mount", 14, 22, (ox + 52, oy, oz + 16), (0, math.radians(90), 0), gray, collection))
    objs.append(box("SM_RX_PCB", (1.6, 98, 98), (ox + 24, oy, oz + 64), mats["pcb"], collection, 0.2))
    return objs


def build_base(collection, mats):
    pearl, gray, cyan, dark, steel, rubber = (
        mats["pearl"], mats["gray"], mats["cyan"], mats["dark"], mats["steel"], mats["rubber"]
    )
    objs = []
    objs.append(box("SM_BS_Plinth", (240, 240, 32), (0, 0, 36), pearl, collection, 14.0))
    for i, (x, y) in enumerate(((-92, -92), (-92, 92), (92, -92), (92, 92))):
        objs.append(cyl(f"SM_BS_Foot_{i}", 20, 22, (x, y, 11), (0, 0, 0), rubber, collection))
    objs.append(cyl("SM_BS_Pole", 16, 1040, (0, 0, 568), (0, 0, 0), steel, collection, 40))
    objs.append(cyl("SM_BS_Collar", 22, 28, (0, 0, 620), (0, 0, 0), cyan, collection))
    objs.append(box("SM_BS_LockKnob", (14, 10, 12), (26, 0, 620), dark, collection, 0.6))
    objs.append(cyl("SM_BS_Flange", 28, 16, (0, 0, 56), (0, 0, 0), gray, collection))
    objs.append(box("SM_BS_Yoke", (28, 36, 24), (0, 0, 1100), gray, collection, 1.2))
    objs.append(cyl("SM_BS_PitchLock", 7, 16, (0, 22, 1100), (math.radians(90), 0, 0), dark, collection))
    objs.append(cyl("SM_BS_PowerJack", 6, 8, (70, -122, 34), (math.radians(90), 0, 0), dark, collection))
    objs.append(box("SM_BS_PCB", (84, 56, 1.6), (0, 0, 28), mats["pcb"], collection, 0.2))
    return objs


def bbox(objects):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for obj in objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        for corner in obj.bound_box:
            w = obj.matrix_world @ Vector(corner)
            mins = Vector((min(mins.x, w.x), min(mins.y, w.y), min(mins.z, w.z)))
            maxs = Vector((max(maxs.x, w.x), max(maxs.y, w.y), max(maxs.z, w.z)))
    return mins, maxs


def look_at(cam, target):
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()


def render_cam(scene, path, loc, target, lens, res, ortho=None):
    cam = scene.camera
    cam.location = loc
    look_at(cam, target)
    cam.data.clip_start = 1
    cam.data.clip_end = 20000
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
    else:
        cam.data.type = "PERSP"
        cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    scene.render.image_settings.file_format = "PNG"
    bpy.context.window.scene = scene
    bpy.ops.render.render(write_still=True)


def main():
    scene = reset()
    scene.name = "Structure3D"
    mats = {
        "pearl": mat("MAT_Pearl", (0.93, 0.92, 0.88, 1), 0.4),
        "gray": mat("MAT_CoolGray", (0.50, 0.54, 0.58, 1), 0.48),
        "cyan": mat("MAT_Cyan", (0.00, 0.78, 0.86, 1), 0.25, 0.0, 2.0),
        "dark": mat("MAT_Dark", (0.07, 0.08, 0.09, 1), 0.35),
        "steel": mat("MAT_Steel", (0.62, 0.65, 0.68, 1), 0.28, 0.85),
        "rubber": mat("MAT_Rubber", (0.14, 0.14, 0.15, 1), 0.7),
        "face": mat("MAT_Face", (0.12, 0.13, 0.14, 1), 0.5),
        "ring": mat("MAT_Ring", (0.90, 0.91, 0.92, 1), 0.4),
        "pcb": mat("MAT_PCB", (0.12, 0.38, 0.22, 1), 0.45),
        "battery": mat("MAT_Battery", (0.18, 0.18, 0.20, 1), 0.5),
    }
    em = coll("COL_Emitter")
    rx = coll("COL_Receiver")
    bs = coll("COL_Base")
    em_objs = build_emitter(em, mats)
    # Place receiver and base apart for inspection; assembly is composed later.
    rx_objs = build_receiver(rx, mats, origin=(360, 0, 0))
    bs_objs = build_base(bs, mats)
    for obj in bs_objs:
        obj.location.x += 620

    cam_data = bpy.data.cameras.new("CAM_Hero")
    cam = bpy.data.objects.new("CAM_Hero", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    light_data = bpy.data.lights.new("LGT_Key", "AREA")
    light_data.energy = 500000
    light_data.size = 400
    light = bpy.data.objects.new("LGT_Key", light_data)
    light.location = (200, -400, 400)
    scene.collection.objects.link(light)

    bpy.context.view_layer.update()
    views = {}
    # Hide internals for appearance renders.
    internals = [o for o in em_objs + rx_objs + bs_objs if any(k in o.name for k in ("PCB", "Battery", "Weight", "LaserModule", "Ranger"))]
    for obj in internals:
        obj.hide_render = True
        obj.hide_viewport = True

    views["emitter"] = os.path.join(OUT, "emitter-hero.png")
    render_cam(scene, views["emitter"], (-40, -280, 150), (110, 0, 72), 55, (1600, 1200))
    views["receiver"] = os.path.join(OUT, "receiver-hero.png")
    render_cam(scene, views["receiver"], (250, -240, 150), (381, 0, 70), 50, (1400, 1400))
    views["base"] = os.path.join(OUT, "base-hero.png")
    render_cam(scene, views["base"], (980, -820, 700), (620, 0, 560), 35, (1400, 1800))

    for obj in internals:
        obj.hide_render = False
        obj.hide_viewport = False

    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    em_min, em_max = bbox(em_objs)
    return {
        "blend": BLEND,
        "views": views,
        "emitter_bbox": [list(em_min), list(em_max)],
        "counts": {"emitter": len(em_objs), "receiver": len(rx_objs), "base": len(bs_objs)},
    }


result = main()
