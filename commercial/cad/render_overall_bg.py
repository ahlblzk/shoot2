# -*- coding: utf-8 -*-
"""Background render of the overall product views from the saved blend."""

import os

import bpy
from mathutils import Vector

OUT = os.path.join(os.path.dirname(bpy.data.filepath), "renders")
os.makedirs(OUT, exist_ok=True)


def look_at(cam, target):
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


scene = bpy.data.scenes["RenderFamily"]
bpy.context.window.scene = scene
ground = scene.objects.get("StudioGround")
if ground:
    ground.scale = (0.45, 0.45, 1.0)
    ground.location = (40.0, -40.0, -0.6)

scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "MATERIAL"
scene.display.shading.show_shadows = False
scene.display.shading.show_cavity = True
scene.display.shading.background_type = "VIEWPORT"
scene.display.shading.background_color = (0.88, 0.89, 0.90)
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.film_transparent = False

cam = scene.camera
cam.data.clip_start = 10
cam.data.clip_end = 20000

cam.location = (640, -1560, 640)
look_at(cam, (20, -40, 500))
cam.data.lens = 28
scene.render.resolution_x = 1800
scene.render.resolution_y = 2400
scene.render.filepath = os.path.join(OUT, "overall-family.png")
bpy.ops.render.render(write_still=True)

cam.location = (360, -700, 200)
look_at(cam, (-20, -250, 70))
cam.data.lens = 50
scene.render.resolution_x = 2000
scene.render.resolution_y = 1500
scene.render.filepath = os.path.join(OUT, "overall-emitter.png")
bpy.ops.render.render(write_still=True)

for obj in scene.objects:
    if obj.name.startswith("EM_"):
        obj.hide_render = True
cam.location = (420, -1500, 700)
look_at(cam, (40, 180, 620))
cam.data.lens = 32
scene.render.resolution_x = 1600
scene.render.resolution_y = 2200
scene.render.filepath = os.path.join(OUT, "overall-receiver-base.png")
bpy.ops.render.render(write_still=True)
for obj in scene.objects:
    if obj.name.startswith("EM_"):
        obj.hide_render = False

print("RENDER_DONE")
