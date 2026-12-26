# -*- coding: utf-8 -*-
import bpy
from mathutils import Vector

bpy.ops.wm.open_mainfile(filepath=r"d:\十环科技\十环科技\hardware\commercial\cad\shihuan-emitter-youth.blend")
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "MATERIAL"
scene.render.resolution_x = 1400
scene.render.resolution_y = 900
cam = scene.camera

def prep(hide_ground, hide_details):
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        internal = any(k in o.name for k in ("PCB", "Battery", "Weight", "LaserModule", "Ranger"))
        visible = o.name.startswith("SM_EM_") or o.name == "SM_Ground"
        o.hide_render = (not visible) or internal
        if hide_ground and o.name == "SM_Ground":
            o.hide_render = True
        if hide_details and o.name.startswith("SM_EM_") and o.name not in {
            "SM_EM_Frame", "SM_EM_Slide", "SM_EM_Magazine", "SM_EM_Trigger", "SM_EM_MagFloor"
        }:
            o.hide_render = True

def shot(path):
    cam.location = (318, 268, 132)
    cam.rotation_euler = (Vector((112, 0, 62)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 50
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("saved", path)

prep(True, False)
shot(r"d:\十环科技\十环科技\hardware\commercial\cad\structure\emitter-noground.png")
prep(True, True)
shot(r"d:\十环科技\十环科技\hardware\commercial\cad\structure\emitter-core-hero.png")
