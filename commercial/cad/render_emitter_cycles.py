# -*- coding: utf-8 -*-
"""Render the emitter in pearl white with Cycles so it can be compared with the reference."""

import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(ROOT, "shihuan-appearance-production.blend")
OUT = os.path.join(ROOT, "views", "emitter-appearance.png")

bpy.ops.wm.open_mainfile(filepath=BLEND)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 24
scene.cycles.use_denoising = False
scene.render.resolution_x = 1800
scene.render.resolution_y = 1200
scene.render.filepath = OUT
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False

if scene.world is None:
    scene.world = bpy.data.worlds.new("World")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.92, 0.93, 0.94, 1)
    bg.inputs[1].default_value = 0.8

for obj in scene.objects:
    obj.hide_render = not (obj.type == "CAMERA" or obj.name.startswith("SM_Emitter_"))

cam = scene.camera
cam.location = (360, -340, 155)
direction = Vector((100, 0, 68)) - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
cam.data.type = "PERSP"
cam.data.lens = 50
cam.data.clip_start = 1
cam.data.clip_end = 20000

key = bpy.data.lights.new("LGT_Key", "AREA")
key.energy = 1800000
key.size = 280
key_obj = bpy.data.objects.new("LGT_Key", key)
scene.collection.objects.link(key_obj)
key_obj.location = (40, -180, 260)

fill = bpy.data.lights.new("LGT_Fill", "AREA")
fill.energy = 600000
fill.size = 320
fill_obj = bpy.data.objects.new("LGT_Fill", fill)
scene.collection.objects.link(fill_obj)
fill_obj.location = (220, 160, 180)

bpy.ops.render.render(write_still=True)
print("saved", OUT)
