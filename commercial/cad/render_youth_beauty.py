# -*- coding: utf-8 -*-
"""Cycles studio renders matching the approved youth effect images."""

import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(ROOT, "shihuan-youth-match.blend")
OUT = os.path.join(ROOT, "structure")

bpy.ops.wm.open_mainfile(filepath=BLEND)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 36
scene.cycles.use_denoising = True
scene.render.film_transparent = False
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "None"
scene.view_settings.exposure = -0.28

if scene.world is None:
    scene.world = bpy.data.worlds.new("World")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.86, 0.88, 0.90, 1)
    bg.inputs[1].default_value = 0.55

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


add_area("LGT_Key", 1600000, 260, (180, -300, 300))
add_area("LGT_Fill", 380000, 340, (40, 200, 160))
add_area("LGT_Rim", 420000, 180, (220, 240, 210))

ground = bpy.data.objects.get("SM_Ground")
if ground is None:
    bpy.ops.mesh.primitive_plane_add(size=5000, location=(120, 0, -0.4))
    ground = bpy.context.object
    ground.name = "SM_Ground"
mat = bpy.data.materials.get("MAT_Ground") or bpy.data.materials.new("MAT_Ground")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.90, 0.91, 0.92, 1)
bsdf.inputs["Roughness"].default_value = 0.62
if ground.data.materials:
    ground.data.materials[0] = mat
else:
    ground.data.materials.append(mat)


def look_at(cam, target):
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()


def show_only(prefixes, hide_standalone_receiver=False):
    internals = ("PCB", "Battery", "Weight", "LaserModule", "Ranger", "Camera", "Diffuser")
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        if obj.name == "SM_Ground":
            obj.hide_render = False
            continue
        visible = any(obj.name.startswith(p) for p in prefixes)
        if hide_standalone_receiver and obj.name.startswith("SM_RX_") and obj.parent is None:
            visible = False
        internal = any(k in obj.name for k in internals)
        obj.hide_render = (not visible) or internal
        obj.hide_viewport = obj.hide_render


def render(path, loc, target, res, lens):
    cam = scene.camera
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


show_only(("SM_EM_",))
ground.location = (110, 0, -0.4)
render(os.path.join(OUT, "emitter-beauty.png"), (355, -250, 122), (112, 0, 66), (1800, 1200), 46)

show_only(("SM_RX_",))
ground.location = (360, 0, -0.4)
render(os.path.join(OUT, "receiver-beauty.png"), (155, -250, 128), (361, 0, 64), (1400, 1400), 52)

show_only(("ASM_", "SM_RX_"), hide_standalone_receiver=True)
ground.location = (0, 0, -0.4)
render(os.path.join(OUT, "assembly-beauty.png"), (300, -1480, 420), (0, 0, 620), (1500, 2000), 36)

bpy.ops.wm.save_mainfile()
print("beauty renders done")
