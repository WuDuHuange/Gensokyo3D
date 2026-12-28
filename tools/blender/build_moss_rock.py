"""Stylized mossy garden boulder for instanced placement around pond, cliffs, and stairs."""

from pathlib import Path
import random
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_template as tpl


def build() -> None:
    tpl.reset_scene()
    rng = random.Random(202608)

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(0.0, 0.0, 0.42))
    rock = bpy.context.active_object
    rock.name = "MossBoulder"
    for v in rock.data.vertices:
        v.co.x *= 1.15 * (0.82 + rng.random() * 0.34)
        v.co.y *= 0.92 * (0.82 + rng.random() * 0.34)
        v.co.z *= 0.65 * (0.85 + rng.random() * 0.26)
        if v.co.z < -0.42:
            v.co.z = -0.42  # flat grounded bottom at world z=0
    tpl.assign_material(rock, "MAT_STONE_DARK")

    # Small mossy cap boulder nested cleanly on top shoulder
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.48, location=(0.24, -0.15, 0.62))
    moss = bpy.context.active_object
    moss.name = "MossPatch"
    moss.scale = (1.1, 0.9, 0.45)
    tpl.assign_material(moss, "MAT_STONE_MOSS")

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    tpl.validate_and_report(max_tris=400)

    repo_root = Path(__file__).resolve().parents[2]
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "moss_rock.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\shared-props\moss_rock.blend"),
    )


if __name__ == "__main__":
    build()
