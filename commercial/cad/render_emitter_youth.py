# -*- coding: utf-8 -*-
"""Render the youth emitter beauty view from the saved Blender source."""

import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "structure")
BLEND = os.path.join(ROOT, "shihuan-emitter-youth.blend")


def look_at(cam, target):
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    scene = bpy.context.scene
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        internal = any(k in obj.name for k in ("PCB", "Battery", "Weight", "LaserModule", "Ranger"))
        visible = obj.name.startswith("SM_EM_") or obj.name == "SM_Ground"
        obj.hide_render = (not visible) or internal

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1200
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -0.85
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.78, 0.79, 0.81, 1)
        bg.inputs[1].default_value = 0.18

    aim = {
        "LGT_Key": ((40, 280, 260), 980000, 220),
        "LGT_Fill": ((240, -160, 150), 140000, 280),
        "LGT_Rim": ((60, -220, 190), 220000, 160),
    }
    for name, (loc, energy, size) in aim.items():
        light = bpy.data.objects.get(name)
        if light and light.data:
            light.location = loc
            light.data.energy = energy
            light.data.size = size
            look_at(light, (112, 0, 70))

    cam = scene.camera
    cam.location = (338, 278, 130)
    look_at(cam, (108, 0, 62))
    cam.data.lens = 46
    cam.data.clip_start = 1
    cam.data.clip_end = 20000

    path = os.path.join(OUT, "emitter-beauty.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("saved", path)

    bpy.ops.wm.save_mainfile()


main()
