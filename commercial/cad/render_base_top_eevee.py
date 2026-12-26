# -*- coding: utf-8 -*-
"""Re-render the base top view with Eevee so the drawing sheet stays clean."""

import os

import bpy

ROOT = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(ROOT, "shihuan-appearance-production.blend")
OUT = os.path.join(ROOT, "views", "ortho", "bs-top.png")

bpy.ops.wm.open_mainfile(filepath=BLEND)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1120
scene.render.resolution_y = 1120
scene.render.filepath = OUT
scene.render.film_transparent = False
if scene.world is None:
    scene.world = bpy.data.worlds.new("World")
scene.world.color = (1, 1, 1)

for obj in scene.objects:
    hide = True
    if obj.type == "CAMERA":
        hide = False
    elif obj.name.startswith("SM_Base_"):
        hide = False
    obj.hide_render = hide

cam = scene.camera
cam.location = (0, 0, 400)
cam.rotation_euler = (0, 0, 0)
cam.data.type = "ORTHO"
cam.data.ortho_scale = 280
cam.data.clip_start = 1
cam.data.clip_end = 20000

# Simple studio light so the pearl deck reads without Workbench artifacts.
light_data = bpy.data.lights.new("LGT_Top", "AREA")
light_data.energy = 800000
light_data.size = 400
light = bpy.data.objects.new("LGT_Top", light_data)
scene.collection.objects.link(light)
light.location = (80, -60, 260)

bpy.ops.render.render(write_still=True)
print("saved", OUT)
