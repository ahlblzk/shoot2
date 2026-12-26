# -*- coding: utf-8 -*-
"""Rebuild the youth emitter to the approved effect image and save the Blender source."""

import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "structure")
os.makedirs(OUT, exist_ok=True)
BLEND = os.path.join(ROOT, "shihuan-youth-match.blend")
EMITTER_BLEND = os.path.join(ROOT, "shihuan-emitter-youth.blend")


def mat(name, color, rough=0.34, metal=0.0, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.48
    if "Coat Weight" in bsdf.inputs and metal < 0.2:
        bsdf.inputs["Coat Weight"].default_value = 0.10
        bsdf.inputs["Coat Roughness"].default_value = 0.20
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
    try:
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.shade_auto_smooth(angle=math.radians(34))
        obj.select_set(False)
    except Exception:
        pass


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


def box(name, size, loc, material, collection, bevel=0.3, rot=(0, 0, 0)):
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


def rounded_rect_yz(x, half_w, z0, z1, radius, steps=10):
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


def rounded_rect_xy(z, cx, half_x, half_y, radius, steps=10):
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


def rounded_rect_xz(y, x0, x1, z0, z1, radius, steps=10):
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
            if mod.name in [m.name for m in target.modifiers]:
                target.modifiers.remove(mod)
            target.select_set(False)
            return boolean_op(target, cutter, operation, "FLOAT")
        if mod.name in [m.name for m in target.modifiers]:
            target.modifiers.remove(mod)
    target.select_set(False)
    if cutter.name in bpy.data.objects:
        bpy.data.objects.remove(cutter, do_unlink=True)
    return target


def add_bevel(obj, width, segments=4, angle=28):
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
    """Side silhouette: dust cover, trigger guard and raked grip. Muzzle is +X."""
    pts = []
    pts += [(30.0, 106.8), (164.0, 106.8)]
    pts += arc(174.0, 98.4, 8.4, 90, 0, 6)[1:]
    pts += [(182.4, 92.0)]
    pts += arc(174.0, 92.0, 8.4, 0, -90, 6)[1:]
    pts += [(150.0, 83.6), (142.0, 82.4)]
    pts += arc(136.0, 72.0, 10.0, 70, -20, 6)[1:]
    pts += [(140.5, 60.0)]
    pts += arc(130.0, 60.0, 10.5, 0, -90, 5)[1:]
    pts += [(96.0, 49.5)]
    pts += arc(96.0, 60.0, 10.5, -90, -175, 5)[1:]
    pts += [(86.5, 78.0), (82.0, 92.0), (76.0, 102.5)]
    # grip front strap, raked back toward the rear
    pts += [(70.0, 88.0), (66.5, 72.0), (61.5, 54.0), (56.5, 40.0), (52.5, 34.0)]
    pts += [(20.0, 35.0), (16.5, 48.0), (17.0, 64.0), (20.0, 80.0), (24.0, 94.0), (28.5, 103.0)]
    pts += arc(32.0, 102.5, 7.5, 168, 90, 5)[1:]
    clean = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - clean[-1][0]) > 0.12 or abs(p[1] - clean[-1][1]) > 0.12:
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
            rounded_rect_yz(0.0, 13.4, 111.0, 128.8, 4.8),
            rounded_rect_yz(5.0, 15.0, 108.2, 131.8, 5.2),
            rounded_rect_yz(14.0, 15.5, 106.8, 132.8, 5.0),
            rounded_rect_yz(60.0, 15.6, 106.6, 133.0, 4.8),
            rounded_rect_yz(145.0, 15.6, 106.6, 133.0, 4.8),
            rounded_rect_yz(186.0, 15.4, 107.0, 132.4, 5.0),
            rounded_rect_yz(201.0, 14.6, 107.8, 131.0, 5.2),
            rounded_rect_yz(210.0, 13.6, 108.8, 129.6, 4.6),
        ],
        pearl,
        collection,
    )
    for i, x in enumerate((22.0, 27.0, 32.0, 37.0, 42.0, 47.0, 52.0)):
        boolean_op(slide, box(f"SM_Cutter_SR_{i}", (1.15, 3.8, 14.2), (x, -15.1, 119.6), None, collection, 0.0, (0, math.radians(17), 0)))
        boolean_op(slide, box(f"SM_Cutter_SRR_{i}", (1.15, 3.8, 14.2), (x, 15.1, 119.6), None, collection, 0.0, (0, math.radians(-17), 0)))
    for i, x in enumerate((156.0, 161.0, 166.0, 171.0, 176.0, 181.0)):
        boolean_op(slide, box(f"SM_Cutter_SF_{i}", (1.15, 3.8, 14.2), (x, -15.1, 119.6), None, collection, 0.0, (0, math.radians(17), 0)))
        boolean_op(slide, box(f"SM_Cutter_SFR_{i}", (1.15, 3.8, 14.2), (x, 15.1, 119.6), None, collection, 0.0, (0, math.radians(-17), 0)))
    boolean_op(slide, box("SM_Cutter_SlidePanel", (70.0, 2.2, 8.4), (106.0, 15.5, 123.6), None, collection, 0.0))
    add_bevel(slide, 0.4, 3, 26)
    objs.append(slide)
    objs.append(box("SM_EM_SidePanel", (66.0, 0.28, 7.4), (106.0, 14.95, 123.6), mats["pearl"], collection, 0.14))
    objs.append(box("SM_EM_SidePanelEdge", (68.0, 0.18, 8.6), (106.0, 15.15, 123.6), mats["panel"], collection, 0.08))

    frame = prism("SM_EM_Frame", frame_profile(), -16.4, 16.4, pearl, collection)
    guard = loft(
        "SM_Cutter_Guard",
        [
            rounded_rect_xz(-20.5, 94.0, 128.0, 56.5, 84.0, 11.0),
            rounded_rect_xz(20.5, 94.0, 128.0, 56.5, 84.0, 11.0),
        ],
        None,
        collection,
    )
    boolean_op(frame, guard)

    add_bevel(frame, 1.8, 4, 26)
    objs.append(frame)

    mag = loft(
        "SM_EM_Magazine",
        [
            rounded_rect_xy(1.2, 35.2, 14.6, 12.6, 3.2),
            rounded_rect_xy(10.0, 35.8, 14.8, 12.8, 3.3),
            rounded_rect_xy(24.0, 37.0, 14.2, 12.4, 3.2),
            rounded_rect_xy(38.0, 38.6, 13.4, 12.0, 3.0),
        ],
        pearl,
        collection,
    )
    add_bevel(mag, 0.55, 3, 30)
    objs.append(mag)
    objs.append(box("SM_EM_MagFloor", (32.4, 27.6, 4.0), (34.8, 0.0, 2.0), pearl, collection, 1.2))
    objs.append(box("SM_EM_MagPanel", (14.5, 0.26, 13.0), (35.0, 12.92, 16.0), mats["panel"], collection, 0.1))
    objs.append(box("SM_EM_MagWindow", (5.8, 0.3, 8.0), (29.2, 13.06, 16.5), gray, collection, 0.08))

    trigger = loft(
        "SM_EM_Trigger",
        [
            rounded_rect_xy(61.0, 106.5, 2.3, 2.15, 1.15, 6),
            rounded_rect_xy(67.5, 109.6, 3.1, 2.25, 1.25, 6),
            rounded_rect_xy(74.0, 107.8, 2.9, 2.25, 1.25, 6),
            rounded_rect_xy(81.5, 104.2, 2.2, 2.05, 1.05, 6),
        ],
        dark,
        collection,
    )
    objs.append(trigger)

    objs.append(box("SM_EM_FrontSight", (3.2, 4.8, 7.0), (198.5, 0.0, 136.6), dark, collection, 0.28))
    objs.append(box("SM_EM_RearSightBase", (10.6, 12.8, 2.1), (15.5, 0.0, 134.0), dark, collection, 0.22))
    objs.append(box("SM_EM_RearSightL", (6.2, 2.5, 6.0), (15.5, -4.3, 137.2), dark, collection, 0.18))
    objs.append(box("SM_EM_RearSightR", (6.2, 2.5, 6.0), (15.5, 4.3, 137.2), dark, collection, 0.18))

    objs.append(cyl("SM_EM_LaserBezel", 5.4, 0.4, (209.7, 0.0, 123.6), (0, math.radians(90), 0), steel, collection, 48))
    objs.append(cyl("SM_EM_RangeBezel", 5.1, 0.4, (209.7, 0.0, 113.8), (0, math.radians(90), 0), steel, collection, 48))
    objs.append(cyl("SM_EM_LaserPort", 4.2, 0.9, (210.1, 0.0, 123.6), (0, math.radians(90), 0), dark, collection, 48))
    objs.append(cyl("SM_EM_RangePort", 3.9, 0.9, (210.1, 0.0, 113.8), (0, math.radians(90), 0), dark, collection, 48))

    objs.append(box("SM_EM_CalFrame", (10.4, 0.48, 8.2), (188.5, 15.72, 122.2), cyan, collection, 0.18))
    objs.append(box("SM_EM_CalWindow", (7.6, 0.52, 5.6), (188.5, 15.88, 122.2), dark, collection, 0.1))
    objs.append(box("SM_EM_StatusStrip", (130.0, 0.34, 1.45), (106.0, 15.82, 111.6), cyan, collection, 0.04))
    objs.append(cyl("SM_EM_RearLamp", 1.25, 0.48, (11.5, 15.55, 122.2), (math.radians(90), 0, 0), red, collection, 16))

    objs.append(box("SM_EM_DustGrooveA", (40.0, 0.26, 1.05), (156.0, 16.55, 96.4), gray, collection, 0.04))
    objs.append(box("SM_EM_DustGrooveB", (40.0, 0.26, 1.05), (156.0, 16.55, 91.2), gray, collection, 0.04))
    for i, x in enumerate((134.0, 138.0, 142.0, 146.0)):
        for j, z in enumerate((95.2, 97.5, 99.8)):
            objs.append(cyl(f"SM_EM_SpeakerHole_{i}{j}", 0.44, 0.38, (x, 16.58, z), (math.radians(90), 0, 0), dark, collection, 10))

    objs.append(box("SM_EM_SlideStop", (11.5, 0.65, 2.9), (78.0, 16.62, 101.8), steel, collection, 0.14))
    objs.append(box("SM_EM_MagRelease", (6.0, 0.62, 6.0), (68.0, 16.68, 93.5), gray, collection, 0.26))
    objs.append(box("SM_EM_GripPanelL", (16.0, 0.22, 34.0), (34.0, -16.62, 66.0), mats["panel"], collection, 0.12, (0, math.radians(-14), 0)))
    objs.append(box("SM_EM_GripPanelR", (16.0, 0.22, 34.0), (34.0, 16.62, 66.0), mats["panel"], collection, 0.12, (0, math.radians(14), 0)))
    objs.append(box("SM_EM_GripCheck", (6.2, 0.2, 30.0), (56.5, 16.64, 64.0), gray, collection, 0.05, (0, math.radians(14), 0)))
    for i, dx in enumerate((-1.8, 0.0, 1.8)):
        for j, z in enumerate((48.0, 52.5, 57.0, 61.5, 66.0, 70.5, 75.0)):
            objs.append(box(f"SM_EM_GripTex_{i}{j}", (1.05, 0.18, 1.05), (54.6 + dx, 16.70, z), gray, collection, 0.02))
    for i in range(8):
        z = 44.0 + i * 6.2
        cx = 16.4 + (z - 44.0) * 0.16
        objs.append(box(f"SM_EM_Backstrap_{i:02d}", (1.15, 8.4, 1.15), (cx, 0.0, z), gray, collection, 0.04))

    objs.append(box("SM_EM_PCB", (88.0, 24.0, 1.5), (112.0, 0.0, 96.0), mats["pcb"], collection, 0.2))
    objs.append(box("SM_EM_Battery", (24.0, 16.0, 22.0), (17.0, 0.0, 16.0), mats["battery"], collection, 0.4))
    objs.append(box("SM_EM_GripWeight", (12.0, 8.0, 20.0), (26.0, 0.0, 58.0), steel, collection, 0.25))
    objs.append(box("SM_EM_SlideWeight", (30.0, 8.0, 5.5), (116.0, 0.0, 120.0), steel, collection, 0.25))
    objs.append(cyl("SM_EM_LaserModule", 4.4, 22.0, (193.0, 0.0, 123.6), (0, math.radians(90), 0), dark, collection))
    objs.append(box("SM_EM_Ranger", (13.0, 9.0, 6.5), (195.0, 0.0, 113.8), dark, collection, 0.2))
    return objs


def look_at(cam, target):
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()


def hide_internals():
    keys = ("PCB", "Battery", "Weight", "LaserModule", "Ranger")
    for obj in bpy.data.objects:
        if obj.type == "MESH" and any(k in obj.name for k in keys):
            obj.hide_render = True
            obj.hide_viewport = True


def show_emitter_only():
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        if obj.name == "SM_Ground":
            obj.hide_render = False
            continue
        visible = obj.name.startswith("SM_EM_")
        internal = any(k in obj.name for k in ("PCB", "Battery", "Weight", "LaserModule", "Ranger"))
        obj.hide_render = (not visible) or internal
        obj.hide_viewport = obj.hide_render


def setup_studio(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -0.05
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.88, 0.89, 0.91, 1)
        bg.inputs[1].default_value = 0.62

    for name in ("LGT_Key", "LGT_Fill", "LGT_Rim"):
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)

    def add_area(name, energy, size, loc):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.size = size
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = loc
        return obj

    add_area("LGT_Key", 1500000, 280, (40, -300, 280))
    add_area("LGT_Fill", 420000, 340, (220, 180, 160))
    add_area("LGT_Rim", 360000, 180, (80, 240, 200))

    ground = bpy.data.objects.get("SM_Ground")
    if ground is None:
        bpy.ops.mesh.primitive_plane_add(size=900, location=(110, 0, -0.3))
        ground = bpy.context.object
        ground.name = "SM_Ground"
    gmat = mat("MAT_Ground", (0.90, 0.91, 0.92, 1), 0.64)
    if ground.data.materials:
        ground.data.materials[0] = gmat
    else:
        ground.data.materials.append(gmat)
    ground.location = (110, 0, -0.3)


def render(scene, path, loc, target, res, lens):
    cam = scene.camera
    if cam is None:
        cam_data = bpy.data.cameras.new("CAM_Hero")
        cam = bpy.data.objects.new("CAM_Hero", cam_data)
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.location = loc
    look_at(cam, target)
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.data.clip_start = 1
    cam.data.clip_end = 20000
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("saved", path)


def main():
    if os.path.exists(BLEND):
        bpy.ops.wm.open_mainfile(filepath=BLEND)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001
    scene.unit_settings.length_unit = "MILLIMETERS"

    for obj in list(bpy.data.objects):
        if obj.name.startswith("SM_EM_") or obj.name.startswith("SM_Cutter_"):
            bpy.data.objects.remove(obj, do_unlink=True)

    mats = {
        "pearl": mat("MAT_Pearl", (0.90, 0.91, 0.92, 1), 0.32),
        "panel": mat("MAT_Panel", (0.76, 0.78, 0.80, 1), 0.42),
        "gray": mat("MAT_CoolGray", (0.52, 0.55, 0.58, 1), 0.40),
        "cyan": mat("MAT_Cyan", (0.04, 0.76, 0.92, 1), 0.20, 0.0, 2.6),
        "dark": mat("MAT_Dark", (0.03, 0.032, 0.036, 1), 0.28),
        "steel": mat("MAT_Steel", (0.70, 0.72, 0.74, 1), 0.20, 0.90),
        "red": mat("MAT_StatusRed", (0.82, 0.12, 0.10, 1), 0.28, 0.0, 1.0),
        "pcb": mat("MAT_PCB", (0.12, 0.40, 0.22, 1), 0.45),
        "battery": mat("MAT_Battery", (0.14, 0.14, 0.16, 1), 0.5),
    }
    collection = bpy.data.collections.get("COL_Emitter")
    if collection is None:
        collection = bpy.data.collections.new("COL_Emitter")
        scene.collection.children.link(collection)

    objs = build_emitter(collection, mats)
    apply_mods(objs)
    hide_internals()
    setup_studio(scene)
    show_emitter_only()

    preview = os.environ.get("EMITTER_PREVIEW", "0") == "1"
    if preview:
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "MATERIAL"
        scene.render.resolution_x, scene.render.resolution_y = 1400, 900
        ground = bpy.data.objects.get("SM_Ground")
        if ground:
            ground.hide_render = True
        render(scene, os.path.join(OUT, "emitter-preview.png"), (318, 268, 132), (112, 0, 62), (1400, 900), 50)
        render(scene, os.path.join(OUT, "emitter-preview-side.png"), (108, 420, 70), (108, 0, 68), (1400, 900), 55)
    else:
        # Reference framing: muzzle on the left, visible flank and muzzle face.
        render(scene, os.path.join(OUT, "emitter-beauty.png"), (322, 262, 130), (112, 0, 62), (1800, 1200), 50)
        render(scene, os.path.join(OUT, "emitter-side-hero.png"), (108, 420, 70), (108, 0, 68), (1800, 1200), 55)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    bpy.ops.wm.save_as_mainfile(filepath=EMITTER_BLEND)
    print("emitter source saved", EMITTER_BLEND)
    return {"blend": EMITTER_BLEND, "combined": BLEND, "parts": len(objs)}


result = main()
