# -*- coding: utf-8 -*-
"""Read the production blend and render overall product images."""

import math
import os

import bpy
from mathutils import Vector

OUT = os.path.join(os.path.dirname(bpy.data.filepath), "renders")
os.makedirs(OUT, exist_ok=True)


def principled(name, color, rough=0.4, metal=0.0, emit=0.0):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = color
        bsdf.inputs["Emission Strength"].default_value = emit
    mat.diffuse_color = color
    return mat


MATS = {
    "Pearl": principled("R_Pearl", (0.93, 0.92, 0.88, 1), 0.38, 0.0),
    "CoolGray": principled("R_Gray", (0.48, 0.52, 0.56, 1), 0.46, 0.05),
    "Cyan": principled("R_Cyan", (0.00, 0.78, 0.86, 1), 0.22, 0.0, 3.5),
    "Dark": principled("R_Dark", (0.06, 0.07, 0.08, 1), 0.35, 0.1),
    "Steel": principled("R_Steel", (0.62, 0.65, 0.68, 1), 0.28, 0.85),
    "Rubber": principled("R_Rubber", (0.12, 0.12, 0.13, 1), 0.72, 0.0),
    "Face": principled("R_Face", (0.10, 0.11, 0.12, 1), 0.5, 0.0),
    "Ring": principled("R_Ring", (0.92, 0.93, 0.94, 1), 0.4, 0.0),
}


def look_at(cam, target):
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def ensure_scene():
    scene = bpy.data.scenes.get("RenderFamily")
    if scene is None:
        scene = bpy.data.scenes.new("RenderFamily")
    # Clear previous render objects.
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 2400
    scene.render.resolution_y = 1800
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Standard"
    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 64
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = False
    if scene.world is None:
        scene.world = bpy.data.worlds.new("RenderWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.78, 0.80, 0.82, 1)
        bg.inputs["Strength"].default_value = 0.6
    return scene


def copy_meshes(src_scene, scene, coll, offset, rot_z=0.0):
    copies = []
    rot = math.radians(rot_z)
    c, s = math.cos(rot), math.sin(rot)
    for obj in src_scene.objects:
        if obj.type != "MESH":
            continue
        dup = obj.copy()
        dup.data = obj.data.copy()
        # Place by rotating around source origin, then offset.
        loc = obj.location.copy()
        rx = loc.x * c - loc.y * s
        ry = loc.x * s + loc.y * c
        dup.location = (rx + offset[0], ry + offset[1], loc.z + offset[2])
        dup.rotation_euler = obj.rotation_euler.copy()
        dup.rotation_euler.z += rot
        dup.scale = obj.scale.copy()
        coll.objects.link(dup)
        src_mat = obj.material_slots[0].material.name if obj.material_slots and obj.material_slots[0].material else ""
        key = src_mat if src_mat in MATS else "Pearl"
        dup.data.materials.clear()
        dup.data.materials.append(MATS[key])
        copies.append(dup)
    return copies


def add_studio(scene):
    # Ground
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(80, 0, -0.4))
    ground = bpy.context.object
    ground.name = "StudioGround"
    ground.data.materials.append(principled("R_Ground", (0.72, 0.74, 0.76, 1), 0.7))
    for c in list(ground.users_collection):
        c.objects.unlink(ground)
    scene.collection.objects.link(ground)

    def area(name, loc, rot, size, energy, color):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.size = size
        data.color = color
        obj = bpy.data.objects.new(name, data)
        obj.location = loc
        obj.rotation_euler = rot
        scene.collection.objects.link(obj)
        return obj

    area("Key", (-200, -700, 900), (math.radians(55), 0, math.radians(-20)), 700, 8.0e7, (1.0, 0.98, 0.95))
    area("Fill", (600, -400, 500), (math.radians(65), 0, math.radians(40)), 900, 3.0e7, (0.85, 0.92, 1.0))
    area("Rim", (200, 700, 800), (math.radians(50), 0, math.radians(180)), 500, 4.0e7, (1, 1, 1))

    cam_data = bpy.data.cameras.new("RenderCam")
    cam_data.lens = 50
    cam_data.clip_start = 10
    cam_data.clip_end = 20000
    cam = bpy.data.objects.new("RenderCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def render_to(scene, path, location, target, lens, res):
    cam = scene.camera
    cam.location = location
    look_at(cam, target)
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    bpy.context.window.scene = scene
    bpy.ops.render.render(write_still=True)


def main():
    scene = ensure_scene()
    bpy.context.window.scene = scene
    coll = bpy.data.collections.new("RenderProducts")
    scene.collection.children.link(coll)

    # Receiver face looks toward -X. Put the stand on the right, emitter in front-left
    # with its muzzle (+X) aimed at the target.
    copy_meshes(bpy.data.scenes["Assembly3D"], scene, coll, (260, 40, 0), 0)
    copy_meshes(bpy.data.scenes["Emitter3D"], scene, coll, (-40, -260, 0), 18)

    cam = add_studio(scene)
    outputs = []

    family = os.path.join(OUT, "overall-family.png")
    render_to(scene, family, (-520, -980, 520), (80, -40, 420), 45, (2400, 1800))
    outputs.append(family)

    emitter = os.path.join(OUT, "overall-emitter.png")
    render_to(scene, emitter, (-180, -620, 180), (70, -250, 70), 70, (2000, 1500))
    outputs.append(emitter)

    target = os.path.join(OUT, "overall-receiver-base.png")
    render_to(scene, target, (-280, -720, 620), (250, 40, 560), 55, (1600, 2200))
    outputs.append(target)

    return {"outputs": outputs, "scene": scene.name, "camera": cam.name}


result = main()
