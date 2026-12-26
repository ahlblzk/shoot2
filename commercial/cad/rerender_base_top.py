# -*- coding: utf-8 -*-
import os
import bpy

ROOT = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "shihuan-appearance-production.blend"))
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 16
scene.cycles.use_denoising = False
scene.render.resolution_x = 1120
scene.render.resolution_y = 1120
scene.render.filepath = os.path.join(ROOT, "views", "ortho", "bs-top.png")
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
if scene.world is None:
    scene.world = bpy.data.worlds.new("World")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (1, 1, 1, 1)
    bg.inputs[1].default_value = 1.0

for obj in scene.objects:
    obj.hide_render = not (obj.type == "CAMERA" or obj.name.startswith("SM_Base_"))

cam = scene.camera
cam.location = (0, 0, 400)
cam.rotation_euler = (0, 0, 0)
cam.data.type = "ORTHO"
cam.data.ortho_scale = 280
cam.data.clip_start = 1
cam.data.clip_end = 20000

light_data = bpy.data.lights.new("LGT_Top", "AREA")
light_data.energy = 2500000
light_data.size = 500
light = bpy.data.objects.new("LGT_Top", light_data)
scene.collection.objects.link(light)
light.location = (40, -30, 280)

bpy.ops.render.render(write_still=True)
print("saved", scene.render.filepath)
