"""Stylized Japanese Shrine Cedar tree (Sugi) for Blender 5.3+, deterministic."""

import math
from pathlib import Path
import random
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_template as tpl


def build() -> None:
    tpl.reset_scene()
    rng = random.Random(202605)

    # Tall straight Japanese cedar trunk grounded cleanly at z=0
    trunk_h = 10.2
    bpy.ops.mesh.primitive_cone_add(
        vertices=10,
        radius1=0.38,
        radius2=0.10,
        depth=trunk_h,
        location=(0.0, 0.0, trunk_h * 0.5),
    )
    trunk = bpy.context.active_object
    trunk.name = "CedarTrunk"
    tpl.assign_material(trunk, "MAT_WOOD_DARK")

    # 6 overlapping layered cedar foliage tiers
    tiers = [
        (3.4, 2.35, 2.1),
        (4.8, 2.05, 1.95),
        (6.2, 1.72, 1.85),
        (7.5, 1.38, 1.70),
        (8.7, 1.02, 1.55),
        (9.8, 0.65, 1.45),
    ]
    for idx, (z_bot, rad, height) in enumerate(tiers):
        bpy.ops.mesh.primitive_cone_add(
            vertices=9,
            radius1=rad,
            radius2=0.12 if idx < len(tiers) - 1 else 0.02,
            depth=height,
            location=(0.0, 0.0, z_bot + height * 0.5),
            rotation=(0.0, 0.0, idx * 0.42),
        )
        tier = bpy.context.active_object
        tier.name = f"CedarTier_{idx}"
        # Subtle organic edge undulation on bottom rim
        for v in tier.data.vertices:
            if v.co.z < 0.0:
                scale = 0.88 + rng.random() * 0.24
                v.co.x *= scale
                v.co.y *= scale
                v.co.z += (rng.random() - 0.5) * 0.16
        tpl.assign_material(tier, "MAT_LEAF_GREEN")

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    tpl.validate_and_report(max_tris=1800)

    repo_root = Path(__file__).resolve().parents[2]
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "hakurei_cedar_tree.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\shared-props\hakurei_cedar_tree.blend"),
    )


if __name__ == "__main__":
    build()
