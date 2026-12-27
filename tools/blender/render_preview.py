"""Headless Blender 5.3 preview renderer for visual QA of exported GLBs."""

import math
from pathlib import Path
import bpy
from mathutils import Vector


def look_at(obj: bpy.types.Object, target: Vector) -> None:
    direction = target - obj.location
    rot_quat = direction.to_track_quat("-Z", "Y")
    obj.rotation_euler = rot_quat.to_euler()


def render_qa() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"

    # Pleasant sky world
    world = bpy.data.worlds.new("QAWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.42, 0.58, 0.82, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    repo_root = Path(__file__).resolve().parents[2]
    models_dir = repo_root / "public" / "assets" / "models"

    # Import new shrine hall at origin
    bpy.ops.import_scene.gltf(filepath=str(models_dir / "hakurei_shrine_hall.glb"))

    # Import torii placed along approach (-Y in Blender after glTF import)
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(models_dir / "hakurei_torii.glb"))
    for obj in set(bpy.context.scene.objects) - before:
        if obj.parent is None:
            obj.location.y -= 12.5

    # Import two stone lanterns flanking the approach
    for side in (-1.0, 1.0):
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=str(models_dir / "stone_lantern_sample.glb"))
        for obj in set(bpy.context.scene.objects) - before:
            if obj.parent is None:
                obj.location.x += side * 3.4
                obj.location.y -= 8.0

    # Simple ground plane
    bpy.ops.mesh.primitive_plane_add(size=80.0, location=(0.0, -4.0, 0.0))
    ground = bpy.context.active_object
    mat = bpy.data.materials.new("GroundQA")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.25, 0.14, 1.0)
    ground.data.materials.append(mat)

    # Warm late-afternoon sun
    sun_data = bpy.data.lights.new("Sun", type="SUN")
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.90, 0.78)
    sun = bpy.data.objects.new("Sun", sun_data)
    sun.rotation_euler = (math.radians(52), math.radians(15), math.radians(-38))
    scene.collection.objects.link(sun)

    # Camera 1: Hero 3/4 view showing both Torii and Main Hall
    cam_data = bpy.data.cameras.new("QACam")
    cam_data.lens = 35.0
    cam = bpy.data.objects.new("QACam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    out_dir = Path(r"g:\我的云端硬盘\Gensokyo3D\renders")
    out_dir.mkdir(parents=True, exist_ok=True)

    cam.location = Vector((13.5, -20.5, 6.2))
    look_at(cam, Vector((0.0, -3.0, 3.0)))
    scene.render.filepath = str(out_dir / "hakurei_shrine_hero_qa.png")
    bpy.ops.render.render(write_still=True)

    # Camera 2: Close-up of Hall facade, Kohai, Saisenbako & roof eaves
    cam.location = Vector((7.5, -10.5, 3.6))
    look_at(cam, Vector((0.0, -1.0, 2.8)))
    scene.render.filepath = str(out_dir / "hakurei_hall_closeup_qa.png")
    bpy.ops.render.render(write_still=True)

    print("[QA RENDERED] Saved hero and closeup views to renders/")


if __name__ == "__main__":
    render_qa()
