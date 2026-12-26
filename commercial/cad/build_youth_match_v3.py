# -*- coding: utf-8 -*-
"""Rebuild the youth emitter, receiver and base to the approved effect-image silhouettes."""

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
        bsdf.inputs["Specular IOR Level"].default_value = 0.5
    if "Coat Weight" in bsdf.inputs and metal < 0.2:
        bsdf.inputs["Coat Weight"].default_value = 0.12
        bsdf.inputs["Coat Roughness"].default_value = 0.18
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


def shade(obj, angle=36):
    mesh = obj.data
    if hasattr(mesh, "shade_smooth"):
        mesh.shade_smooth()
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
        mod.angle_limit = math.radians(28)
    shade(obj)
    return relink(obj, collection)


def box(name, size, loc, material, collection, bevel=0.4, rot=(0, 0, 0)):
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
    return finish(obj, material, collection, bevel, 3)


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


def prism(name, xz, y0, y1, material, collection):
    n = len(xz)
    verts = [(x, y0, z) for x, z in xz] + [(x, y1, z) for x, z in xz]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
    return mesh_object(name, verts, faces, material, collection)


def arc(cx, cz, radius, a0, a1, steps=6):
    pts = []
    for i in range(steps + 1):
        ang = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + radius * math.cos(ang), cz + radius * math.sin(ang)))
    return pts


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
            if mod.name in target.modifiers:
                target.modifiers.remove(mod)
            target.select_set(False)
            return boolean_op(target, cutter, operation, "FLOAT")
        if mod.name in target.modifiers:
            target.modifiers.remove(mod)
    target.select_set(False)
    if cutter.name in bpy.data.objects:
        bpy.data.objects.remove(cutter, do_unlink=True)
    return target


def add_bevel(obj, width, segments=4, angle=30):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle)
    return obj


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


def frame_profile():
    """Side silhouette traced from emitter-youth-reset-v6, muzzle toward +X."""
    pts = []
    pts += [(22.0, 108.0), (176.0, 108.0)]
    pts += arc(182.0, 100.0, 8.0, 90, 0, 5)[1:]
    pts += [(190.0, 94.0)]
    pts += arc(182.0, 94.0, 8.0, 0, -90, 5)[1:]
    pts += [(150.0, 86.0), (142.0, 84.0)]
    pts += arc(136.0, 76.0, 8.0, 40, -40, 5)[1:]
    pts += [(128.0, 64.0)]
    pts += arc(120.0, 64.0, 8.0, 0, -90, 4)[1:]
    pts += [(96.0, 56.0)]
    pts += arc(96.0, 64.0, 8.0, -90, -180, 4)[1:]
    pts += [(88.0, 78.0)]
    pts += arc(80.0, 78.0, 8.0, 180, 120, 4)[1:]
    pts += [(70.0, 96.0), (64.0, 104.0)]
    pts += arc(52.0, 96.0, 12.0, 50, 140, 6)[1:]
    pts += [(38.0, 74.0), (30.0, 56.0), (24.0, 40.0), (20.0, 34.0)]
    pts += [(12.0, 34.0), (8.0, 42.0), (6.0, 62.0), (8.0, 86.0), (12.0, 100.0)]
    pts += arc(20.0, 102.0, 8.0, 150, 90, 4)[1:]
    # drop duplicate consecutive points
    clean = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - clean[-1][0]) > 0.15 or abs(p[1] - clean[-1][1]) > 0.15:
            clean.append(p)
    return clean


def build_emitter(collection, mats):
    pearl, gray, cyan, dark, steel, red = (
        mats["pearl"], mats["gray"], mats["cyan"], mats["dark"], mats["steel"], mats["red"]
    )
    objs = []

    slide = loft(
        "SM_EM_Slide",
        [
            rounded_rect_yz(0.0, 13.6, 110.5, 128.5, 4.6, 10),
            rounded_rect_yz(6.0, 15.2, 107.8, 131.6, 5.0, 10),
            rounded_rect_yz(16.0, 15.6, 106.6, 132.4, 4.8, 10),
            rounded_rect_yz(70.0, 15.6, 106.4, 132.6, 4.6, 10),
            rounded_rect_yz(150.0, 15.6, 106.4, 132.6, 4.6, 10),
            rounded_rect_yz(188.0, 15.4, 106.8, 132.0, 4.8, 10),
            rounded_rect_yz(202.0, 14.8, 107.6, 130.8, 5.0, 10),
            rounded_rect_yz(210.0, 13.8, 108.6, 129.4, 4.4, 10),
        ],
        pearl,
        collection,
    )
    for i, x in enumerate((24.0, 29.0, 34.0, 39.0, 44.0, 49.0, 54.0)):
        boolean_op(slide, box(f"SM_Cutter_SR_{i}", (1.2, 3.6, 14.0), (x, -15.0, 119.4), None, collection, 0.0, (0, math.radians(18), 0)))
        boolean_op(slide, box(f"SM_Cutter_SRR_{i}", (1.2, 3.6, 14.0), (x, 15.0, 119.4), None, collection, 0.0, (0, math.radians(-18), 0)))
    for i, x in enumerate((158.0, 163.0, 168.0, 173.0, 178.0, 183.0)):
        boolean_op(slide, box(f"SM_Cutter_SF_{i}", (1.2, 3.6, 14.0), (x, -15.0, 119.4), None, collection, 0.0, (0, math.radians(18), 0)))
        boolean_op(slide, box(f"SM_Cutter_SFR_{i}", (1.2, 3.6, 14.0), (x, 15.0, 119.4), None, collection, 0.0, (0, math.radians(-18), 0)))
    boolean_op(slide, box("SM_Cutter_SlidePanel", (72.0, 2.4, 8.6), (108.0, -15.4, 123.2), None, collection, 0.0))
    add_bevel(slide, 0.45, 3, 28)
    objs.append(slide)
    objs.append(box("SM_EM_SidePanel", (68.0, 0.3, 7.6), (108.0, -14.7, 123.2), mats["panel"], collection, 0.16))

    frame = prism("SM_EM_Frame", frame_profile(), -17.2, 17.2, pearl, collection)
    guard = loft(
        "SM_Cutter_Guard",
        [
            rounded_rect_xz(-21.0, 94.0, 128.0, 62.0, 86.0, 9.5, 10),
            rounded_rect_xz(21.0, 94.0, 128.0, 62.0, 86.0, 9.5, 10),
        ],
        None,
        collection,
    )
    boolean_op(frame, guard)
    add_bevel(frame, 2.2, 5, 26)
    objs.append(frame)

    mag = loft(
        "SM_EM_Magazine",
        [
            rounded_rect_xy(2.0, 15.0, 12.4, 11.8, 3.0, 8),
            rounded_rect_xy(14.0, 15.4, 12.8, 12.2, 3.2, 8),
            rounded_rect_xy(30.0, 16.2, 12.4, 11.8, 3.0, 8),
            rounded_rect_xy(46.0, 17.4, 11.6, 11.2, 2.8, 8),
        ],
        pearl,
        collection,
    )
    add_bevel(mag, 0.7, 3, 32)
    objs.append(mag)
    objs.append(box("SM_EM_MagFloor", (30.0, 26.8, 4.0), (15.0, 0.0, 2.0), pearl, collection, 1.2))
    objs.append(box("SM_EM_MagPanel", (13.0, 0.28, 11.0), (15.2, -12.35, 16.0), mats["panel"], collection, 0.1))
    objs.append(box("SM_EM_MagWindow", (6.6, 0.32, 7.5), (13.0, -12.48, 16.5), gray, collection, 0.08))

    trigger = loft(
        "SM_EM_Trigger",
        [
            rounded_rect_xy(64.0, 108.0, 2.4, 2.2, 1.2, 6),
            rounded_rect_xy(70.0, 111.2, 3.2, 2.3, 1.3, 6),
            rounded_rect_xy(76.0, 109.4, 3.0, 2.3, 1.3, 6),
            rounded_rect_xy(83.0, 105.6, 2.2, 2.1, 1.1, 6),
        ],
        dark,
        collection,
    )
    objs.append(trigger)

    objs.append(box("SM_EM_FrontSight", (3.4, 5.0, 7.2), (198.0, 0.0, 136.4), dark, collection, 0.3))
    objs.append(box("SM_EM_RearSightBase", (11.0, 13.2, 2.2), (16.0, 0.0, 133.6), dark, collection, 0.25))
    objs.append(box("SM_EM_RearSightL", (6.4, 2.6, 6.2), (16.0, -4.4, 137.0), dark, collection, 0.2))
    objs.append(box("SM_EM_RearSightR", (6.4, 2.6, 6.2), (16.0, 4.4, 137.0), dark, collection, 0.2))

    objs.append(cyl("SM_EM_LaserPort", 4.3, 1.0, (210.1, 0.0, 123.4), (0, math.radians(90), 0), dark, collection, 48))
    objs.append(cyl("SM_EM_RangePort", 4.0, 1.0, (210.1, 0.0, 113.6), (0, math.radians(90), 0), dark, collection, 48))
    objs.append(cyl("SM_EM_LaserBezel", 5.5, 0.4, (209.7, 0.0, 123.4), (0, math.radians(90), 0), steel, collection, 48))
    objs.append(cyl("SM_EM_RangeBezel", 5.2, 0.4, (209.7, 0.0, 113.6), (0, math.radians(90), 0), steel, collection, 48))

    objs.append(box("SM_EM_CalFrame", (10.6, 0.5, 8.4), (188.0, -15.55, 122.0), cyan, collection, 0.2))
    objs.append(box("SM_EM_CalWindow", (7.8, 0.55, 5.8), (188.0, -15.72, 122.0), dark, collection, 0.1))
    objs.append(box("SM_EM_StatusStrip", (132.0, 0.36, 1.5), (108.0, -15.7, 111.4), cyan, collection, 0.05))
    objs.append(cyl("SM_EM_RearLamp", 1.3, 0.5, (12.0, -15.5, 122.0), (math.radians(90), 0, 0), red, collection, 16))

    objs.append(box("SM_EM_DustGrooveA", (42.0, 0.28, 1.1), (158.0, -17.35, 97.2), gray, collection, 0.05))
    objs.append(box("SM_EM_DustGrooveB", (42.0, 0.28, 1.1), (158.0, -17.35, 92.0), gray, collection, 0.05))
    for i, x in enumerate((136.0, 140.0, 144.0, 148.0)):
        for j, z in enumerate((96.0, 98.4, 100.8)):
            objs.append(cyl(f"SM_EM_SpeakerHole_{i}{j}", 0.46, 0.4, (x, -17.4, z), (math.radians(90), 0, 0), dark, collection, 10))

    objs.append(box("SM_EM_SlideStop", (12.0, 0.7, 3.0), (78.0, -17.35, 101.5), steel, collection, 0.16))
    objs.append(box("SM_EM_MagRelease", (6.2, 0.7, 6.2), (62.0, -17.4, 92.0), gray, collection, 0.3))
    objs.append(box("SM_EM_GripPanelL", (12.0, 0.2, 22.0), (24.0, -17.26, 64.0), mats["panel"], collection, 0.08))
    objs.append(box("SM_EM_GripPanelR", (12.0, 0.2, 22.0), (24.0, 17.26, 64.0), mats["panel"], collection, 0.08))
    objs.append(box("SM_EM_GripCheck", (4.6, 0.2, 20.0), (36.0, -17.26, 62.0), gray, collection, 0.05))

    objs.append(box("SM_EM_PCB", (90.0, 26.0, 1.6), (112.0, 0.0, 96.0), mats["pcb"], collection, 0.2))
    objs.append(box("SM_EM_Battery", (26.0, 18.0, 24.0), (22.0, 0.0, 18.0), mats["battery"], collection, 0.4))
    objs.append(box("SM_EM_GripWeight", (14.0, 10.0, 22.0), (28.0, 0.0, 58.0), steel, collection, 0.3))
    objs.append(box("SM_EM_SlideWeight", (32.0, 10.0, 6.0), (116.0, 0.0, 120.0), steel, collection, 0.3))
    objs.append(cyl("SM_EM_LaserModule", 4.6, 24.0, (192.0, 0.0, 123.4), (0, math.radians(90), 0), dark, collection))
    objs.append(box("SM_EM_Ranger", (14.0, 10.0, 7.0), (194.0, 0.0, 113.6), dark, collection, 0.2))
    return objs


def build_receiver(collection, mats, origin=(0.0, 0.0, 0.0), prefix=""):
    pearl, gray, cyan, dark = mats["pearl"], mats["gray"], mats["cyan"], mats["dark"]
    ox, oy, oz = origin
    p = prefix
    objs = []
    housing = loft(
        p + "SM_RX_Housing",
        [
            rounded_rect_yz(ox + 0.0, 60.0, oz + 4.0, oz + 124.0, 12.0, 10),
            rounded_rect_yz(ox + 4.0, 64.0, oz + 0.0, oz + 128.0, 13.0, 10),
            rounded_rect_yz(ox + 38.0, 64.0, oz + 0.0, oz + 128.0, 13.0, 10),
            rounded_rect_yz(ox + 42.0, 60.0, oz + 4.0, oz + 124.0, 12.0, 10),
        ],
        pearl,
        collection,
    )
    recess = loft(
        p + "SM_Cutter_RXRecess",
        [
            rounded_rect_yz(ox - 1.0, 46.0, oz + 12.0, oz + 100.0, 12.0, 10),
            rounded_rect_yz(ox + 5.0, 46.0, oz + 12.0, oz + 100.0, 12.0, 10),
        ],
        None,
        collection,
    )
    boolean_op(housing, recess)
    add_bevel(housing, 0.6, 3, 30)
    objs.append(housing)

    side = mats["cyan_side"]
    objs.append(box(p + "SM_RX_SideL", (34.0, 8.5, 112.0), (ox + 22.0, oy - 63.2, oz + 64.0), side, collection, 2.6))
    objs.append(box(p + "SM_RX_SideR", (34.0, 8.5, 112.0), (ox + 22.0, oy + 63.2, oz + 64.0), side, collection, 2.6))
    for i in range(8):
        z = oz + 20.0 + i * 12.0
        objs.append(box(p + f"SM_RX_GrooveL_{i:02d}", (28.0, 1.2, 2.4), (ox + 22.0, oy - 67.6, z), pearl, collection, 0.08))
        objs.append(box(p + f"SM_RX_GrooveR_{i:02d}", (28.0, 1.2, 2.4), (ox + 22.0, oy + 67.6, z), pearl, collection, 0.08))

    objs.append(box(p + "SM_RX_TopStrip", (1.3, 64.0, 2.8), (ox + 0.5, oy, oz + 116.5), cyan, collection, 0.12))
    objs.append(box(p + "SM_RX_RangeWindow", (1.4, 18.0, 8.0), (ox - 0.2, oy, oz + 104.0), dark, collection, 0.3))
    for i, y in enumerate((-5.2, -1.7, 1.7, 5.2)):
        objs.append(cyl(p + f"SM_RX_Speaker_{i}", 0.6, 1.0, (ox - 0.2, oy + y, oz + 111.5), (0, math.radians(90), 0), dark, collection, 12))

    face_z = oz + 56.0
    objs.append(cyl(p + "SM_RX_Face", 40.0, 1.5, (ox + 2.6, oy, face_z), (0, math.radians(90), 0), mats["face"], collection, 80))
    for i, radius in enumerate((4, 8, 12, 16, 20, 24, 28, 32, 36)):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=radius, minor_radius=0.28, major_segments=80, minor_segments=8,
            location=(ox + 1.7, oy, face_z), rotation=(0, math.radians(90), 0),
        )
        ring = bpy.context.object
        ring.name = p + f"SM_RX_Ring_{i:02d}"
        ring.data.materials.append(mats["ring"])
        objs.append(relink(ring, collection))
    curve = bpy.data.curves.new(p + "SM_RX_Ten", "FONT")
    curve.body = "10"
    curve.size = 6.4
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.extrude = 0.1
    ten = bpy.data.objects.new(p + "SM_RX_Ten", curve)
    ten.location = (ox + 1.5, oy, face_z)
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

    objs.append(cyl(p + "SM_RX_Yoke", 14.0, 16.0, (ox + 28.0, oy, oz - 6.0), (0, 0, 0), pearl, collection, 40, 0.6))
    objs.append(box(p + "SM_RX_Mount", (22.0, 28.0, 16.0), (ox + 24.0, oy, oz + 4.0), pearl, collection, 2.0))
    objs.append(box(p + "SM_RX_PCB", (1.6, 98.0, 98.0), (ox + 24.0, oy, oz + 64.0), mats["pcb"], collection, 0.2))
    objs.append(cyl(p + "SM_RX_Diffuser", 40.2, 1.6, (ox + 5.2, oy, face_z), (0, math.radians(90), 0), mats["face"], collection, 48))
    objs.append(box(p + "SM_RX_Camera", (11.0, 16.0, 16.0), (ox + 28.0, oy, face_z), dark, collection, 0.3))
    return objs


def build_base(collection, mats, with_receiver=False, prefix=""):
    pearl, cyan, dark, steel, rubber = (
        mats["pearl"], mats["cyan"], mats["dark"], mats["steel"], mats["rubber"]
    )
    objs = []
    p = prefix
    plinth = loft(
        p + "SM_BS_Plinth",
        [
            rounded_square_xy(16.0, 112.0, 20.0, 10),
            rounded_square_xy(20.0, 120.0, 22.0, 10),
            rounded_square_xy(32.0, 120.0, 22.0, 10),
            rounded_square_xy(40.0, 110.0, 20.0, 10),
            rounded_square_xy(48.0, 100.0, 18.0, 10),
        ],
        pearl,
        collection,
    )
    add_bevel(plinth, 0.7, 3, 30)
    objs.append(plinth)
    for i, (x, y) in enumerate(((-98.0, -98.0), (-98.0, 98.0), (98.0, -98.0), (98.0, 98.0))):
        objs.append(cyl(p + f"SM_BS_FootNeck_{i:02d}", 12.0, 8.0, (x, y, 16.0), (0, 0, 0), pearl, collection, 36, 0.4))
        objs.append(cyl(p + f"SM_BS_Foot_{i:02d}", 18.0, 12.0, (x, y, 8.0), (0, 0, 0), pearl, collection, 40, 1.6))
        objs.append(cyl(p + f"SM_BS_Pad_{i:02d}", 16.0, 3.0, (x, y, 1.5), (0, 0, 0), rubber, collection, 32))
    objs.append(cyl(p + "SM_BS_Flange", 28.0, 8.0, (0, 0, 52.0), (0, 0, 0), pearl, collection, 48, 0.8))
    objs.append(cyl(p + "SM_BS_Collar", 20.0, 16.0, (0, 0, 62.0), (0, 0, 0), pearl, collection, 48, 0.5))
    for i, ang in enumerate((40, 160, 280)):
        rad = math.radians(ang)
        objs.append(cyl(p + f"SM_BS_FlangeBolt_{i}", 2.0, 2.4, (18.0 * math.cos(rad), 18.0 * math.sin(rad), 56.5), (0, 0, 0), steel, collection, 12))
    objs.append(cyl(p + "SM_BS_Pole", 16.0, 1080.0, (0, 0, 608.0), (0, 0, 0), steel, collection, 48))
    objs.append(cyl(p + "SM_BS_HeightLock", 22.0, 26.0, (0, 0, 620.0), (0, 0, 0), cyan, collection, 48, 0.6))
    objs.append(box(p + "SM_BS_HeightKnob", (12.0, 10.0, 12.0), (26.0, 0, 620.0), cyan, collection, 0.6))
    objs.append(cyl(p + "SM_BS_YokeNeck", 14.0, 22.0, (0, 0, 1156.0), (0, 0, 0), pearl, collection, 40, 0.4))
    objs.append(box(p + "SM_BS_Yoke", (28.0, 36.0, 16.0), (4.0, 0, 1168.0), pearl, collection, 2.2))
    objs.append(cyl(p + "SM_BS_PitchLock", 6.0, 10.0, (4.0, 22.0, 1168.0), (math.radians(90), 0, 0), dark, collection, 24))
    objs.append(cyl(p + "SM_BS_PowerJack", 5.2, 6.0, (0.0, -121.0, 32.0), (math.radians(90), 0, 0), dark, collection, 24))
    objs.append(box(p + "SM_BS_PCB", (84.0, 56.0, 1.6), (0, 0, 28.0), mats["pcb"], collection, 0.2))
    if with_receiver:
        rx = coll(p + "COL_ReceiverOnBase", collection)
        built = build_receiver(rx, mats, origin=(0, 0, 0), prefix=p)
        pivot = bpy.data.objects.new(p + "EMPTY_ReceiverPivot", None)
        collection.objects.link(pivot)
        pivot.rotation_euler.z = math.radians(90)
        pivot.location = (0.0, 6.0, 1148.0)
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
        "pearl": mat("MAT_Pearl", (0.93, 0.935, 0.94, 1), 0.30),
        "panel": mat("MAT_Panel", (0.78, 0.80, 0.82, 1), 0.42),
        "gray": mat("MAT_CoolGray", (0.55, 0.58, 0.61, 1), 0.40),
        "cyan": mat("MAT_Cyan", (0.05, 0.78, 0.92, 1), 0.20, 0.0, 2.8),
        "cyan_side": mat("MAT_CyanSide", (0.04, 0.68, 0.82, 1), 0.26, 0.0, 0.2),
        "dark": mat("MAT_Dark", (0.035, 0.038, 0.042, 1), 0.28),
        "steel": mat("MAT_Steel", (0.72, 0.74, 0.76, 1), 0.20, 0.92),
        "red": mat("MAT_StatusRed", (0.82, 0.12, 0.10, 1), 0.28, 0.0, 1.0),
        "rubber": mat("MAT_Rubber", (0.12, 0.12, 0.13, 1), 0.72),
        "face": mat("MAT_Face", (0.06, 0.065, 0.07, 1), 0.38),
        "ring": mat("MAT_Ring", (0.86, 0.87, 0.88, 1), 0.32),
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

    hide_internals([o for o in scene.objects if o.type == "MESH"], True)
    for obj in bs + assembly:
        if hasattr(obj, "hide_render"):
            obj.hide_render = True
            obj.hide_viewport = True
    for obj in rx:
        obj.hide_render = True
        obj.hide_viewport = True
    render(scene, os.path.join(OUT, "emitter-hero.png"), (355, -250, 122), (112, 0, 66), (1800, 1200), 46)
    render(scene, os.path.join(OUT, "emitter-side-hero.png"), (105, -520, 72), (105, 0, 70), (1800, 1200), 55)

    for obj in em:
        obj.hide_render = True
        obj.hide_viewport = True
    for obj in rx:
        obj.hide_render = False
        obj.hide_viewport = False
    hide_internals(rx, True)
    render(scene, os.path.join(OUT, "receiver-hero.png"), (160, -250, 130), (361, 0, 64), (1400, 1200), 52)

    for obj in rx:
        obj.hide_render = True
        obj.hide_viewport = True
    for obj in assembly:
        if hasattr(obj, "hide_render"):
            obj.hide_render = False
            obj.hide_viewport = False
    hide_internals(assembly, True)
    render(scene, os.path.join(OUT, "assembly-hero.png"), (320, -1500, 460), (0, 0, 640), (1400, 1900), 36)

    for obj in scene.objects:
        if obj.type == "MESH":
            obj.hide_render = False
            obj.hide_viewport = False
    hide_internals([o for o in scene.objects if o.type == "MESH"], True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    return {"blend": BLEND, "emitter": len(em), "receiver": len(rx), "base": len(bs)}


result = main()
