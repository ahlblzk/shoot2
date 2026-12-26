# -*- coding: utf-8 -*-
"""Rebuild youth emitter, receiver and base as 3D lofts matching the approved renders."""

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
    for curve in list(bpy.data.curves):
        bpy.data.curves.remove(curve)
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
    scene.world.color = (0.90, 0.91, 0.93)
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
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
    if "Coat Weight" in bsdf.inputs and metal < 0.2:
        bsdf.inputs["Coat Weight"].default_value = 0.08
        bsdf.inputs["Coat Roughness"].default_value = 0.22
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


def shade(obj, angle=38):
    mesh = obj.data
    if hasattr(mesh, "shade_smooth"):
        mesh.shade_smooth()
    else:
        for poly in mesh.polygons:
            poly.use_smooth = True
    try:
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
        obj.select_set(False)
    except Exception:
        pass
    return obj


def finish(obj, material, collection, bevel=0.0, segments=4):
    if material and obj.data.materials.find(material.name) < 0:
        obj.data.materials.append(material)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(30)
        wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        wn.keep_sharp = True
    shade(obj)
    return relink(obj, collection)


def box(name, size, loc, material, collection, bevel=0.5, rot=(0, 0, 0)):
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


def loft(name, sections, material, collection, bevel=0.0):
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
    obj = mesh_object(name, verts, faces, material, collection)
    if bevel > 0:
        finish(obj, material, collection, bevel)
    return obj


def rounded_rect_yz(x, half_w, z0, z1, radius, steps=8):
    r = min(radius, half_w - 0.25, (z1 - z0) / 2 - 0.25)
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


def rounded_rect_xy(z, cx, half_x, half_y, radius, steps=8):
    r = min(radius, half_x - 0.25, half_y - 0.25)
    pts = []
    corners = (
        (cx + half_x - r, half_y - r, 0, 90),
        (cx - half_x + r, half_y - r, 90, 180),
        (cx - half_x + r, -half_y + r, 180, 270),
        (cx + half_x - r, -half_y + r, 270, 360),
    )
    for px, py, a0, a1 in corners:
        for i in range(steps):
            ang = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((px + r * math.cos(ang), py + r * math.sin(ang), z))
    return pts


def rounded_rect_xz(y, x0, x1, z0, z1, radius, steps=8):
    r = min(radius, (x1 - x0) / 2 - 0.25, (z1 - z0) / 2 - 0.25)
    pts = []
    corners = (
        (x1 - r, z0 + r, -90, 0),
        (x1 - r, z1 - r, 0, 90),
        (x0 + r, z1 - r, 90, 180),
        (x0 + r, z0 + r, 180, 270),
    )
    for cx, cz, a0, a1 in corners:
        for i in range(steps):
            ang = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + r * math.cos(ang), y, cz + r * math.sin(ang)))
    return pts


def rounded_square_xy(z, half, radius, steps=8):
    return rounded_rect_xy(z, 0.0, half, half, radius, steps)


def prism_yz(name, yz, x0, x1, material, collection):
    n = len(yz)
    verts = [(x0, y, z) for y, z in yz] + [(x1, y, z) for y, z in yz]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
    return mesh_object(name, verts, faces, material, collection)


def boolean_op(target, cutter, operation="DIFFERENCE", solver="EXACT"):
    mod = target.modifiers.new("Bool", "BOOLEAN")
    mod.operation = operation
    try:
        mod.solver = solver
    except TypeError:
        pass
    mod.object = cutter
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    try:
        bpy.ops.object.modifier_apply(modifier=mod.name)
    except RuntimeError:
        if solver != "FLOAT":
            target.modifiers.remove(mod)
            target.select_set(False)
            return boolean_op(target, cutter, operation, "FLOAT")
        target.modifiers.remove(mod)
    target.select_set(False)
    bpy.data.objects.remove(cutter, do_unlink=True)
    return target


def apply_mods(objects):
    for obj in objects:
        if obj is None or getattr(obj, "type", None) != "MESH":
            continue
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        for mod in list(obj.modifiers):
            try:
                bpy.ops.object.modifier_apply(modifier=mod.name)
            except RuntimeError:
                pass
        obj.select_set(False)
        shade(obj)


def add_bevel(obj, width, segments=3, angle=32):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle)
    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    return obj


def build_emitter(collection, mats):
    pearl, gray, cyan, dark, steel, red = (
        mats["pearl"], mats["gray"], mats["cyan"], mats["dark"], mats["steel"], mats["red"]
    )
    objs = []

    slide = loft(
        "SM_EM_Slide",
        [
            rounded_rect_yz(0.0, 13.2, 110.4, 127.2, 4.2, 10),
            rounded_rect_yz(5.0, 14.6, 107.6, 130.4, 4.6, 10),
            rounded_rect_yz(14.0, 15.0, 106.2, 131.4, 4.4, 10),
            rounded_rect_yz(48.0, 15.1, 106.0, 131.6, 4.3, 10),
            rounded_rect_yz(150.0, 15.1, 106.0, 131.6, 4.3, 10),
            rounded_rect_yz(188.0, 14.9, 106.2, 131.2, 4.4, 10),
            rounded_rect_yz(202.0, 14.4, 107.0, 130.2, 4.6, 10),
            rounded_rect_yz(210.0, 13.4, 108.0, 128.8, 4.0, 10),
        ],
        pearl,
        collection,
    )
    for i, x in enumerate((22.0, 27.2, 32.4, 37.6, 42.8, 48.0)):
        cutter = box(
            f"SM_Cutter_SerrR_{i}", (1.15, 3.4, 13.4), (x, -14.6, 118.8),
            None, collection, 0.0, (0, math.radians(18), 0),
        )
        boolean_op(slide, cutter)
        cutter = box(
            f"SM_Cutter_SerrRR_{i}", (1.15, 3.4, 13.4), (x, 14.6, 118.8),
            None, collection, 0.0, (0, math.radians(-18), 0),
        )
        boolean_op(slide, cutter)
    for i, x in enumerate((156.0, 161.2, 166.4, 171.6, 176.8, 182.0)):
        cutter = box(
            f"SM_Cutter_SerrF_{i}", (1.15, 3.4, 13.4), (x, -14.6, 118.8),
            None, collection, 0.0, (0, math.radians(18), 0),
        )
        boolean_op(slide, cutter)
        cutter = box(
            f"SM_Cutter_SerrFR_{i}", (1.15, 3.4, 13.4), (x, 14.6, 118.8),
            None, collection, 0.0, (0, math.radians(-18), 0),
        )
        boolean_op(slide, cutter)
    panel_cut = box("SM_Cutter_SlidePanel", (78.0, 2.2, 9.2), (104.0, -15.0, 122.6), None, collection, 0.0)
    boolean_op(slide, panel_cut)
    add_bevel(slide, 0.55, 3, 28)
    objs.append(slide)

    objs.append(box("SM_EM_SidePanel", (74.0, 0.35, 8.2), (104.0, -14.55, 122.6), mats["panel"], collection, 0.18))
    objs.append(box("SM_EM_TopGroove", (124.0, 5.6, 0.55), (108.0, 0.0, 131.55), gray, collection, 0.12))

    frame = loft(
        "SM_EM_Frame",
        [
            rounded_rect_yz(58.0, 16.4, 90.0, 107.2, 4.8, 10),
            rounded_rect_yz(70.0, 17.0, 52.0, 107.2, 5.4, 10),
            rounded_rect_yz(86.0, 17.2, 49.4, 107.2, 5.6, 10),
            rounded_rect_yz(118.0, 17.2, 49.4, 107.2, 5.6, 10),
            rounded_rect_yz(123.0, 17.15, 58.0, 107.2, 5.4, 10),
            rounded_rect_yz(127.0, 17.1, 74.0, 107.2, 5.2, 10),
            rounded_rect_yz(132.0, 17.0, 84.8, 107.1, 4.8, 10),
            rounded_rect_yz(150.0, 16.8, 86.2, 107.0, 4.6, 10),
            rounded_rect_yz(174.0, 16.4, 87.4, 106.6, 4.4, 10),
            rounded_rect_yz(186.0, 15.6, 89.0, 105.8, 4.0, 10),
        ],
        pearl,
        collection,
    )
    guard = loft(
        "SM_Cutter_Guard",
        [
            rounded_rect_xz(-20.5, 80.0, 122.0, 53.0, 82.0, 11.5, 10),
            rounded_rect_xz(20.5, 80.0, 122.0, 53.0, 82.0, 11.5, 10),
        ],
        None,
        collection,
    )
    boolean_op(frame, guard)

    grip = loft(
        "SM_EM_Grip",
        [
            rounded_rect_xy(34.0, 16.8, 14.4, 16.2, 5.2, 10),
            rounded_rect_xy(44.0, 20.2, 15.4, 17.2, 5.6, 10),
            rounded_rect_xy(56.0, 24.8, 16.2, 17.6, 5.8, 10),
            rounded_rect_xy(68.0, 30.6, 16.0, 17.4, 5.6, 10),
            rounded_rect_xy(80.0, 37.2, 15.4, 17.0, 5.4, 10),
            rounded_rect_xy(92.0, 44.4, 15.2, 16.8, 5.2, 10),
            rounded_rect_xy(106.0, 51.2, 16.0, 17.0, 4.8, 10),
        ],
        pearl,
        collection,
    )
    boolean_op(frame, grip, "UNION")
    well = loft(
        "SM_Cutter_MagWell",
        [
            rounded_rect_xy(32.0, 20.6, 15.2, 13.8, 3.0, 8),
            rounded_rect_xy(48.0, 23.2, 14.4, 13.0, 2.8, 8),
        ],
        None,
        collection,
    )
    boolean_op(frame, well)
    add_bevel(frame, 1.15, 3, 30)
    objs.append(frame)

    mag = loft(
        "SM_EM_Magazine",
        [
            rounded_rect_xy(4.0, 20.4, 14.6, 13.4, 3.0, 8),
            rounded_rect_xy(12.0, 20.8, 14.8, 13.6, 3.2, 8),
            rounded_rect_xy(28.0, 22.0, 14.4, 13.2, 3.0, 8),
            rounded_rect_xy(46.0, 23.6, 13.8, 12.6, 2.8, 8),
        ],
        pearl,
        collection,
    )
    add_bevel(mag, 0.55, 3, 34)
    objs.append(mag)
    objs.append(box("SM_EM_MagFloor", (36.0, 28.8, 4.0), (20.8, 0.0, 2.0), pearl, collection, 1.2))
    objs.append(box("SM_EM_MagPanel", (18.0, 0.32, 16.0), (21.0, -13.72, 20.0), mats["panel"], collection, 0.1))
    objs.append(box("SM_EM_MagWindow", (10.4, 0.38, 6.2), (21.0, -13.84, 22.4), gray, collection, 0.08))
    objs.append(box("SM_EM_MagSlot", (8.6, 0.38, 2.0), (21.0, -13.86, 12.2), gray, collection, 0.06))

    trigger = loft(
        "SM_EM_Trigger",
        [
            rounded_rect_xy(57.5, 96.4, 2.6, 2.2, 1.2, 6),
            rounded_rect_xy(63.0, 99.6, 3.4, 2.3, 1.3, 6),
            rounded_rect_xy(69.0, 98.4, 3.2, 2.3, 1.3, 6),
            rounded_rect_xy(75.5, 94.2, 2.4, 2.1, 1.1, 6),
        ],
        dark,
        collection,
    )
    objs.append(trigger)

    objs.append(box("SM_EM_FrontSight", (3.2, 4.8, 7.0), (200.0, 0.0, 135.6), dark, collection, 0.28))
    objs.append(box("SM_EM_RearSightBase", (10.4, 12.8, 2.0), (13.5, 0.0, 132.4), dark, collection, 0.24))
    objs.append(box("SM_EM_RearSightL", (6.2, 2.6, 6.0), (13.5, -4.2, 135.8), dark, collection, 0.2))
    objs.append(box("SM_EM_RearSightR", (6.2, 2.6, 6.0), (13.5, 4.2, 135.8), dark, collection, 0.2))

    objs.append(cyl("SM_EM_LaserBezel", 5.6, 0.45, (209.55, 0.0, 122.6), (0, math.radians(90), 0), steel, collection, 48))
    objs.append(cyl("SM_EM_RangeBezel", 5.3, 0.45, (209.55, 0.0, 113.0), (0, math.radians(90), 0), steel, collection, 48))
    objs.append(cyl("SM_EM_LaserPort", 4.15, 0.9, (210.05, 0.0, 122.6), (0, math.radians(90), 0), dark, collection, 48))
    objs.append(cyl("SM_EM_RangePort", 3.95, 0.9, (210.05, 0.0, 113.0), (0, math.radians(90), 0), dark, collection, 48))

    objs.append(box("SM_EM_CalFrame", (11.2, 0.55, 8.6), (186.0, -15.15, 121.4), cyan, collection, 0.22))
    objs.append(box("SM_EM_CalWindow", (8.2, 0.62, 6.0), (186.0, -15.32, 121.4), dark, collection, 0.1))
    objs.append(box("SM_EM_StatusStrip", (128.0, 0.38, 1.35), (104.0, -15.22, 111.2), cyan, collection, 0.05))
    objs.append(box("SM_EM_FrontCyan", (6.6, 0.42, 1.8), (201.0, -15.05, 108.6), cyan, collection, 0.06))
    objs.append(cyl("SM_EM_RearLamp", 1.35, 0.55, (9.5, -15.05, 121.8), (math.radians(90), 0, 0), red, collection, 16))

    objs.append(box("SM_EM_DustGrooveA", (44.0, 0.32, 1.05), (156.0, -16.95, 96.4), gray, collection, 0.05))
    objs.append(box("SM_EM_DustGrooveB", (44.0, 0.32, 1.05), (156.0, -16.95, 91.0), gray, collection, 0.05))
    for i, x in enumerate((132.0, 136.0, 140.0, 144.0, 148.0)):
        for j, z in enumerate((93.6, 96.0, 98.4)):
            objs.append(cyl(
                f"SM_EM_SpeakerHole_{i}{j}", 0.48, 0.45, (x, -17.15, z),
                (math.radians(90), 0, 0), dark, collection, 12,
            ))

    objs.append(box("SM_EM_SlideStop", (12.8, 0.78, 3.1), (74.0, -17.15, 100.6), steel, collection, 0.18))
    objs.append(box("SM_EM_MagRelease", (6.0, 0.78, 6.0), (52.0, -17.28, 88.0), gray, collection, 0.28))

    objs.append(box("SM_EM_GripCheck", (6.4, 0.42, 26.0), (46.8, -17.22, 66.0), gray, collection, 0.06, (0, math.radians(-16), 0)))
    objs.append(box("SM_EM_GripPanelL", (15.5, 0.42, 26.5), (31.0, -17.22, 64.0), mats["panel"], collection, 0.1, (0, math.radians(-16), 0)))
    objs.append(box("SM_EM_GripPanelR", (15.5, 0.42, 26.5), (31.0, 17.22, 64.0), mats["panel"], collection, 0.1, (0, math.radians(16), 0)))
    for i in range(9):
        z = 42.0 + i * 6.0
        t = (z - 28.0) / 78.0
        cx = 18.0 + (51.0 - 18.0) * t - 15.2
        objs.append(box(f"SM_EM_Backstrap_{i:02d}", (1.15, 9.2, 1.25), (cx, 0.0, z), gray, collection, 0.04))
    for i, dx in enumerate((-2.0, 0.5, 3.0)):
        for j, z in enumerate((52.0, 57.0, 62.0, 67.0, 72.0, 77.0)):
            objs.append(box(
                f"SM_EM_GripTex_{i}{j}", (1.05, 0.28, 1.05), (45.6 + dx, -17.28, z),
                gray, collection, 0.02, (0, math.radians(-16), 0),
            ))

    objs.append(box("SM_EM_PCB", (96.0, 34.0, 1.6), (108.0, 0.0, 92.0), mats["pcb"], collection, 0.2))
    objs.append(box("SM_EM_Battery", (28.0, 20.0, 26.0), (24.0, 0.0, 18.0), mats["battery"], collection, 0.5))
    objs.append(box("SM_EM_GripWeight", (16.0, 10.0, 24.0), (30.0, 0.0, 58.0), steel, collection, 0.3))
    objs.append(box("SM_EM_SlideWeight", (34.0, 10.0, 7.0), (116.0, 0.0, 120.0), steel, collection, 0.3))
    objs.append(cyl("SM_EM_LaserModule", 4.8, 26.0, (190.0, 0.0, 122.6), (0, math.radians(90), 0), dark, collection))
    objs.append(box("SM_EM_Ranger", (15.0, 11.0, 7.5), (192.0, 0.0, 113.0), dark, collection, 0.25))
    return objs


def build_receiver(collection, mats, origin=(0.0, 0.0, 0.0), prefix=""):
    pearl, gray, cyan, dark = mats["pearl"], mats["gray"], mats["cyan"], mats["dark"]
    ox, oy, oz = origin
    p = prefix
    objs = []
    housing = loft(
        p + "SM_RX_Housing",
        [
            rounded_rect_yz(ox + 0.0, 62.0, oz + 2.0, oz + 126.0, 11.5, 10),
            rounded_rect_yz(ox + 3.0, 64.0, oz + 0.0, oz + 128.0, 12.0, 10),
            rounded_rect_yz(ox + 38.0, 64.0, oz + 0.0, oz + 128.0, 12.0, 10),
            rounded_rect_yz(ox + 42.0, 61.5, oz + 2.5, oz + 125.5, 11.0, 10),
        ],
        pearl,
        collection,
    )
    recess = loft(
        p + "SM_Cutter_RXRecess",
        [
            rounded_rect_yz(ox - 1.2, 46.5, oz + 10.0, oz + 102.0, 10.0, 10),
            rounded_rect_yz(ox + 4.2, 46.5, oz + 10.0, oz + 102.0, 10.0, 10),
        ],
        None,
        collection,
    )
    boolean_op(housing, recess)
    add_bevel(housing, 0.7, 3, 30)
    objs.append(housing)

    side = mats.get("cyan_side", cyan)
    objs.append(box(p + "SM_RX_SideL", (36.0, 10.0, 118.0), (ox + 21.0, oy - 62.2, oz + 64.0), side, collection, 2.4))
    objs.append(box(p + "SM_RX_SideR", (36.0, 10.0, 118.0), (ox + 21.0, oy + 62.2, oz + 64.0), side, collection, 2.4))
    for i in range(8):
        z = oz + 18.0 + i * 12.5
        objs.append(box(p + f"SM_RX_GrooveL_{i:02d}", (30.0, 1.3, 2.2), (ox + 21.0, oy - 67.5, z), pearl, collection, 0.08))
        objs.append(box(p + f"SM_RX_GrooveR_{i:02d}", (30.0, 1.3, 2.2), (ox + 21.0, oy + 67.5, z), pearl, collection, 0.08))

    objs.append(box(p + "SM_RX_TopStrip", (1.2, 68.0, 2.6), (ox + 0.4, oy, oz + 118.5), cyan, collection, 0.12))
    objs.append(box(p + "SM_RX_RangeWindow", (1.3, 18.0, 8.2), (ox - 0.15, oy, oz + 104.5), dark, collection, 0.22))
    for i, y in enumerate((-5.4, -1.8, 1.8, 5.4)):
        objs.append(cyl(
            p + f"SM_RX_Speaker_{i}", 0.62, 1.1, (ox - 0.2, oy + y, oz + 112.0),
            (0, math.radians(90), 0), dark, collection, 12,
        ))

    face_z = oz + 56.0
    objs.append(cyl(p + "SM_RX_Face", 40.0, 1.4, (ox + 2.4, oy, face_z), (0, math.radians(90), 0), mats["face"], collection, 80))
    for i, radius in enumerate((4, 8, 12, 16, 20, 24, 28, 32, 36)):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=radius, minor_radius=0.26, major_segments=80, minor_segments=8,
            location=(ox + 1.55, oy, face_z), rotation=(0, math.radians(90), 0),
        )
        ring = bpy.context.object
        ring.name = p + f"SM_RX_Ring_{i:02d}"
        ring.data.materials.append(mats["ring"])
        objs.append(relink(ring, collection))
    curve = bpy.data.curves.new(p + "SM_RX_Ten", "FONT")
    curve.body = "10"
    curve.size = 6.6
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.extrude = 0.1
    ten = bpy.data.objects.new(p + "SM_RX_Ten", curve)
    ten.location = (ox + 1.35, oy, face_z)
    ten.rotation_euler = (math.radians(90), 0, math.radians(-90))
    collection.objects.link(ten)
    curve.materials.append(mats["ring"])
    bpy.context.view_layer.objects.active = ten
    ten.select_set(True)
    bpy.ops.object.convert(target="MESH")
    ten = bpy.context.object
    ten.name = p + "SM_RX_Ten"
    ten.select_set(False)
    objs.append(ten)

    objs.append(box(p + "SM_RX_Mount", (16.0, 32.0, 18.0), (ox + 50.0, oy, oz + 14.0), gray, collection, 1.6))
    objs.append(box(p + "SM_RX_PCB", (1.6, 98.0, 98.0), (ox + 24.0, oy, oz + 64.0), mats["pcb"], collection, 0.2))
    objs.append(cyl(p + "SM_RX_Diffuser", 40.2, 1.6, (ox + 5.0, oy, face_z), (0, math.radians(90), 0), mats["face"], collection, 48))
    objs.append(box(p + "SM_RX_Camera", (11.0, 16.0, 16.0), (ox + 28.0, oy, face_z), dark, collection, 0.3))
    return objs


def build_base(collection, mats, with_receiver=False, prefix=""):
    pearl, gray, cyan, dark, steel, rubber = (
        mats["pearl"], mats["gray"], mats["cyan"], mats["dark"], mats["steel"], mats["rubber"]
    )
    objs = []
    p = prefix
    plinth = loft(
        p + "SM_BS_Plinth",
        [
            rounded_square_xy(18.0, 118.0, 22.0, 10),
            rounded_square_xy(22.0, 120.0, 22.0, 10),
            rounded_square_xy(34.0, 120.0, 22.0, 10),
            rounded_square_xy(42.0, 112.0, 20.0, 10),
            rounded_square_xy(48.0, 104.0, 18.0, 10),
        ],
        pearl,
        collection,
    )
    add_bevel(plinth, 0.8, 3, 30)
    objs.append(plinth)
    for i, (x, y) in enumerate(((-102.0, -102.0), (-102.0, 102.0), (102.0, -102.0), (102.0, 102.0))):
        objs.append(cyl(p + f"SM_BS_Foot_{i:02d}", 17.5, 16.0, (x, y, 12.0), (0, 0, 0), pearl, collection, 40, 1.4))
        objs.append(cyl(p + f"SM_BS_Pad_{i:02d}", 15.5, 3.6, (x, y, 1.8), (0, 0, 0), rubber, collection, 32))
    objs.append(cyl(p + "SM_BS_Flange", 27.0, 8.0, (0, 0, 52.0), (0, 0, 0), pearl, collection, 48, 0.7))
    objs.append(cyl(p + "SM_BS_Collar", 21.0, 18.0, (0, 0, 63.0), (0, 0, 0), pearl, collection, 48, 0.5))
    objs.append(cyl(p + "SM_BS_FlangeBolt", 2.2, 3.0, (16.0, 0, 57.0), (0, 0, 0), steel, collection, 16))
    objs.append(cyl(p + "SM_BS_Pole", 16.0, 1088.0, (0, 0, 612.0), (0, 0, 0), steel, collection, 48))
    objs.append(cyl(p + "SM_BS_HeightLock", 21.5, 24.0, (0, 0, 620.0), (0, 0, 0), cyan, collection, 48, 0.5))
    objs.append(box(p + "SM_BS_HeightKnob", (12.0, 10.0, 12.0), (26.0, 0, 620.0), cyan, collection, 0.5))
    objs.append(cyl(p + "SM_BS_YokeNeck", 15.0, 26.0, (0, 0, 1160.0), (0, 0, 0), pearl, collection, 40, 0.4))
    yoke = loft(
        p + "SM_BS_Yoke",
        [
            rounded_rect_yz(-8.0, 16.0, 1154.0, 1176.0, 4.0, 8),
            rounded_rect_yz(18.0, 18.0, 1152.0, 1178.0, 4.5, 8),
        ],
        pearl,
        collection,
    )
    objs.append(yoke)
    objs.append(cyl(p + "SM_BS_PitchLock", 6.2, 11.0, (6.0, 22.0, 1166.0), (math.radians(90), 0, 0), dark, collection, 24))
    objs.append(cyl(p + "SM_BS_PowerJack", 5.4, 6.5, (0.0, -121.0, 33.0), (math.radians(90), 0, 0), dark, collection, 24))
    objs.append(box(p + "SM_BS_PCB", (84.0, 56.0, 1.6), (0, 0, 28.0), mats["pcb"], collection, 0.2))
    if with_receiver:
        rx = coll(p + "COL_ReceiverOnBase", collection)
        built = build_receiver(rx, mats, origin=(0, 0, 0), prefix=p)
        pivot = bpy.data.objects.new(p + "EMPTY_ReceiverPivot", None)
        collection.objects.link(pivot)
        pivot.rotation_euler.z = math.radians(90)
        pivot.location = (0.0, 8.0, 1146.0)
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
        if getattr(obj, "type", None) == "MESH" and any(k in obj.name for k in keys):
            obj.hide_render = hide
            obj.hide_viewport = hide


def main():
    scene = reset()
    mats = {
        "pearl": mat("MAT_Pearl", (0.90, 0.91, 0.92, 1), 0.32),
        "panel": mat("MAT_Panel", (0.74, 0.76, 0.78, 1), 0.44),
        "gray": mat("MAT_CoolGray", (0.52, 0.55, 0.58, 1), 0.40),
        "cyan": mat("MAT_Cyan", (0.02, 0.70, 0.88, 1), 0.22, 0.0, 2.4),
        "cyan_side": mat("MAT_CyanSide", (0.03, 0.62, 0.78, 1), 0.28, 0.0, 0.15),
        "dark": mat("MAT_Dark", (0.04, 0.045, 0.05, 1), 0.30),
        "steel": mat("MAT_Steel", (0.68, 0.70, 0.72, 1), 0.22, 0.90),
        "red": mat("MAT_StatusRed", (0.82, 0.12, 0.10, 1), 0.28, 0.0, 1.1),
        "rubber": mat("MAT_Rubber", (0.10, 0.10, 0.11, 1), 0.72),
        "face": mat("MAT_Face", (0.07, 0.075, 0.08, 1), 0.40),
        "ring": mat("MAT_Ring", (0.84, 0.85, 0.86, 1), 0.34),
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
    for obj in em + rx + bs + assembly:
        if getattr(obj, "type", None) == "MESH" and any(k in obj.name for k in ("PCB", "Battery", "Weight", "LaserModule", "Ranger", "Camera", "Diffuser")):
            obj.hide_render = True
            obj.hide_viewport = True
    for obj in bs + assembly:
        if hasattr(obj, "hide_render"):
            obj.hide_render = True
            obj.hide_viewport = True
    for obj in rx:
        obj.hide_render = True
        obj.hide_viewport = True
    render(scene, os.path.join(OUT, "emitter-hero.png"), (355, -280, 138), (108, 0, 68), (1800, 1200), 52)
    render(scene, os.path.join(OUT, "emitter-side-hero.png"), (105, -500, 70), (105, 0, 68), (1800, 1200), 62)

    for obj in em:
        obj.hide_render = True
        obj.hide_viewport = True
    for obj in rx:
        obj.hide_render = False
        obj.hide_viewport = False
    hide_internals(rx, True)
    render(scene, os.path.join(OUT, "receiver-hero.png"), (150, -280, 145), (361, 0, 64), (1400, 1200), 50)

    for obj in rx:
        obj.hide_render = True
        obj.hide_viewport = True
    for obj in assembly:
        if hasattr(obj, "hide_render"):
            obj.hide_render = False
            obj.hide_viewport = False
    hide_internals(assembly, True)
    render(scene, os.path.join(OUT, "assembly-hero.png"), (360, -1480, 520), (0, 0, 640), (1400, 1900), 38)

    for obj in scene.objects:
        if obj.type == "MESH":
            obj.hide_render = False
            obj.hide_viewport = False
    hide_internals([o for o in scene.objects if o.type == "MESH"], True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    return {"blend": BLEND, "emitter": len(em), "receiver": len(rx), "base": len(bs)}


result = main()
