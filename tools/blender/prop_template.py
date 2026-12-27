"""Shared Blender 5.3+ helper utilities for Gensokyo 3D asset scripts."""

from pathlib import Path
import bpy
import mathutils

PALETTE_HEX = {
    "MAT_WOOD_DARK": 0x4B3629,
    "MAT_WOOD_WARM": 0x8C5A38,
    "MAT_WOOD_AGED": 0x6F5B4B,
    "MAT_VERMILION": 0xC93B2B,
    "MAT_PLASTER_WHITE": 0xEDE6D8,
    "MAT_ROOF_THATCH": 0x7C6A4E,
    "MAT_ROOF_TILE_DARK": 0x363B42,
    "MAT_ROOF_COPPER_AGED": 0x4C7C6F,
    "MAT_STONE_LIGHT": 0xA6A39A,
    "MAT_STONE_DARK": 0x67696D,
    "MAT_STONE_MOSS": 0x5C724D,
    "MAT_METAL_IRON": 0x2F3338,
    "MAT_METAL_BRASS": 0xC8A24B,
    "MAT_CLOTH_WHITE": 0xF4F1EA,
    "MAT_CLOTH_RED": 0xB82E2E,
    "MAT_ROPE_STRAW": 0xB89B63,
    "MAT_LANTERN_PAPER": 0xFFF0D4,
    "MAT_LEAF_GREEN": 0x4D7C42,
    "MAT_LEAF_SAKURA": 0xF2B5C4,
}


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _hex_to_linear_rgba(hex_val: int) -> tuple[float, float, float, float]:
    def srgb_to_lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r = srgb_to_lin(((hex_val >> 16) & 0xFF) / 255.0)
    g = srgb_to_lin(((hex_val >> 8) & 0xFF) / 255.0)
    b = srgb_to_lin((hex_val & 0xFF) / 255.0)
    return (r, g, b, 1.0)


def get_material(name: str) -> bpy.types.Material:
    if name not in PALETTE_HEX:
        raise ValueError(f"Material '{name}' is not in PALETTE_HEX whitelist.")
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = _hex_to_linear_rgba(PALETTE_HEX[name])
            bsdf.inputs["Roughness"].default_value = 0.8
    return mat


def assign_material(obj: bpy.types.Object, mat_name: str) -> None:
    mat = get_material(mat_name)
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def add_light_anchor(name: str, location: tuple[float, float, float]) -> bpy.types.Object:
    if not name.startswith("LIGHT_"):
        name = f"LIGHT_{name}"
    empty = bpy.data.objects.new(name, None)
    empty.location = location
    bpy.context.scene.collection.objects.link(empty)
    return empty


def validate_and_report(max_tris: int = 5500) -> dict[str, float]:
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    min_z = float("inf")
    max_z = float("-inf")

    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        mesh = eval_obj.to_mesh()
        mesh.calc_loop_triangles()
        total_tris += len(mesh.loop_triangles)
        for v in mesh.vertices:
            world_v = obj.matrix_world @ v.co
            min_z = min(min_z, world_v.z)
            max_z = max(max_z, world_v.z)
        eval_obj.to_mesh_clear()

    if total_tris > max_tris:
        print(f"[WARN] Triangle count {total_tris} exceeds budget {max_tris}")
    if abs(min_z) > 0.02:
        print(f"[WARN] Asset min_z is {min_z:.4f} (expected 0.0)")
    print(f"[ASSET OK] tris={total_tris}, height={max_z - min_z:.3f}m, min_z={min_z:.4f}m")
    return {"tris": total_tris, "min_z": min_z, "max_z": max_z}


def export_glb(output_path: str | Path, blend_archive_path: str | Path | None = None) -> None:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    if blend_archive_path is not None:
        blend_out = Path(blend_archive_path)
        blend_out.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))

    bpy.ops.export_scene.gltf(
        filepath=str(out),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
    )
    print(f"[EXPORTED] {out}")
