"""Stylized Japanese shrine bush cluster for instanced ground foliage."""

from pathlib import Path
import random
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_template as tpl


def build() -> None:
    tpl.reset_scene()
    rng = random.Random(202609)

    clusters = [
        ((0.0, 0.0, 0.34), (0.68, 0.62, 0.42)),
        ((0.42, 0.18, 0.24), (0.48, 0.44, 0.30)),
        ((-0.38, -0.16, 0.26), (0.50, 0.46, 0.32)),
        ((0.08, -0.34, 0.22), (0.42, 0.40, 0.26)),
    ]
    for idx, (loc, scl) in enumerate(clusters):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=loc)
        obj = bpy.context.active_object
        obj.name = f"BushCluster_{idx}"
        for v in obj.data.vertices:
            n = 0.85 + rng.random() * 0.28
            v.co.x *= scl[0] * n
            v.co.y *= scl[1] * n
            v.co.z *= scl[2] * n
            if v.co.z + loc[2] < 0.0:
                v.co.z = -loc[2]
        tpl.assign_material(obj, "MAT_LEAF_GREEN")

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    tpl.validate_and_report(max_tris=400)

    repo_root = Path(__file__).resolve().parents[2]
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "shrine_bush.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\shared-props\shrine_bush.blend"),
    )


if __name__ == "__main__":
    build()
