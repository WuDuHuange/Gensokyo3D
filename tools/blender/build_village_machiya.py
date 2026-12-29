"""Modular Edo-style Human Village Machiya townhouse/shop for Gensokyo 3D (Blender 5.3+)."""

import math
from pathlib import Path
import sys
import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_template as tpl


def add_box(
    name: str,
    loc: tuple[float, float, float],
    dim: tuple[float, float, float],
    mat: str,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = dim
    tpl.assign_material(obj, mat)
    return obj


def add_cyl(name: str, loc: tuple[float, float, float], r1: float, r2: float, depth: float, verts: int, mat: str) -> None:
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    tpl.assign_material(obj, mat)


def build_pitched_roof(prefix: str, width_x: float, half_y: float, z_eave: float, z_ridge: float, thickness: float) -> None:
    slope_len = math.hypot(half_y, z_ridge - z_eave)
    angle = math.atan2(z_ridge - z_eave, half_y)
    for idx, sign in enumerate((-1.0, 1.0)):
        add_box(
            f"{prefix}_Slope_{idx}",
            (0.0, sign * half_y * 0.5, (z_eave + z_ridge) * 0.5),
            (width_x, slope_len + 0.16, thickness),
            "MAT_ROOF_TILE_DARK",
            rot=(-sign * angle, 0.0, 0.0),
        )
    add_box(f"{prefix}_Ridge", (0.0, 0.0, z_ridge + 0.10), (width_x + 0.14, 0.28, 0.24), "MAT_ROOF_TILE_DARK")

    # Gable walls closing ±X ends
    for idx, sign in enumerate((-1.0, 1.0)):
        bm = bmesh.new()
        gx = sign * (width_x * 0.5 - 0.42)
        t = 0.14
        v0 = bm.verts.new((gx, -half_y + 0.45, z_eave - 0.04))
        v1 = bm.verts.new((gx, half_y - 0.45, z_eave - 0.04))
        v2 = bm.verts.new((gx, 0.0, z_ridge - 0.02))
        v3 = bm.verts.new((gx - sign * t, -half_y + 0.45, z_eave - 0.04))
        v4 = bm.verts.new((gx - sign * t, half_y - 0.45, z_eave - 0.04))
        v5 = bm.verts.new((gx - sign * t, 0.0, z_ridge - 0.02))
        bm.faces.new((v0, v1, v2))
        bm.faces.new((v5, v4, v3))
        bm.faces.new((v0, v3, v4, v1))
        bm.faces.new((v1, v4, v5, v2))
        bm.faces.new((v2, v5, v3, v0))
        bm.normal_update()
        mesh = bpy.data.meshes.new(f"{prefix}_Gable_{idx}")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"{prefix}_Gable_{idx}", mesh)
        bpy.context.scene.collection.objects.link(obj)
        tpl.assign_material(obj, "MAT_PLASTER_WHITE")


def build() -> None:
    tpl.reset_scene()

    # 1. Stone foundation plinth grounded at z=0
    add_box("Foundation", (0.0, 0.0, 0.14), (6.4, 5.4, 0.28), "MAT_STONE_DARK")

    # 2. Ground floor timber shopfront (z = 0.28 -> 3.08)
    add_box("GroundBody", (0.0, 0.0, 1.68), (6.1, 5.0, 2.80), "MAT_WOOD_AGED")
    # Structural dark timber corner & bay columns
    for cx in (-3.05, -1.0, 1.0, 3.05):
        add_box(f"FrontCol_{cx}", (cx, -2.52, 1.68), (0.18, 0.18, 2.84), "MAT_WOOD_DARK")
        add_box(f"BackCol_{cx}", (cx, 2.52, 1.68), (0.18, 0.18, 2.84), "MAT_WOOD_DARK")

    # Warm glowing shoji shopfront window & entrance doors (emissive at night!)
    add_box("ShopWindowGlow", (-1.95, -2.53, 1.48), (1.72, 0.06, 1.80), "MAT_LANTERN_PAPER")
    add_box("ShopDoorGlow", (0.0, -2.53, 1.38), (1.68, 0.06, 2.04), "MAT_LANTERN_PAPER")
    add_box("ShopLatticeGlow", (1.95, -2.53, 1.52), (1.72, 0.06, 1.68), "MAT_LANTERN_PAPER")

    # Fine wooden Koshi lattice bars over ground-floor windows
    for lx in (-2.55, -2.25, -1.95, -1.65, -1.35, 1.35, 1.65, 1.95, 2.25, 2.55):
        add_box(f"KoshiV_{lx:.2f}", (lx, -2.58, 1.50), (0.045, 0.05, 1.84), "MAT_WOOD_DARK")
    for lz in (0.95, 1.50, 2.05):
        add_box(f"KoshiH_L_{lz:.2f}", (-1.95, -2.58, lz), (1.76, 0.05, 0.045), "MAT_WOOD_DARK")
        add_box(f"KoshiH_R_{lz:.2f}", (1.95, -2.58, lz), (1.76, 0.05, 0.045), "MAT_WOOD_DARK")

    # Red Noren shop curtain hanging over central doorway
    add_box("NorenRod", (0.0, -2.68, 2.46), (1.82, 0.05, 0.05), "MAT_WOOD_WARM")
    for idx, nx in enumerate((-0.56, 0.0, 0.56)):
        add_box(f"NorenCloth_{idx}", (nx, -2.68, 2.16), (0.48, 0.03, 0.58), "MAT_CLOTH_RED")

    # 3. First-floor overhanging eaves (Hisashi) protecting pedestrians
    add_box(
        "LowerEave",
        (0.0, -3.12, 2.98),
        (6.48, 1.35, 0.14),
        "MAT_ROOF_TILE_DARK",
        rot=(0.30, 0.0, 0.0),
    )

    # Hanging shop paper lantern under Hisashi with night light anchor
    add_cyl("LanternTop", (1.28, -3.15, 2.74), 0.14, 0.08, 0.07, 8, "MAT_METAL_IRON")
    add_cyl("LanternBody", (1.28, -3.15, 2.52), 0.14, 0.14, 0.38, 10, "MAT_LANTERN_PAPER")
    add_cyl("LanternBot", (1.28, -3.15, 2.31), 0.10, 0.13, 0.06, 8, "MAT_METAL_IRON")
    tpl.add_light_anchor("LIGHT_MACHIYA", (1.28, -3.15, 2.52))

    # 4. Second floor white plaster Kura-style upper story (z = 3.08 -> 5.08)
    add_box("UpperBody", (0.0, 0.0, 4.08), (5.95, 4.85, 2.00), "MAT_PLASTER_WHITE")
    add_box("UpperTimberBelt", (0.0, 0.0, 3.16), (6.12, 5.02, 0.18), "MAT_WOOD_DARK")
    # Mushikomado (traditional slatted upper-floor windows)
    for idx, wx in enumerate((-1.55, 1.55)):
        add_box(f"UpperWinFrame_{idx}", (wx, -2.44, 4.10), (1.35, 0.10, 0.92), "MAT_WOOD_DARK")
        add_box(f"UpperWinGlow_{idx}", (wx, -2.45, 4.10), (1.18, 0.06, 0.76), "MAT_LANTERN_PAPER")
        for k in range(-3, 4):
            add_box(f"UpperWinBar_{idx}_{k}", (wx + k * 0.17, -2.49, 4.10), (0.04, 0.05, 0.78), "MAT_WOOD_WARM")

    # 5. Main tiled gable roof
    build_pitched_roof("MainRoof", width_x=7.0, half_y=3.25, z_eave=5.02, z_ridge=6.65, thickness=0.20)

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    tpl.validate_and_report(max_tris=3500)

    repo_root = Path(__file__).resolve().parents[2]
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "village_machiya.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\human-village\village_machiya.blend"),
    )


if __name__ == "__main__":
    build()
