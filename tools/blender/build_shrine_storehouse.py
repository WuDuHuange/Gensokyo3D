"""Weathered wooden shrine storehouse (Kura / backyard shed) for Hakurei Shrine."""

import math
from pathlib import Path
import sys
import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_template as tpl


def add_box(
    name: str,
    location: tuple[float, float, float],
    dimensions: tuple[float, float, float],
    mat_name: str,
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = dimensions
    tpl.assign_material(obj, mat_name)
    return obj


def build_gable_roof(half_x: float, half_y: float, z_eave: float, z_ridge: float, thickness: float) -> None:
    bm = bmesh.new()
    # Two sloped roof slabs meeting cleanly at ridge x=0 (gable facing ±X, slopes along ±Y)
    slope_len = math.hypot(half_y, z_ridge - z_eave)
    angle = math.atan2(z_ridge - z_eave, half_y)

    for idx, sign in enumerate((-1.0, 1.0)):
        bpy.ops.mesh.primitive_cube_add(
            size=1.0,
            location=(0.0, sign * (half_y * 0.5), (z_eave + z_ridge) * 0.5),
            rotation=(-sign * angle, 0.0, 0.0),
        )
        slab = bpy.context.active_object
        slab.name = f"StorehouseRoofSlab_{idx}"
        slab.scale = (half_x * 2.0, slope_len + 0.16, thickness)
        tpl.assign_material(slab, "MAT_ROOF_TILE_DARK")

    # Ridge cap beam
    add_box("StorehouseRidge", (0.0, 0.0, z_ridge + 0.10), (half_x * 2.08, 0.24, 0.22), "MAT_ROOF_TILE_DARK")

    # Gable triangles sealing ±X ends
    for idx, sign in enumerate((-1.0, 1.0)):
        bm = bmesh.new()
        gx = sign * (half_x - 0.34)
        v0 = bm.verts.new((gx, -half_y + 0.38, z_eave - 0.05))
        v1 = bm.verts.new((gx, half_y - 0.38, z_eave - 0.05))
        v2 = bm.verts.new((gx, 0.0, z_ridge - 0.02))
        v3 = bm.verts.new((gx - sign * 0.12, -half_y + 0.38, z_eave - 0.05))
        v4 = bm.verts.new((gx - sign * 0.12, half_y - 0.38, z_eave - 0.05))
        v5 = bm.verts.new((gx - sign * 0.12, 0.0, z_ridge - 0.02))
        bm.faces.new((v0, v1, v2))
        bm.faces.new((v5, v4, v3))
        bm.faces.new((v0, v3, v4, v1))
        bm.faces.new((v1, v4, v5, v2))
        bm.faces.new((v2, v5, v3, v0))
        bm.normal_update()
        mesh = bpy.data.meshes.new(f"GableEnd_{idx}")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"GableEnd_{idx}", mesh)
        bpy.context.scene.collection.objects.link(obj)
        tpl.assign_material(obj, "MAT_PLASTER_WHITE")


def build() -> None:
    tpl.reset_scene()

    # Stone foundation base grounded at z=0
    add_box("BaseStone", (0.0, 0.0, 0.16), (4.6, 3.2, 0.32), "MAT_STONE_DARK")

    # Main aged timber wall body
    wall_h = 2.45
    wall_z = 0.32 + wall_h * 0.5
    add_box("WallCore", (0.0, 0.0, wall_z), (4.2, 2.8, wall_h), "MAT_WOOD_AGED")

    # Corner & mid dark timber structural posts
    for px in (-2.1, 0.0, 2.1):
        for py in (-1.4, 1.4):
            add_box(f"Post_{px}_{py}", (px, py, wall_z), (0.18, 0.18, wall_h + 0.06), "MAT_WOOD_DARK")

    # Horizontal girts
    for bz in (0.40, 2.70):
        add_box(f"GirtFront_{bz}", (0.0, -1.42, bz), (4.36, 0.10, 0.14), "MAT_WOOD_DARK")
        add_box(f"GirtBack_{bz}", (0.0, 1.42, bz), (4.36, 0.10, 0.14), "MAT_WOOD_DARK")

    # Sliding wooden double door on front (-Y) face with iron lock bar
    add_box("DoorFrame", (-0.65, -1.44, 1.32), (1.58, 0.10, 1.98), "MAT_WOOD_DARK")
    add_box("DoorLeafL", (-1.02, -1.46, 1.30), (0.72, 0.06, 1.88), "MAT_WOOD_WARM")
    add_box("DoorLeafR", (-0.28, -1.46, 1.30), (0.72, 0.06, 1.88), "MAT_WOOD_WARM")
    add_box("DoorLockBar", (-0.65, -1.50, 1.25), (0.34, 0.04, 0.07), "MAT_METAL_IRON")
    add_box("DoorStep", (-0.65, -1.70, 0.12), (1.65, 0.45, 0.24), "MAT_STONE_LIGHT")

    # Small slatted wooden vent window on right front bay
    add_box("VentFrame", (1.05, -1.44, 1.95), (1.05, 0.08, 0.65), "MAT_WOOD_DARK")
    for k in range(-3, 4):
        add_box(f"VentBar_{k}", (1.05 + k * 0.13, -1.46, 1.95), (0.04, 0.05, 0.56), "MAT_WOOD_WARM")

    # Overhanging gable roof
    build_gable_roof(half_x=2.65, half_y=1.95, z_eave=2.72, z_ridge=3.85, thickness=0.18)

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    tpl.validate_and_report(max_tris=1800)

    repo_root = Path(__file__).resolve().parents[2]
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "shrine_storehouse.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\shrine_storehouse.blend"),
    )


if __name__ == "__main__":
    build()
