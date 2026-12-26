# -*- coding: utf-8 -*-
"""Render orthographic structure views and dimensioned drawing sheets."""

import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(bpy.data.filepath)
OUT = os.path.join(ROOT, "structure")
FONT = r"C:\Windows\Fonts\msyh.ttc"
os.makedirs(OUT, exist_ok=True)


def look_at(cam, target):
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()


def set_visible(prefixes, hide_others=True):
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        show = any(obj.name.startswith(p) for p in prefixes)
        obj.hide_render = hide_others and not show
        obj.hide_viewport = hide_others and not show


def render_ortho(path, loc, target, scale, res):
    scene = bpy.context.scene
    cam = scene.camera
    cam.location = loc
    look_at(cam, target)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = scale
    cam.data.clip_start = 1
    cam.data.clip_end = 20000
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = False
    scene.display.shading.background_type = "VIEWPORT"
    scene.display.shading.background_color = (1, 1, 1)
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.film_transparent = False
    scene.render.filepath = path
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


def font():
    return bpy.data.fonts.load(FONT) if FONT not in [f.filepath for f in bpy.data.fonts] else next(
        f for f in bpy.data.fonts if f.filepath == FONT or f.name.startswith("msyh")
    )


def ink():
    m = bpy.data.materials.get("MAT_Ink")
    if m is None:
        m = bpy.data.materials.new("MAT_Ink")
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (0.05, 0.05, 0.06, 1)
        bsdf.inputs["Emission Color"].default_value = (0.05, 0.05, 0.06, 1)
        bsdf.inputs["Emission Strength"].default_value = 1
    return m


def add_text(scene, text, loc, size=3.0, align="LEFT"):
    curve = bpy.data.curves.new("T", "FONT")
    curve.body = text
    curve.font = bpy.data.fonts.load(FONT)
    curve.size = size
    curve.align_x = align
    curve.align_y = "CENTER"
    obj = bpy.data.objects.new("TXT", curve)
    obj.location = (loc[0], loc[1], 0.3)
    scene.collection.objects.link(obj)
    curve.materials.append(ink())
    return obj


def add_line(scene, a, b, width=0.3):
    curve = bpy.data.curves.new("L", "CURVE")
    curve.dimensions = "2D"
    curve.bevel_depth = width / 2
    sp = curve.splines.new("POLY")
    sp.points.add(1)
    sp.points[0].co = (a[0], a[1], 0, 1)
    sp.points[1].co = (b[0], b[1], 0, 1)
    obj = bpy.data.objects.new("LN", curve)
    scene.collection.objects.link(obj)
    curve.materials.append(ink())


def add_rect(scene, x, y, w, h, width=0.45):
    add_line(scene, (x, y), (x + w, y), width)
    add_line(scene, (x + w, y), (x + w, y + h), width)
    add_line(scene, (x + w, y + h), (x, y + h), width)
    add_line(scene, (x, y + h), (x, y), width)


def dim_h(scene, x1, x2, y, text):
    add_line(scene, (x1, y), (x2, y), 0.22)
    add_line(scene, (x1, y - 2), (x1, y + 2), 0.22)
    add_line(scene, (x2, y - 2), (x2, y + 2), 0.22)
    add_text(scene, text, ((x1 + x2) / 2, y + 3.0), 2.8, "CENTER")


def dim_v(scene, y1, y2, x, text):
    add_line(scene, (x, y1), (x, y2), 0.22)
    add_line(scene, (x - 2, y1), (x + 2, y1), 0.22)
    add_line(scene, (x - 2, y2), (x + 2, y2), 0.22)
    add_text(scene, text, (x + 2.4, (y1 + y2) / 2), 2.8)


def place_image(scene, path, center, size):
    img = bpy.data.images.load(path)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(center[0], center[1], 0.1))
    obj = bpy.context.object
    obj.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(scale=True)
    mat = bpy.data.materials.new(os.path.basename(path))
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1
    obj.data.materials.append(mat)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    scene.collection.objects.link(obj)


def new_sheet(name):
    scene = bpy.data.scenes.new(name)
    bpy.context.window.scene = scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = 3360
    scene.render.resolution_y = 2376
    scene.render.image_settings.file_format = "PNG"
    if scene.world is None:
        scene.world = bpy.data.worlds.new(name + "_W")
    scene.world.color = (1, 1, 1)
    cam_data = bpy.data.cameras.new(name + "_Cam")
    cam = bpy.data.objects.new(name + "_Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = (210, 148.5, 80)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 420
    cam.data.sensor_fit = "HORIZONTAL"
    bpy.ops.mesh.primitive_plane_add(size=1, location=(210, 148.5, -0.2))
    paper = bpy.context.object
    paper.scale = (420, 297, 1)
    bpy.ops.object.transform_apply(scale=True)
    pm = bpy.data.materials.new(name + "_Paper")
    pm.use_nodes = True
    bsdf = pm.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (1, 1, 1, 1)
    bsdf.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    bsdf.inputs["Emission Strength"].default_value = 1
    paper.data.materials.append(pm)
    return scene


def title(scene, no, name, scale, material):
    add_rect(scene, 10, 10, 400, 277, 0.6)
    add_rect(scene, 248, 10, 162, 40, 0.4)
    add_line(scene, (248, 36), (410, 36), 0.25)
    add_line(scene, (248, 23), (410, 23), 0.25)
    add_line(scene, (330, 10), (330, 36), 0.25)
    add_text(scene, "十环科技", (254, 43), 3.6)
    add_text(scene, name, (254, 29.5), 3.2)
    add_text(scene, no, (336, 29.5), 3.0)
    add_text(scene, "比例 " + scale, (254, 16.5), 2.6)
    add_text(scene, "版本 A", (336, 16.5), 2.6)
    add_text(scene, material, (254, 6.5), 2.3)
    add_text(scene, "2026-12-21", (336, 6.5), 2.3)
    add_text(scene, "单位 mm    第一角投影    未注公差 GB/T 1804-m    壁厚 2.2", (16, 16), 2.5)


def render_sheet(scene, path):
    bpy.context.window.scene = scene
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    src = bpy.data.scenes["Structure3D"]
    bpy.context.window.scene = src
    views = {}

    set_visible(("SM_EM_",))
    # Hide internal parts on exterior views.
    for obj in src.objects:
        if any(k in obj.name for k in ("PCB", "Battery", "Weight", "LaserModule", "Ranger")):
            obj.hide_render = True
    views["em_side"] = os.path.join(OUT, "em-side.png")
    render_ortho(views["em_side"], (108, -260, 70), (108, 0, 70), 240, (1400, 1000))
    views["em_front"] = os.path.join(OUT, "em-front.png")
    render_ortho(views["em_front"], (360, 0, 70), (108, 0, 70), 170, (800, 1000))
    views["em_top"] = os.path.join(OUT, "em-top.png")
    render_ortho(views["em_top"], (108, 0, 280), (108, 0, 70), 240, (1400, 500))

    set_visible(("SM_RX_",))
    for obj in src.objects:
        if "SM_RX_PCB" in obj.name:
            obj.hide_render = True
    views["rx_front"] = os.path.join(OUT, "rx-front.png")
    render_ortho(views["rx_front"], (250, 0, 64), (381, 0, 64), 160, (1000, 1000))
    views["rx_side"] = os.path.join(OUT, "rx-side.png")
    render_ortho(views["rx_side"], (381, -240, 64), (381, 0, 64), 160, (800, 1000))

    set_visible(("SM_BS_",))
    for obj in src.objects:
        if "SM_BS_PCB" in obj.name:
            obj.hide_render = True
    views["bs_side"] = os.path.join(OUT, "bs-side.png")
    render_ortho(views["bs_side"], (620, -900, 560), (620, 0, 560), 1400, (900, 1600))
    views["bs_top"] = os.path.join(OUT, "bs-top.png")
    render_ortho(views["bs_top"], (620, 0, 400), (620, 0, 36), 300, (1000, 1000))

    # Emitter sheet
    em = new_sheet("SH_ST_EM")
    title(em, "SH-ST-EM-001", "发射器实物结构图", "1:1", "外壳 PC+ABS")
    add_text(em, "发射器实物结构图", (16, 278), 5.2)
    add_text(em, "外形与效果图一致：珍珠白壳体、电光青灯带、前置双孔、可拆电池匣。", (16, 268), 2.6)
    place_image(em, views["em_side"], (128, 168), (150, 108))
    place_image(em, views["em_front"], (250, 175), (52, 78))
    place_image(em, views["em_top"], (128, 78), (150, 42))
    add_text(em, "左侧视", (58, 228), 2.8)
    add_text(em, "前视", (232, 220), 2.8)
    add_text(em, "俯视", (58, 104), 2.8)
    dim_h(em, 54, 204, 108, "210")
    dim_v(em, 118, 218, 210, "140")
    dim_h(em, 232, 268, 128, "36")
    notes = [
        "结构要求",
        "1. 外形 210 × 140 × 36。含电池 1500 g ± 30 g。",
        "2. 枪口上孔为激光发射口 Φ8，下孔为前置测距。",
        "3. 主板腔 96.0 × 34.0，圆角 R3.0，位于套筒下方。",
        "4. 电池匣可拆。握把配重仓不挡换电。",
        "5. 套筒配重避开激光光路和后座行程。",
        "6. 扳机释放力默认 24 N，范围 15–35 N。",
        "7. 本图按效果图外形出实物结构，开模前复核拔模。",
    ]
    for i, line in enumerate(notes):
        add_text(em, line, (286, 250 - i * 6.0), 2.3 if i else 3.0)
    render_sheet(em, os.path.join(OUT, "SH-ST-EM-001.png"))

    rx = new_sheet("SH_ST_RX")
    title(rx, "SH-ST-RX-001", "接收器实物结构图", "1:1", "外壳 PC+ABS")
    add_text(rx, "接收器实物结构图", (16, 278), 5.2)
    add_text(rx, "外形与效果图一致：圆角壳体、青色侧板、环形靶面、顶部状态灯。", (16, 268), 2.6)
    place_image(rx, views["rx_front"], (100, 160), (110, 110))
    place_image(rx, views["rx_side"], (230, 160), (70, 110))
    add_text(rx, "前视", (52, 222), 2.8)
    add_text(rx, "侧视", (204, 222), 2.8)
    dim_h(rx, 46, 154, 96, "128")
    dim_v(rx, 106, 214, 160, "128")
    dim_h(rx, 200, 242, 96, "42")
    notes = [
        "结构要求",
        "1. 外壳 128 × 128 × 42，壁厚 2.2。",
        "2. 有效靶面 Φ80.0，10 环直径 8.0。",
        "3. 靶面后为扩散片、相机和 650 nm 窄带。",
        "4. 前置测距窗和状态灯在靶面上方。",
        "5. 主板腔 98 × 98。后部凸台接底座。",
        "6. 供电 5 V，由底座提供。",
    ]
    for i, line in enumerate(notes):
        add_text(rx, line, (286, 250 - i * 6.2), 2.3 if i else 3.0)
    render_sheet(rx, os.path.join(OUT, "SH-ST-RX-001.png"))

    bs = new_sheet("SH_ST_BS")
    title(bs, "SH-ST-BS-001", "底座实物结构图", "1:8 / 1:2", "底座 PC+ABS，立杆铝合金")
    add_text(bs, "底座实物结构图", (16, 278), 5.2)
    add_text(bs, "外形与效果图一致：加重方座、圆脚、银色立杆、青色高度锁环。", (16, 268), 2.6)
    place_image(bs, views["bs_side"], (90, 150), (70, 150))
    place_image(bs, views["bs_top"], (210, 150), (100, 100))
    add_text(bs, "正视", (58, 232), 2.8)
    add_text(bs, "俯视", (168, 208), 2.8)
    dim_v(bs, 78, 228, 132, "靶心 1200")
    dim_h(bs, 160, 260, 92, "240")
    notes = [
        "结构要求",
        "1. 底座 240 × 240，四角防滑脚。",
        "2. 立杆外径 32。高度锁环锁紧后不得下滑。",
        "3. 靶心高度 900–1500，名义位置 1200。",
        "4. 板腔 84 × 56。电源 12 V。",
        "5. 顶部俯仰座固定接收器。",
        "6. 配重按倾覆试验复核。",
    ]
    for i, line in enumerate(notes):
        add_text(bs, line, (286, 250 - i * 6.2), 2.3 if i else 3.0)
    render_sheet(bs, os.path.join(OUT, "SH-ST-BS-001.png"))

    bpy.ops.wm.save_mainfile()
    return {"views": views, "sheets": [
        os.path.join(OUT, "SH-ST-EM-001.png"),
        os.path.join(OUT, "SH-ST-RX-001.png"),
        os.path.join(OUT, "SH-ST-BS-001.png"),
    ]}


result = main()
