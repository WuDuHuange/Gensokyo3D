"""Smoke-test asset: Japanese stone lantern (Toro) with night light anchor."""

from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_template as tpl


def add_cylinder(name: str, radius1: float, radius2: float, depth: float, z_bottom: float, verts: int, mat: str) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cone_add(
        vertices=verts,
        radius1=radius1,
        radius2=radius2,
        depth=depth,
        location=(0.0, 0.0, z_bottom + depth * 0.5),
    )
    obj = bpy.context.active_object
    obj.name = name
    tpl.assign_material(obj, mat)
    return obj


def build() -> None:
    tpl.reset_scene()

    # Hexagonal stone base
    add_cylinder("Base", 0.38, 0.32, 0.22, 0.0, 6, "MAT_STONE_DARK")
    # Pillar shaft
    add_cylinder("Shaft", 0.14, 0.12, 0.85, 0.22, 8, "MAT_STONE_LIGHT")
    # Middle platform (Chudai)
    add_cylinder("Chudai", 0.20, 0.34, 0.18, 1.07, 6, "MAT_STONE_LIGHT")
    # Firebox paper core (emissive at night)
    add_cylinder("FireboxCore", 0.19, 0.19, 0.34, 1.25, 6, "MAT_LANTERN_PAPER")
    # Firebox stone frame posts
    import math
    for i in range(6):
        ang = i * (math.pi / 3.0)
        x = math.cos(ang) * 0.21
        y = math.sin(ang) * 0.21
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, 1.42))
        post = bpy.context.active_object
        post.name = f"FramePost_{i}"
        post.scale = (0.045, 0.045, 0.36)
        post.rotation_euler = (0.0, 0.0, ang)
        tpl.assign_material(post, "MAT_STONE_DARK")

    # Roof umbrella (Kasa)
    add_cylinder("Roof", 0.48, 0.10, 0.28, 1.59, 6, "MAT_STONE_MOSS")
    # Finial jewel (Hoju)
    add_cylinder("Hoju", 0.09, 0.02, 0.16, 1.87, 8, "MAT_STONE_LIGHT")

    # Night light anchor inside firebox
    tpl.add_light_anchor("LIGHT_LANTERN", (0.0, 0.0, 1.42))

    tpl.validate_and_report(max_tris=1500)

    repo_root = Path(__file__).resolve().parents[2]
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "stone_lantern_sample.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\shared-props\stone_lantern_sample.blend"),
    )


if __name__ == "__main__":
    build()
