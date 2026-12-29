"""Human Village East Entrance Kabukimon wooden gate with hanging night lanterns."""

import math
from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_template as tpl


def add_box(
    name: str,
    loc: tuple[float, float, float],
    dim: tuple[float, float, float],
    mat: str,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = dim
    tpl.assign_material(obj, mat)


def build() -> None:
    tpl.reset_scene()

    # Main gate pillars + flanking side buttress posts
    for idx, sign in enumerate((-1.0, 1.0)):
        px = sign * 3.15
        add_box(f"GateStoneBase_{idx}", (px, 0.0, 0.22), (0.68, 0.68, 0.44), "MAT_STONE_DARK")
        add_box(f"MainPillar_{idx}", (px, 0.0, 2.55), (0.40, 0.40, 4.30), "MAT_WOOD_DARK")
        # Side buttress braces (Hikae-bashira)
        for by_idx, by in enumerate((-1.05, 1.05)):
            add_box(f"BraceBase_{idx}_{by_idx}", (px, by, 0.14), (0.42, 0.42, 0.28), "MAT_STONE_DARK")
            add_box(f"BracePost_{idx}_{by_idx}", (px, by, 1.85), (0.22, 0.22, 3.25), "MAT_WOOD_AGED")
            add_box(f"BraceTie_{idx}_{by_idx}", (px, by * 0.5, 3.25), (0.20, 1.15, 0.22), "MAT_WOOD_WARM")

    # Massive lintel crossbeam (Kabuki) spanning the road
    add_box("MainLintel", (0.0, 0.0, 4.48), (8.40, 0.46, 0.44), "MAT_WOOD_DARK")
    add_box("UpperTie", (0.0, 0.0, 3.82), (6.50, 0.24, 0.26), "MAT_WOOD_WARM")
    # Center wooden village nameplate
    add_box("VillagePlaqueFrame", (0.0, -0.18, 4.15), (1.35, 0.10, 0.56), "MAT_WOOD_DARK")
    add_box("VillagePlaqueFace", (0.0, -0.22, 4.15), (1.18, 0.05, 0.44), "MAT_WOOD_WARM")

    # Protective tiled gable cap roof over the lintel
    for idx, sign in enumerate((-1.0, 1.0)):
        add_box(
            f"GateRoofSlab_{idx}",
            (0.0, sign * 0.55, 5.02),
            (8.85, 1.25, 0.16),
            "MAT_ROOF_TILE_DARK",
            rot=(-sign * 0.38, 0.0, 0.0),
        )
    add_box("GateRidge", (0.0, 0.0, 5.32), (9.00, 0.24, 0.22), "MAT_ROOF_TILE_DARK")

    # Two hanging gate lanterns with night light anchors
    for idx, sign in enumerate((-1.0, 1.0)):
        lx = sign * 2.55
        lz = 3.28
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.22, radius2=0.14, depth=0.10, location=(lx, 0.0, lz + 0.26))
        tpl.assign_material(bpy.context.active_object, "MAT_METAL_IRON")
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.20, radius2=0.20, depth=0.44, location=(lx, 0.0, lz))
        tpl.assign_material(bpy.context.active_object, "MAT_LANTERN_PAPER")
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.14, radius2=0.18, depth=0.08, location=(lx, 0.0, lz - 0.25))
        tpl.assign_material(bpy.context.active_object, "MAT_METAL_IRON")
        tpl.add_light_anchor(f"LIGHT_GATE_{idx}", (lx, 0.0, lz))

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    tpl.validate_and_report(max_tris=1800)

    repo_root = Path(__file__).resolve().parents[2]
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "village_arch.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\human-village\village_arch.blend"),
    )


if __name__ == "__main__":
    build()
