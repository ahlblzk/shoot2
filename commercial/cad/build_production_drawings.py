# -*- coding: utf-8 -*-
"""Build emitter, receiver and base production models and dimensioned drawings in Blender."""

import math
import os

import bpy
from mathutils import Vector

ROOT = r"d:\十环科技\十环科技\hardware\commercial\cad"
DRAW_DIR = os.path.join(ROOT, "drawings")
EXPORT_DIR = os.path.join(ROOT, "exports")
VIEW_DIR = os.path.join(ROOT, "views")
FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"
BLEND_PATH = os.path.join(ROOT, "shihuan-emitter-receiver-base.blend")

os.makedirs(DRAW_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(VIEW_DIR, exist_ok=True)

# Frozen drawing dimensions, millimetres.
EM_L, EM_H, EM_W = 210.0, 140.0, 36.0
RX, RX_D = 128.0, 42.0
FACE_D, TEN_D = 80.0, 8.0
BASE_S, BASE_H = 240.0, 48.0
POLE_D = 32.0
TARGET_Z = 1200.0
WALL = 2.2

PEARL = (0.93, 0.92, 0.88, 1.0)
GRAY = (0.55, 0.58, 0.62, 1.0)
CYAN = (0.00, 0.78, 0.86, 1.0)
DARK = (0.10, 0.11, 0.13, 1.0)
STEEL = (0.62, 0.65, 0.68, 1.0)
RUBBER = (0.18, 0.18, 0.19, 1.0)
FACE = (0.16, 0.17, 0.19, 1.0)
WHITE = (0.96, 0.96, 0.95, 1.0)


def reset_file():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for scene in list(bpy.data.scenes):
        if scene != bpy.context.scene:
            bpy.data.scenes.remove(scene)
    masters = {scene.collection for scene in bpy.data.scenes}
    for coll in list(bpy.data.collections):
        if coll not in masters:
            bpy.data.collections.remove(coll)
    scene = bpy.context.scene
    scene.name = "Emitter3D"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_percentage = 100
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.color = (0.92, 0.93, 0.94)


def mat(name, color, rough=0.45):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = rough
        if name in {"Ink", "Paper"}:
            bsdf.inputs["Emission Color"].default_value = color
            bsdf.inputs["Emission Strength"].default_value = 1.0
    m.diffuse_color = color
    return m


def link(obj, coll):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll.objects.link(obj)
    return obj


def collection(name, parent=None):
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
    host = parent or bpy.context.scene.collection
    if coll.name not in host.children:
        host.children.link(coll)
    return coll


def box(name, size, loc, material, coll, bevel=1.2):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        obj.data.materials.append(material)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        mod.limit_method = "ANGLE"
    return link(obj, coll)


def cyl(name, radius, depth, loc, rot, material, coll, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot
    )
    obj = bpy.context.object
    obj.name = name
    if material:
        obj.data.materials.append(material)
    return link(obj, coll)


def apply_mods(obj):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    for mod in list(obj.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
        except Exception:
            pass
    obj.select_set(False)


def cut_hole(target, cutter):
    mod = target.modifiers.new("Hole", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter
    apply_mods(target)
    bpy.data.objects.remove(cutter, do_unlink=True)


def bbox(objects):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for obj in objects:
        if obj.type != "MESH":
            continue
        for corner in obj.bound_box:
            w = obj.matrix_world @ Vector(corner)
            mins.x, mins.y, mins.z = min(mins.x, w.x), min(mins.y, w.y), min(mins.z, w.z)
            maxs.x, maxs.y, maxs.z = max(maxs.x, w.x), max(maxs.y, w.y), max(maxs.z, w.z)
    return mins, maxs


def build_emitter(coll, mats):
    pearl, gray, cyan, dark, steel = mats["pearl"], mats["gray"], mats["cyan"], mats["dark"], mats["steel"]
    # Origin: magazine rear-left is not used. X rear->muzzle, Z up, Y width centered.
    objs = []
    objs.append(box("EM_Magazine", (34, 28, 34), (53, 0, 17), pearl, coll, 1.6))
    objs.append(box("EM_MagRelease", (8, 6, 6), (74, -15, 40), dark, coll, 0.6))
    objs.append(box("EM_Grip", (52, 36, 66), (56, 0, 63), pearl, coll, 2.0))
    objs.append(box("EM_GripWeightCover", (28, 1.6, 36), (56, -17.2, 58), gray, coll, 0.4))
    objs.append(box("EM_Frame", (152, 36, 32), (100, 0, 94), pearl, coll, 1.8))
    objs.append(box("EM_Slide", (210, 34, 24), (105, 0, 118), pearl, coll, 1.6))
    objs.append(box("EM_Muzzle", (10, 32, 30), (205, 0, 113), pearl, coll, 1.2))
    objs.append(box("EM_FrontSight", (12, 8, 10), (192, 0, 135), dark, coll, 0.6))
    objs.append(box("EM_RearSight", (12, 16, 10), (8, 0, 135), dark, coll, 0.6))
    objs.append(box("EM_TriggerGuard", (40, 8, 4), (108, 0, 54), pearl, coll, 1.0))
    objs.append(box("EM_TriggerGuardFront", (4, 8, 24), (126, 0, 66), pearl, coll, 0.8))
    objs.append(box("EM_Trigger", (8, 6, 18), (104, 0, 68), dark, coll, 0.8))
    objs.append(box("EM_SlideStop", (14, 2.0, 6), (78, -17.0, 100), steel, coll, 0.3))
    objs.append(box("EM_Speaker", (16, 1.4, 10), (92, -17.3, 96), gray, coll, 0.2))
    objs.append(box("EM_CalWindow", (14, 1.4, 8), (168, -16.7, 118), cyan, coll, 0.2))
    objs.append(box("EM_StatusStrip", (120, 1.2, 2.2), (120, -16.6, 112), cyan, coll, 0.2))
    objs.append(box("EM_RearLamp", (4, 3, 4), (18, 0, 122), cyan, coll, 0.3))
    objs.append(box("EM_SlideWeightCover", (36, 16, 2.0), (120, 0, 130.2), gray, coll, 0.3))
    objs.append(box("EM_WirelessMark", (10, 1.2, 6), (48, 17.2, 100), gray, coll, 0.2))
    # Laser and ranging apertures on the muzzle face.
    laser = cyl("EM_LaserCut", 4.0, 14, (205, 0, 120), (0, math.radians(90), 0), None, coll)
    cut_hole(objs[6], laser)
    objs.append(cyl("EM_LaserLens", 3.6, 1.2, (209.2, 0, 120), (0, math.radians(90), 0), dark, coll))
    rng = box("EM_RangeCut", (14, 12, 8), (205, 0, 106), None, coll, 0)
    cut_hole(objs[6], rng)
    objs.append(box("EM_RangeWindow", (1.2, 10, 6), (209.4, 0, 106), dark, coll, 0.2))
    return objs


def build_receiver(coll, mats, origin=(0.0, 0.0, 0.0)):
    pearl, gray, cyan, dark, face = mats["pearl"], mats["gray"], mats["cyan"], mats["dark"], mats["face"]
    ox, oy, oz = origin
    objs = []
    body = box("RX_Housing", (RX_D, RX, RX), (ox + RX_D / 2, oy, oz + RX / 2), pearl, coll, 3.0)
    objs.append(body)
    objs.append(box("RX_SideL", (RX_D - 6, 6, RX - 16), (ox + RX_D / 2, oy - RX / 2 + 2, oz + RX / 2), cyan, coll, 1.0))
    objs.append(box("RX_SideR", (RX_D - 6, 6, RX - 16), (ox + RX_D / 2, oy + RX / 2 - 2, oz + RX / 2), cyan, coll, 1.0))
    objs.append(box("RX_StatusStrip", (2.0, 72, 4), (ox + 1.0, oy, oz + RX - 12), cyan, coll, 0.3))
    objs.append(box("RX_RangeWindow", (2.0, 22, 12), (ox + 0.6, oy, oz + RX - 28), dark, coll, 0.4))
    # Target face recess and diffuser.
    objs.append(cyl("RX_Face", FACE_D / 2 + 4, 2.0, (ox + 1.2, oy, oz + 58), (0, math.radians(90), 0), gray, coll))
    objs.append(cyl("RX_Diffuser", FACE_D / 2, 1.4, (ox + 0.4, oy, oz + 58), (0, math.radians(90), 0), face, coll))
    for i, radius in enumerate((4.0, 8.0, 12.0, 16.0, 20.0, 24.0, 28.0, 32.0, 36.0, 40.0)):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=radius,
            minor_radius=0.35,
            major_segments=64,
            minor_segments=8,
            location=(ox - 0.3, oy, oz + 58),
            rotation=(0, math.radians(90), 0),
        )
        ring = bpy.context.object
        ring.name = f"RX_Ring{i}"
        ring.data.materials.append(mats["white"])
        objs.append(link(ring, coll))
    objs.append(cyl("RX_MountBoss", 16.0, 18.0, (ox + RX_D + 6, oy, oz + 18), (0, math.radians(90), 0), gray, coll))
    objs.append(box("RX_Wireless", (2.0, 10, 10), (ox + RX_D - 1, oy + 40, oz + 20), gray, coll, 0.3))
    return objs


def build_base(coll, mats, with_receiver=False):
    pearl, gray, cyan, dark, steel, rubber = (
        mats["pearl"],
        mats["gray"],
        mats["cyan"],
        mats["dark"],
        mats["steel"],
        mats["rubber"],
    )
    objs = []
    objs.append(box("BS_Plinth", (BASE_S, BASE_S, 28), (0, 0, 34), pearl, coll, 4.0))
    for i, (x, y) in enumerate(((-96, -96), (-96, 96), (96, -96), (96, 96))):
        objs.append(cyl(f"BS_Foot{i}", 18, 20, (x, y, 10), (0, 0, 0), rubber, coll))
    objs.append(cyl("BS_Pole", POLE_D / 2, 1080, (0, 0, 48 + 540), (0, 0, 0), steel, coll))
    objs.append(cyl("BS_HeightLock", 22, 28, (0, 0, 620), (0, 0, 0), cyan, coll))
    objs.append(box("BS_HeightKnob", (16, 10, 12), (26, 0, 620), dark, coll, 0.6))
    objs.append(box("BS_Yoke", (36, 48, 28), (8, 0, 1148), gray, coll, 1.4))
    objs.append(cyl("BS_PitchLock", 8, 18, (8, 28, 1148), (math.radians(90), 0, 0), dark, coll))
    objs.append(cyl("BS_PowerJack", 6, 10, (0, -BASE_S / 2 - 2, 34), (math.radians(90), 0, 0), dark, coll))
    objs.append(box("BS_PowerLabel", (18, 1.2, 8), (28, -BASE_S / 2 - 0.4, 34), gray, coll, 0.2))
    if with_receiver:
        # Receiver face toward -Y? Keep receiver front toward -X so the target faces the shooter standing in front of the drawing.
        # Place receiver so its mount boss sits on the yoke and the face looks toward -X.
        rx_coll = collection("SYS_Receiver", coll)
        rx_objs = build_receiver(rx_coll, mats, origin=(-RX_D - 8, 0, TARGET_Z - 58))
        objs.extend(rx_objs)
    return objs


def ensure_camera(scene, name):
    cam_data = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def look_at(cam, target):
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def render_view(scene, path, location, target, ortho_scale, res=(1600, 1200)):
    cam = scene.camera
    cam.location = location
    look_at(cam, target)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ortho_scale
    cam.data.clip_start = 1.0
    cam.data.clip_end = 10000.0
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    bpy.ops.render.render(write_still=True)
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGB"


def add_light(scene):
    light_data = bpy.data.lights.new("Key", "AREA")
    light_data.energy = 800000
    light_data.size = 400
    light = bpy.data.objects.new("Key", light_data)
    light.location = (200, -300, 400)
    scene.collection.objects.link(light)


# ---------- 2D drawing helpers, sheet coordinates in mm, origin lower-left ----------

FONT = None


def font():
    global FONT
    if FONT is None:
        FONT = bpy.data.fonts.load(FONT_PATH)
    return FONT


def draw_coll(scene):
    name = scene.name + "_Draw"
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
    if coll.name not in scene.collection.children:
        scene.collection.children.link(coll)
    return coll


def add_text(scene, text, loc, size=3.2, align="LEFT"):
    curve = bpy.data.curves.new("T", "FONT")
    curve.body = text
    curve.font = font()
    curve.size = size
    curve.align_x = align
    curve.align_y = "CENTER"
    obj = bpy.data.objects.new("Text", curve)
    obj.location = (loc[0], loc[1], 0.2)
    draw_coll(scene).objects.link(obj)
    mat_ink = mat("Ink", (0.05, 0.06, 0.08, 1), 1.0)
    curve.materials.append(mat_ink)
    return obj


def add_line(scene, a, b, width=0.35):
    curve = bpy.data.curves.new("L", "CURVE")
    curve.dimensions = "2D"
    curve.bevel_depth = width / 2
    spline = curve.splines.new("POLY")
    spline.points.add(1)
    spline.points[0].co = (a[0], a[1], 0, 1)
    spline.points[1].co = (b[0], b[1], 0, 1)
    obj = bpy.data.objects.new("Line", curve)
    draw_coll(scene).objects.link(obj)
    curve.materials.append(mat("Ink", (0.05, 0.06, 0.08, 1), 1.0))
    return obj


def add_rect(scene, x, y, w, h, width=0.35):
    add_line(scene, (x, y), (x + w, y), width)
    add_line(scene, (x + w, y), (x + w, y + h), width)
    add_line(scene, (x + w, y + h), (x, y + h), width)
    add_line(scene, (x, y + h), (x, y), width)


def add_circle(scene, cx, cy, r, width=0.3, segments=64):
    curve = bpy.data.curves.new("C", "CURVE")
    curve.dimensions = "2D"
    curve.bevel_depth = width / 2
    spline = curve.splines.new("POLY")
    spline.points.add(segments - 1)
    for i in range(segments):
        ang = 2 * math.pi * i / segments
        spline.points[i].co = (cx + r * math.cos(ang), cy + r * math.sin(ang), 0, 1)
    spline.use_cyclic_u = True
    obj = bpy.data.objects.new("Circle", curve)
    draw_coll(scene).objects.link(obj)
    curve.materials.append(mat("Ink", (0.05, 0.06, 0.08, 1), 1.0))


def dim_h(scene, x1, x2, y, text, tick=2.2):
    add_line(scene, (x1, y), (x2, y), 0.28)
    add_line(scene, (x1, y - tick), (x1, y + tick), 0.18)
    add_line(scene, (x2, y - tick), (x2, y + tick), 0.18)
    add_text(scene, text, ((x1 + x2) / 2, y + 3.2), 3.0, "CENTER")


def dim_v(scene, y1, y2, x, text, tick=2.2):
    add_line(scene, (x, y1), (x, y2), 0.28)
    add_line(scene, (x - tick, y1), (x + tick, y1), 0.18)
    add_line(scene, (x - tick, y2), (x + tick, y2), 0.18)
    add_text(scene, text, (x + 3.0, (y1 + y2) / 2), 3.0, "LEFT")


def title_block(scene, drawing_no, title, scale, material):
    # A3 landscape 420 x 297
    add_rect(scene, 10, 10, 400, 277, 0.6)
    add_rect(scene, 250, 10, 160, 42, 0.45)
    add_line(scene, (250, 38), (410, 38), 0.25)
    add_line(scene, (250, 24), (410, 24), 0.25)
    add_line(scene, (330, 10), (330, 38), 0.25)
    add_text(scene, "十环科技", (256, 45), 4.2)
    add_text(scene, title, (256, 31), 3.6)
    add_text(scene, drawing_no, (336, 31), 3.4)
    add_text(scene, "比例 " + scale, (256, 17), 3.0)
    add_text(scene, "版本 A", (336, 17), 3.0)
    add_text(scene, material, (256, 6.5), 2.6)
    add_text(scene, "2026-12-20", (336, 6.5), 2.6)
    add_text(scene, "单位 mm    第一角投影    未注公差 GB/T 1804-m    未注圆角 R1.5", (16, 16), 2.8)


def new_sheet(name):
    scene = bpy.data.scenes.new(name)
    bpy.context.window.scene = scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.render.engine = "BLENDER_EEVEE"
    scene.display.shading.light = "FLAT"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.background_type = "VIEWPORT"
    scene.display.shading.background_color = (1.0, 1.0, 1.0)
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = 3360
    scene.render.resolution_y = 2376
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    if scene.world is None:
        scene.world = bpy.data.worlds.new(name + "_World")
    scene.world.color = (1, 1, 1)
    cam = ensure_camera(scene, name + "_Cam")
    cam.location = (210, 148.5, 80)
    cam.rotation_euler = (0, 0, 0)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 420
    cam.data.sensor_fit = "HORIZONTAL"
    # White paper
    paper = box(name + "_Paper", (420, 297, 0.2), (210, 148.5, -0.2), mat("Paper", (1, 1, 1, 1), 1), scene.collection, 0)
    paper.hide_render = False
    return scene


def place_image(scene, path, loc, size):
    if not os.path.exists(path):
        return None
    img = bpy.data.images.load(path)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(loc[0], loc[1], 0.05))
    obj = bpy.context.object
    obj.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(scale=True)
    material = bpy.data.materials.new(os.path.basename(path))
    material.use_nodes = True
    material.blend_method = "BLEND"
    nt = material.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    obj.data.materials.append(material)
    # Move into sheet scene
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    scene.collection.objects.link(obj)
    return obj


def sheet_emitter(iso_path):
    scene = new_sheet("SH_EM_001")
    title_block(scene, "SH-EM-001", "发射器总装图", "1:1", "外壳 PC+ABS")
    add_text(scene, "发射器总装图", (16, 280), 5.5)
    add_text(scene, "含电池 1500 g ± 30 g。配重只保留握把仓和套筒仓。测距前置。", (16, 270), 2.8)

    ox, oy = 16, 112
    add_rect(scene, ox + 36, oy + 0, 34, 34, 0.4)
    add_rect(scene, ox + 30, oy + 30, 52, 66, 0.45)
    add_rect(scene, ox + 24, oy + 78, 152, 32, 0.45)
    add_rect(scene, ox + 0, oy + 106, 210, 24, 0.5)
    add_rect(scene, ox + 200, oy + 98, 10, 30, 0.4)
    add_rect(scene, ox + 186, oy + 130, 12, 10, 0.35)
    add_rect(scene, ox + 2, oy + 130, 12, 10, 0.35)
    add_rect(scene, ox + 88, oy + 52, 40, 26, 0.3)
    add_rect(scene, ox + 100, oy + 58, 8, 18, 0.3)
    add_circle(scene, ox + 205, oy + 120, 4.0, 0.3)
    add_rect(scene, ox + 200, oy + 103, 10, 6, 0.25)
    add_text(scene, "左侧视 1:1", (ox, oy + 148), 3.0)
    dim_h(scene, ox, ox + 210, oy - 10, "210")
    dim_v(scene, oy, oy + 140, ox + 216, "140")
    add_text(scene, "1 前准星", (ox + 168, oy + 146), 2.4)
    add_text(scene, "11 后照门", (ox + 2, oy + 146), 2.4)
    add_text(scene, "2 激光口 Φ8", (ox + 148, oy + 122), 2.4)
    add_text(scene, "5 前置测距", (ox + 148, oy + 100), 2.4)
    add_text(scene, "7 扳机", (ox + 112, oy + 48), 2.4)
    add_text(scene, "14 电池匣", (ox + 40, oy + 16), 2.4)

    tx, ty = 16, 62
    add_rect(scene, tx, ty, 210, 34, 0.4)
    add_text(scene, "俯视  套筒宽 34", (tx, ty + 40), 2.8)
    dim_v(scene, ty, ty + 34, tx + 216, "34")

    fx, fy = 248, 112
    add_rect(scene, fx, fy, 36, 140, 0.45)
    add_circle(scene, fx + 18, fy + 120, 4.0, 0.3)
    add_rect(scene, fx + 13, fy + 103, 10, 6, 0.25)
    add_rect(scene, fx + 14, fy + 130, 8, 10, 0.3)
    add_text(scene, "前视", (fx, fy + 148), 3.0)
    dim_h(scene, fx, fx + 36, fy - 10, "36")

    notes = [
        "技术要求",
        "1. 壁厚 2.2，PC+ABS。珍珠白、冷灰、电光青。",
        "2. 主板腔 96.0 × 34.0，圆角 R3.0，长边沿枪管。",
        "3. 激光口 Φ8.0，650 nm。测距窗在枪口下方。",
        "4. 扳机释放力默认 24 N，范围 15–35 N。",
        "5. 后座在激光脉冲结束后动作。电池匣可拆，2S。",
        "6. 握把配重仓不挡换电。套筒配重避开光路。",
        "7. 开模前原始生产图。拔模和分型另出模具图。",
    ]
    y = 258
    for i, line in enumerate(notes):
        add_text(scene, line, (300, y - i * 5.6), 2.3 if i else 3.0)

    return scene


def sheet_receiver(iso_path):
    scene = new_sheet("SH_RX_001")
    title_block(scene, "SH-RX-001", "接收器总装图", "1:1", "外壳 PC+ABS")
    add_text(scene, "接收器总装图", (16, 278), 6.0)
    add_text(scene, "有效靶面 Φ80.0，10 环，环宽 4.0，10 环直径 8.0。主板腔 98 × 98。", (16, 268), 3.0)

    ox, oy = 18, 108
    add_rect(scene, ox, oy, 128, 128, 0.5)
    add_circle(scene, ox + 64, oy + 58, 44, 0.3)
    add_circle(scene, ox + 64, oy + 58, 40, 0.4)
    for r in (4, 8, 12, 16, 20, 24, 28, 32, 36):
        add_circle(scene, ox + 64, oy + 58, r, 0.18)
    add_rect(scene, ox + 28, oy + 116, 72, 4, 0.25)
    add_rect(scene, ox + 53, oy + 100, 22, 12, 0.3)
    add_text(scene, "前视 1:1", (ox, oy + 136), 3.0)
    dim_h(scene, ox, ox + 128, oy - 10, "128")
    dim_v(scene, oy, oy + 128, ox + 134, "128")
    add_text(scene, "有效靶面 Φ80", (ox + 4, oy + 8), 2.4)
    add_text(scene, "10 环 Φ8", (ox + 70, oy + 52), 2.3)
    add_text(scene, "状态灯条", (ox + 28, oy + 122), 2.2)
    add_text(scene, "前置测距", (ox + 78, oy + 106), 2.2)

    sx, sy = 168, 108
    add_rect(scene, sx, sy, 42, 128, 0.45)
    add_rect(scene, sx + 42, sy + 10, 18, 28, 0.35)
    add_text(scene, "侧视", (sx, sy + 136), 3.0)
    dim_h(scene, sx, sx + 42, sy - 10, "42")
    dim_h(scene, sx + 42, sx + 60, sy - 20, "18")
    add_text(scene, "安装凸台", (sx + 44, sy + 44), 2.3)

    rx, ry = 268, 64
    add_rect(scene, rx, ry, 128, 128, 0.4)
    add_rect(scene, rx + 15, ry + 15, 98, 98, 0.3)
    add_text(scene, "后视  主板腔 98 × 98", (rx, ry + 136), 2.6)
    dim_h(scene, rx + 15, rx + 113, ry + 8, "98")

    notes = [
        "技术要求",
        "1. 外壳 128 × 128 × 42，壁厚 2.2。",
        "2. 有效靶面 Φ80.0 ± 0.10。环线只作印刷标识。",
        "3. 靶面后为扩散片、全局快门相机和 650 nm 窄带。",
        "4. 前置测距窗朝向射手。",
        "5. 后凸台接底座俯仰锁。供电 5 V。",
        "6. 开模前原始生产图，安装孔按 PCB 复核。",
    ]
    y = 258
    for i, line in enumerate(notes):
        add_text(scene, line, (248, y - i * 5.6), 2.3 if i else 3.0)

    return scene


def sheet_base(iso_path):
    scene = new_sheet("SH_BS_001")
    title_block(scene, "SH-BS-001", "底座总装图", "1:8 / 1:2", "底座 PC+ABS，立杆铝合金")
    add_text(scene, "底座总装图", (16, 278), 6.0)
    add_text(scene, "靶心名义高度 1200，调节范围 900–1500。电源 12 V，PoE 经外置分离器进入同一入口。", (16, 268), 3.0)

    # Elevation at 1:8. Ground to target center 1200 mm -> 150 mm.
    s = 0.125
    ox, oy = 78, 72
    add_rect(scene, ox - 120 * s, oy + 20 * s, 240 * s, 28 * s, 0.4)
    add_rect(scene, ox - 114 * s, oy, 36 * s, 20 * s, 0.3)
    add_rect(scene, ox + 78 * s, oy, 36 * s, 20 * s, 0.3)
    add_rect(scene, ox - 16 * s, oy + 48 * s, 32 * s, 1080 * s, 0.4)
    add_rect(scene, ox - 22 * s, oy + 606 * s, 44 * s, 28 * s, 0.35)
    add_rect(scene, ox - 18 * s, oy + 1134 * s, 36 * s, 28 * s, 0.3)
    add_rect(scene, ox - 70 * s, oy + (1200 - 58) * s, 42 * s, 128 * s, 0.35)
    add_circle(scene, ox - 49 * s, oy + 1200 * s, 40 * s, 0.25)
    add_text(scene, "正视 1:8", (ox - 24, oy + 168), 3.0)
    dim_v(scene, oy, oy + 1200 * s, ox + 28, "1200")
    dim_h(scene, ox - 120 * s, ox + 120 * s, oy - 10, "240")
    add_text(scene, "高度锁环", (ox + 8, oy + 620 * s), 2.4)
    add_text(scene, "俯仰锁紧", (ox + 8, oy + 1148 * s), 2.4)
    add_text(scene, "立杆 Φ32", (ox + 8, oy + 400 * s), 2.4)

    t = 0.5
    tx, ty = 168, 78
    add_rect(scene, tx, ty, 240 * t, 240 * t, 0.45)
    for x, y in ((24, 24), (24, 96), (96, 24), (96, 96)):
        add_circle(scene, tx + x, ty + y, 9, 0.25)
    add_circle(scene, tx + 60, ty + 60, 8, 0.3)
    add_rect(scene, tx + 39, ty + 46, 42, 28, 0.25)
    add_text(scene, "底座俯视 1:2", (tx, ty + 128), 3.0)
    dim_h(scene, tx, tx + 120, ty - 10, "240")
    add_text(scene, "板腔 84 × 56", (tx + 34, ty + 60), 2.4)
    add_text(scene, "电源口在侧面，12 V", (tx, ty - 20), 2.4)

    notes = [
        "技术要求",
        "1. 底座 240 × 240，含脚垫总高 48。板腔 84 × 56。",
        "2. 立杆外径 32。锁紧后不得自行下滑。",
        "3. 靶心高度 900–1500，名义位置 1200。",
        "4. 俯仰锁紧后靶面不得晃动。",
        "5. 电源 12 V。PoE 经外置分离器进入同一入口。",
        "6. 开模前原始生产图。配重按倾覆试验复核。",
    ]
    y = 258
    for i, line in enumerate(notes):
        add_text(scene, line, (300, y - i * 5.6), 2.3 if i else 3.0)

    return scene


def sheet_system():
    scene = new_sheet("SH_SYS_001")
    title_block(scene, "SH-SYS-001", "接收器与底座装配图", "1:8", "见分图")
    add_text(scene, "接收器与底座装配图", (16, 280), 5.5)
    add_text(scene, "接收器装在立杆顶部。靶面朝向射手。电缆沿立杆进入底座。", (16, 270), 2.8)
    s = 0.125
    ox, oy = 110, 72
    add_rect(scene, ox - 120 * s, oy + 20 * s, 240 * s, 28 * s, 0.4)
    add_rect(scene, ox - 16 * s, oy + 48 * s, 32 * s, 1080 * s, 0.4)
    add_rect(scene, ox - 22 * s, oy + 606 * s, 44 * s, 28 * s, 0.35)
    add_rect(scene, ox - 70 * s, oy + (1200 - 58) * s, 42 * s, 128 * s, 0.4)
    add_circle(scene, ox - 49 * s, oy + 1200 * s, 40 * s, 0.25)
    dim_v(scene, oy, oy + 1200 * s, ox + 28, "1200")
    dim_h(scene, ox - 120 * s, ox + 120 * s, oy - 10, "240")
    add_text(scene, "装配正视 1:8", (ox - 30, oy + 168), 3.0)
    add_text(scene, "接收器", (ox - 48, oy + 1200 * s + 8), 2.6)
    add_text(scene, "高度锁环", (ox + 8, oy + 620 * s), 2.6)
    add_text(scene, "加重底座", (ox + 8, oy + 8), 2.6)

    notes = [
        "装配要求",
        "1. 先固定底座，再装立杆，再装接收器，最后接线。",
        "2. 接收器凸台插入俯仰座，锁紧俯仰螺钉。靶面竖直，10 环中心对准靶心高度。",
        "3. 5 V 电缆从接收器后部引出，经立杆进入底座。接头插到位后再上电。",
        "4. 高度调到赛程要求后锁紧高度锁环，再复测靶心高度。",
        "5. 发射器不装在底座上。发射器图纸见 SH-EM-001。",
        "6. 分图：SH-EM-001 发射器，SH-RX-001 接收器，SH-BS-001 底座。",
    ]
    y = 240
    for i, line in enumerate(notes):
        add_text(scene, line, (200, y - i * 8), 2.8 if i else 3.4)
    return scene


def export_stl(scene, objects, path):
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        if obj.name in scene.objects and obj.type == "MESH":
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, global_scale=1.0)


def main():
    reset_file()
    mats = {
        "pearl": mat("Pearl", PEARL, 0.42),
        "gray": mat("CoolGray", GRAY, 0.5),
        "cyan": mat("Cyan", CYAN, 0.28),
        "dark": mat("Dark", DARK, 0.4),
        "steel": mat("Steel", STEEL, 0.32),
        "rubber": mat("Rubber", RUBBER, 0.7),
        "face": mat("Face", FACE, 0.55),
        "white": mat("Ring", WHITE, 0.4),
    }

    em_scene = bpy.context.scene
    em_scene.name = "Emitter3D"
    em_coll = collection("Emitter", em_scene.collection)
    em_objs = build_emitter(em_coll, mats)
    add_light(em_scene)
    ensure_camera(em_scene, "EM_Cam")

    rx_scene = bpy.data.scenes.new("Receiver3D")
    rx_scene.unit_settings.system = "METRIC"
    rx_scene.unit_settings.scale_length = 0.001
    rx_scene.render.engine = "BLENDER_WORKBENCH"
    rx_scene.display.shading.color_type = "MATERIAL"
    bpy.context.window.scene = rx_scene
    rx_coll = collection("Receiver", rx_scene.collection)
    rx_objs = build_receiver(rx_coll, mats)
    add_light(rx_scene)
    ensure_camera(rx_scene, "RX_Cam")

    bs_scene = bpy.data.scenes.new("Base3D")
    bs_scene.unit_settings.system = "METRIC"
    bs_scene.unit_settings.scale_length = 0.001
    bs_scene.render.engine = "BLENDER_WORKBENCH"
    bs_scene.display.shading.color_type = "MATERIAL"
    bpy.context.window.scene = bs_scene
    bs_coll = collection("Base", bs_scene.collection)
    bs_objs = build_base(bs_coll, mats, with_receiver=False)
    add_light(bs_scene)
    ensure_camera(bs_scene, "BS_Cam")

    sys_scene = bpy.data.scenes.new("Assembly3D")
    sys_scene.unit_settings.system = "METRIC"
    sys_scene.unit_settings.scale_length = 0.001
    sys_scene.render.engine = "BLENDER_WORKBENCH"
    sys_scene.display.shading.color_type = "MATERIAL"
    bpy.context.window.scene = sys_scene
    sys_coll = collection("Assembly", sys_scene.collection)
    sys_objs = build_base(sys_coll, mats, with_receiver=True)
    add_light(sys_scene)
    ensure_camera(sys_scene, "SYS_Cam")

    # Measure before bevel-heavy bounds drift too far; bevel adds a little.
    bpy.context.view_layer.update()
    em_min, em_max = bbox(em_objs)
    rx_min, rx_max = bbox([o for o in rx_objs if o.name.startswith("RX_Housing")])
    bs_min, bs_max = bbox([o for o in bs_objs if o.name == "BS_Plinth"])

    views = {}
    bpy.context.window.scene = em_scene
    views["em_iso"] = os.path.join(VIEW_DIR, "emitter-iso.png")
    render_view(
        em_scene,
        views["em_iso"],
        (340, -280, 200),
        (105, 0, 70),
        300,
        (1400, 1000),
    )
    bpy.context.window.scene = rx_scene
    views["rx_iso"] = os.path.join(VIEW_DIR, "receiver-iso.png")
    render_view(
        rx_scene,
        views["rx_iso"],
        (-90, -160, 150),
        (20, 0, 64),
        200,
        (1200, 1000),
    )
    bpy.context.window.scene = sys_scene
    views["sys_iso"] = os.path.join(VIEW_DIR, "assembly-iso.png")
    render_view(
        sys_scene,
        views["sys_iso"],
        (900, -1100, 780),
        (0, 0, 620),
        1500,
        (1000, 1400),
    )

    sheets = [
        sheet_emitter(views["em_iso"]),
        sheet_receiver(views["rx_iso"]),
        sheet_base(views["sys_iso"]),
        sheet_system(),
    ]
    outputs = []
    for scene in sheets:
        bpy.context.window.scene = scene
        path = os.path.join(DRAW_DIR, scene.name + ".png")
        scene.render.filepath = path
        scene.render.resolution_x = 3360
        scene.render.resolution_y = 2376
        bpy.ops.render.render(write_still=True)
        outputs.append(path)

    bpy.context.window.scene = em_scene
    export_stl(em_scene, em_objs, os.path.join(EXPORT_DIR, "emitter.stl"))
    bpy.context.window.scene = rx_scene
    export_stl(rx_scene, rx_objs, os.path.join(EXPORT_DIR, "receiver.stl"))
    bpy.context.window.scene = bs_scene
    export_stl(bs_scene, bs_objs, os.path.join(EXPORT_DIR, "base.stl"))

    bpy.context.window.scene = em_scene
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    result = {
        "blend": BLEND_PATH,
        "drawings": outputs,
        "emitter_bbox": [list(em_min), list(em_max)],
        "receiver_housing_bbox": [list(rx_min), list(rx_max)],
        "base_plinth_bbox": [list(bs_min), list(bs_max)],
    }
    return result


result = main()
