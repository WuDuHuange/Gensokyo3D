"""Shrine rest bench (shrine_bench) for Hakurei Shrine — TASK-QUE-001 subtask B.

Spec: specs/SHRINE_PROPS_SPEC_01.md §3.4 (SHRINE_PROPS_SPEC_01, MSS-02 砚, v1.0).
Target envelope: 1.80 (X) x 0.47 (Y) x 0.82 (Z) m, min_z == 0.0, front faces -Y.
Tri budget: <= 1000. No night anchor.
"""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

_TOOLS_DIR = Path(r"C:\dev\Gensokyo3D\tools\blender")
sys.path.insert(0, str(Path(__file__).resolve().parent))
if _TOOLS_DIR.is_dir():
    sys.path.insert(0, str(_TOOLS_DIR))
import prop_template as tpl


def _register(obj, name, mat):
    obj.name = name
    obj.data.name = name
    tpl.assign_material(obj, mat)
    return obj


def add_box(name, size, center, mat, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center, rotation=rot)
    obj = bpy.context.active_object
    obj.scale = size
    return _register(obj, name, mat)


def apply_rot_scale() -> None:
    bpy.ops.object.select_all(action="DESELECT")
    active = None
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            obj.select_set(True)
            if active is None:
                active = obj
    bpy.context.view_layer.objects.active = active
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)


def report_bounds(label: str) -> None:
    bpy.context.view_layer.update()
    xs, ys, zs = [], [], []
    mats = set()
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        mats.add(obj.data.materials[0].name)
        for corner in obj.bound_box:
            w = obj.matrix_world @ Vector(corner)
            xs.append(w.x)
            ys.append(w.y)
            zs.append(w.z)
    print(
        f"[BBOX] {label}: X[{min(xs):.3f},{max(xs):.3f}] Y[{min(ys):.3f},{max(ys):.3f}] "
        f"Z[{min(zs):.3f},{max(zs):.3f}] -> L={max(xs) - min(xs):.3f} "
        f"W={max(ys) - min(ys):.3f} H={max(zs) - min(zs):.3f}"
    )
    print(f"[MATS] {label}: {', '.join(sorted(mats))}")


def build() -> None:
    tpl.reset_scene()

    # ORIGINAL: 参道休憩长椅为规格表 §3.4 的 C 级原创补全（一设未点名长椅）。

    # 前腿 x2、后腿兼靠背柱 x2
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(
            f"ShrineBench_FrontLeg_{i}", (0.07, 0.07, 0.44), (0.80 * sx, -0.165, 0.22), "MAT_WOOD_DARK"
        )
        add_box(
            f"ShrineBench_BackPost_{i}", (0.07, 0.07, 0.82), (0.80 * sx, 0.20, 0.41), "MAT_WOOD_DARK"
        )

    # 座枨 x2、侧下枨 x2（两端嵌入前后腿）
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(
            f"ShrineBench_SeatRail_{i}",
            (0.07, 0.44, 0.07),
            (0.80 * sx, 0.0025, 0.435),
            "MAT_WOOD_DARK",
        )
        add_box(
            f"ShrineBench_Stretcher_{i}",
            (0.05, 0.33, 0.05),
            (0.80 * sx, 0.02, 0.165),
            "MAT_WOOD_DARK",
        )

    # 铁脚套 x4（套住四腿脚端，z 0-0.03）
    sleeve = 0
    for sx in (-1.0, 1.0):
        for y in (-0.165, 0.20):
            add_box(
                f"ShrineBench_FootSleeve_{sleeve}",
                (0.085, 0.085, 0.03),
                (0.80 * sx, y, 0.015),
                "MAT_METAL_IRON",
            )
            sleeve += 1

    # 座板 x3（坐于座枨顶，板间缝 5 mm）
    for i, y in enumerate((-0.1625, -0.0125, 0.1375)):
        add_box(
            f"ShrineBench_SeatSlat_{i}", (1.80, 0.145, 0.045), (0.0, y, 0.4925), "MAT_WOOD_AGED"
        )

    # 靠背板 x2（背面嵌入后柱前脸 2 mm；中心 z 0.60 / 0.74）
    for i, z in enumerate((0.60, 0.74)):
        add_box(
            f"ShrineBench_BackSlat_{i}", (1.80, 0.04, 0.10), (0.0, 0.147, z), "MAT_WOOD_AGED"
        )

    # 红布坐垫 + 坐垫垂边
    add_box("ShrineBench_Cushion_0", (1.44, 0.40, 0.05), (0.0, -0.02, 0.54), "MAT_CLOTH_RED")
    add_box(
        "ShrineBench_CushionDrape_0", (1.44, 0.02, 0.20), (0.0, -0.225, 0.46), "MAT_CLOTH_RED"
    )

    apply_rot_scale()
    report_bounds("shrine_bench")
    tpl.validate_and_report(max_tris=1000)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "shrine_bench.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\shrine_bench.blend"),
    )


if __name__ == "__main__":
    build()
