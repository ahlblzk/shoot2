# -*- coding: utf-8 -*-
"""Rebuild the emitter as rounded lofts that follow the approved youth render."""

import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(ROOT, "shihuan-appearance-production.blend")
VIEW = os.path.join(ROOT, "views")
ORTHO = os.path.join(VIEW, "ortho")


def mat(name):
    return bpy.data.materials.get(name)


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
    shade(obj)
    return relink(obj, collection)


def box(name, size, loc, material, collection, bevel=0.5, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return finish(obj, material, collection, bevel, 3)


def cyl(name, radius, depth, loc, rot, material, collection, verts=40):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return finish(obj, material, collection, 0.15, 2)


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
    return finish(obj, material, collection, 0.0)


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


def rounded_rect_yz(x, half_w, z0, z1, radius, steps=6):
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


def rounded_rect_xy(z, cx, half_depth, half_w, radius, steps=6):
    r = min(radius, half_depth - 0.3, half_w - 0.3)
    pts = []
    corners = (
        (cx + half_depth - r, half_w - r, -90, 0),
        (cx + half_depth - r, -half_w + r, 0, 90),
        (cx - half_depth + r, -half_w + r, 90, 180),
        (cx - half_depth + r, half_w - r, 180, 270),
    )
    for px, py, a0, a1 in corners:
        for i in range(steps):
            ang = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((px + r * math.cos(ang), py + r * math.sin(ang), z))
    return pts


def prism(name, xz, y0, y1, material, collection, bevel=1.2):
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
        mod.angle_limit = math.radians(35)
    return obj


def rounded_profile(x0, x1, z0, z1, radius, steps=6):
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


def lerp(a, b, t):
    return a + (b - a) * t


def build_emitter(collection):
    pearl, gray, cyan, dark, steel, red = (
        mat("MAT_Pearl"), mat("MAT_CoolGray"), mat("MAT_Cyan"),
        mat("MAT_Dark"), mat("MAT_Steel"), mat("MAT_StatusRed"),
    )
    objs = []

    # Slide: long rounded bar, full muzzle face, slight rear and nose radius.
    slide_stations = [
        (0.0, 13.6, 110.0, 127.0, 3.4),
        (6.0, 14.5, 107.2, 130.2, 3.6),
        (16.0, 14.7, 106.2, 131.0, 3.4),
        (190.0, 14.7, 106.2, 131.0, 3.4),
        (202.0, 14.3, 107.0, 130.0, 3.6),
        (210.0, 13.8, 106.4, 129.2, 3.2),
    ]
    objs.append(loft(
        "SM_Emitter_Slide",
        [rounded_rect_yz(x, hw, z0, z1, r) for x, hw, z0, z1, r in slide_stations],
        pearl, collection,
    ))

    # One continuous frame, dust cover, trigger guard and raked grip, traced from the reference silhouette.
    body = [
        (18, 107), (176, 107), (182, 102), (180, 90), (174, 84),
        (128, 84), (124, 76), (122, 64), (126, 54), (120, 50),
        (88, 50), (80, 54), (74, 64), (72, 76), (68, 88),
        (64, 98), (60, 84), (54, 66), (48, 50), (44, 40),
        (28, 38), (16, 46), (10, 60), (10, 80), (12, 96),
    ]
    frame = prism("SM_Emitter_Frame", body, -17.0, 17.0, pearl, collection, 0)
    cutter = prism("SM_Cutter_Guard", rounded_profile(82, 116, 56, 78, 7, 8), -20.0, 20.0, None, collection, 0)
    boolean_diff(frame, cutter)
    bevel = frame.modifiers.new("Bevel", "BEVEL")
    bevel.width = 2.2
    bevel.segments = 3
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(35)
    objs.append(frame)
    objs.append(box("SM_Emitter_DustGroove", (48, 0.45, 1.4), (156, -17.15, 93), gray, collection, 0.08))

    mag = [
        (16, 46), (46, 48), (50, 36), (48, 8), (44, 3),
        (14, 3), (10, 8), (12, 36),
    ]
    objs.append(prism("SM_Emitter_Magazine", mag, -12.6, 12.6, pearl, collection, 1.8))
    objs.append(box("SM_Emitter_MagFloor", (42, 28.5, 4.2), (29, 0, 2.1), pearl, collection, 1.1))
    objs.append(box("SM_Emitter_MagWindow", (12, 0.5, 8), (29, -12.8, 22), gray, collection, 0.1))
    objs.append(box("SM_Emitter_MagSlot", (10, 0.5, 2.4), (29, -12.9, 11), gray, collection, 0.08))

    trigger = [
        (92, 76), (100, 75), (104, 68), (102, 60),
        (94, 57), (89, 62), (89, 70),
    ]
    objs.append(prism("SM_Emitter_Trigger", trigger, -2.1, 2.1, dark, collection, 0.45))

    objs.append(box("SM_Emitter_FrontSight", (3.2, 4.8, 7.4), (200, 0, 136.2), dark, collection, 0.25))
    objs.append(box("SM_Emitter_RearSightBase", (10, 12.8, 2.2), (14, 0, 132.4), dark, collection, 0.25))
    objs.append(box("SM_Emitter_RearSightL", (6.2, 2.8, 6.4), (14, -4.3, 135.8), dark, collection, 0.2))
    objs.append(box("SM_Emitter_RearSightR", (6.2, 2.8, 6.4), (14, 4.3, 135.8), dark, collection, 0.2))

    objs.append(cyl("SM_Emitter_LaserPort", 4.2, 0.8, (209.85, 0, 122.6), (0, math.radians(90), 0), dark, collection, 48))
    objs.append(cyl("SM_Emitter_RangePort", 4.0, 0.8, (209.85, 0, 112.8), (0, math.radians(90), 0), dark, collection, 48))
    objs.append(cyl("SM_Emitter_LaserBezel", 5.4, 0.4, (209.55, 0, 122.6), (0, math.radians(90), 0), steel, collection, 48))
    objs.append(cyl("SM_Emitter_RangeBezel", 5.2, 0.4, (209.55, 0, 112.8), (0, math.radians(90), 0), steel, collection, 48))

    objs.append(box("SM_Emitter_CalFrame", (11.2, 0.65, 8.8), (184, -14.85, 121.0), cyan, collection, 0.2))
    objs.append(box("SM_Emitter_CalWindow", (8.4, 0.75, 6.2), (184, -15.05, 121.0), dark, collection, 0.12))
    objs.append(box("SM_Emitter_StatusStrip", (136, 0.5, 1.5), (104, -14.85, 111.2), cyan, collection, 0.06))
    objs.append(box("SM_Emitter_FrontCyan", (7.2, 0.55, 2.0), (200, -14.7, 108.6), cyan, collection, 0.08))
    objs.append(cyl("SM_Emitter_RearLamp", 1.45, 0.65, (10, -14.7, 121.5), (math.radians(90), 0, 0), red, collection, 16))

    for i, x in enumerate((128, 132.2, 136.4, 140.6, 144.8)):
        for j, z in enumerate((94.2, 96.8, 99.4)):
            objs.append(cyl(f"SM_Emitter_SpeakerHole_{i}{j}", 0.48, 0.55, (x, -17.15, z), (math.radians(90), 0, 0), dark, collection, 10))

    objs.append(box("SM_Emitter_SlideStop", (13.5, 0.9, 3.4), (78, -17.2, 100.5), steel, collection, 0.2))
    objs.append(box("SM_Emitter_MagRelease", (6.4, 0.9, 6.4), (58, -17.15, 84), gray, collection, 0.3))

    objs.append(box("SM_Emitter_GripCheck", (7.2, 0.35, 30), (54, -17.1, 66), gray, collection, 0.08))
    objs.append(box("SM_Emitter_GripPanelL", (16, 0.35, 28), (34, -17.1, 66), gray, collection, 0.1))
    objs.append(box("SM_Emitter_GripPanelR", (16, 0.35, 28), (34, 17.1, 66), gray, collection, 0.1))
    objs.append(box("SM_Emitter_GripWeight", (11, 0.35, 4.6), (34, -17.15, 50), gray, collection, 0.08))
    objs.append(box("SM_Emitter_SlideWeight", (48, 10, 0.65), (108, 0, 131.15), gray, collection, 0.08))

    for i, x in enumerate((26, 31, 36, 41, 46, 51)):
        objs.append(box(f"SM_Emitter_SerrRear_{i:02d}", (1.1, 0.5, 12.5), (x, -14.75, 118.5), gray, collection, 0.04, (0, math.radians(16), 0)))
        objs.append(box(f"SM_Emitter_SerrRearR_{i:02d}", (1.1, 0.5, 12.5), (x, 14.75, 118.5), gray, collection, 0.04, (0, math.radians(-16), 0)))
    for i, x in enumerate((156, 161, 166, 171, 176)):
        objs.append(box(f"SM_Emitter_SerrFront_{i:02d}", (1.1, 0.5, 12.5), (x, -14.75, 118.5), gray, collection, 0.04, (0, math.radians(16), 0)))
        objs.append(box(f"SM_Emitter_SerrFrontR_{i:02d}", (1.1, 0.5, 12.5), (x, 14.75, 118.5), gray, collection, 0.04, (0, math.radians(-16), 0)))

    for i in range(8):
        z = 48 + i * 6.0
        t = (z - 38) / 72
        cx = lerp(30.0, 48.0, t)
        objs.append(box(f"SM_Emitter_Backstrap_{i:02d}", (1.1, 9.0, 1.4), (13.2, 0, z), gray, collection, 0.05))

    for i, dx in enumerate((-2.0, 0.6, 3.2)):
        for j, z in enumerate((54, 59, 64, 69, 74, 79)):
            t = (z - 38) / 72
            cx = lerp(30.0, 48.0, t)
            objs.append(box(f"SM_Emitter_GripTex_{i}{j}", (1.2, 0.28, 1.2), (50 + dx, -17.2, z), gray, collection, 0.03))
    return objs


def look_at(cam, target):
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def render(path, loc, target, res, ortho=False, scale=260, lens=50):
    scene = bpy.context.scene
    cam = scene.camera
    cam.location = loc
    look_at(cam, target)
    cam.data.type = "ORTHO" if ortho else "PERSP"
    cam.data.lens = lens
    cam.data.ortho_scale = scale
    cam.data.clip_start = 1
    cam.data.clip_end = 20000
    cam.data.sensor_fit = "HORIZONTAL"
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    scene = bpy.context.scene
    collection = bpy.data.collections.get("COL_Emitter")
    if collection is None:
        collection = bpy.data.collections.new("COL_Emitter")
        scene.collection.children.link(collection)

    for obj in list(bpy.data.objects):
        if obj.name.startswith("SM_Emitter_") or obj.name.startswith("SM_Cutter_"):
            bpy.data.objects.remove(obj, do_unlink=True)

    objs = build_emitter(collection)
    apply_mods(objs)

    for obj in scene.objects:
        hide = obj.name.startswith("SM_Receiver_") or obj.name.startswith("SM_Base_") or obj.name.startswith("ASM_")
        obj.hide_render = hide
        obj.hide_viewport = hide

    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = False
    scene.display.shading.background_type = "VIEWPORT"
    scene.display.shading.background_color = (0.93, 0.94, 0.95)

    render(os.path.join(ORTHO, "em-side.png"), (105, -280, 70), (105, 0, 70), (2080, 1280), True, 260)
    render(os.path.join(ORTHO, "em-front.png"), (360, 0, 70), (105, 0, 70), (640, 1280), True, 80)
    render(os.path.join(ORTHO, "em-top.png"), (105, 0, 300), (105, 0, 70), (2080, 480), True, 260)
    render(os.path.join(VIEW, "emitter-side-match.png"), (105, -320, 70), (105, 0, 70), (1800, 1200), True, 250)
    # Control side is -Y. Camera sits in front of the muzzle so the face and both ports are visible.
    render(os.path.join(VIEW, "emitter-hero-match.png"), (355, -175, 138), (118, 0, 70), (1800, 1200), False, 250, 48)

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.90, 0.91, 0.92, 1)
        bg.inputs[1].default_value = 0.7
    for name in ("LGT_Key", "LGT_Fill"):
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
    key = bpy.data.lights.new("LGT_Key", "AREA")
    key.energy = 1600000
    key.size = 260
    key_obj = bpy.data.objects.new("LGT_Key", key)
    scene.collection.objects.link(key_obj)
    key_obj.location = (40, -200, 260)
    fill = bpy.data.lights.new("LGT_Fill", "AREA")
    fill.energy = 500000
    fill.size = 300
    fill_obj = bpy.data.objects.new("LGT_Fill", fill)
    scene.collection.objects.link(fill_obj)
    fill_obj.location = (240, 140, 160)
    render(os.path.join(VIEW, "emitter-appearance.png"), (355, -175, 138), (118, 0, 70), (1800, 1200), False, 250, 48)
    bpy.data.objects.remove(key_obj, do_unlink=True)
    bpy.data.objects.remove(fill_obj, do_unlink=True)

    bpy.ops.wm.save_mainfile()
    print("emitter rebuilt", len(objs))


main()
