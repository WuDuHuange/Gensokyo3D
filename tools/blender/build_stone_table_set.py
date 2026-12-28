"""Hillside overlook stone table & stools set (stone_table_set) — TASK-QUE-003 subtask A.

Spec: specs/SHRINE_SURROUNDINGS_SPEC_02.md §3.4 (SHRINE_SURROUNDINGS_SPEC_02, MSS-02 砚, v1.0).
Target envelope: 2.55 (X) x 2.29 (Y) x 0.76 (Z) m, min_z == 0.0, front faces -Y.
Tri budget: <= 1200. No LIGHT anchor.

Note: the three stools at 120 deg make the table centre (0, +0.2875) differ from the
bounding-box centre; all coordinates below are the final (already centred) ones.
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


def add_cyl(name, verts, radius, depth, center, mat, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=verts, radius=radius, depth=depth, location=center, rotation=rot
    )
    return _register(bpy.context.active_object, name, mat)


def add_frustum(name, verts, r1, r2, depth, center, mat):
    bpy.ops.mesh.primitive_cone_add(
        vertices=verts, radius1=r1, radius2=r2, depth=depth, location=center
    )
    return _register(bpy.context.active_object, name, mat)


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

    # ORIGINAL: 后山观景石桌石凳组为规格表 §3.4 的 C 级原创补全（动机 A 级：「一览幻想乡」+ 赏樱宴会）；
    # 桌面无织物、纯石作，与苔石主题一致。

    TC = (0.0, 0.2875)  # 桌面中心（包围盒居中后的局部坐标）

    # 桌柱（8 边圆台 0.34 -> 0.24）+ 桌面（16 边圆柱）+ 嵌片 + 桌面青苔 ×2
    add_frustum("StoneTable_Pedestal_0", 8, 0.34, 0.24, 0.62, (TC[0], TC[1], 0.31), "MAT_STONE_DARK")
    add_cyl("StoneTable_TableTop_0", 16, 0.78, 0.12, (TC[0], TC[1], 0.68), "MAT_STONE_LIGHT")
    add_cyl("StoneTable_Inlay_0", 8, 0.30, 0.02, (TC[0], TC[1], 0.75), "MAT_STONE_DARK")
    add_cyl("StoneTable_MossTopA_0", 8, 0.16, 0.025, (0.42, 0.6675, 0.7525), "MAT_STONE_MOSS")
    add_cyl("StoneTable_MossTopB_0", 8, 0.11, 0.025, (-0.48, -0.0125, 0.7525), "MAT_STONE_MOSS")

    # 石凳 ×3（8 边圆台凳身 + 12 边凳面）
    stools = ((0.0, -0.8625), (-0.996, 0.8625), (0.996, 0.8625))
    for i, (x, y) in enumerate(stools):
        add_frustum(f"StoneTable_StoolBody_{i}", 8, 0.26, 0.21, 0.38, (x, y, 0.19), "MAT_STONE_DARK")
        add_cyl(f"StoneTable_StoolSeat_{i}", 12, 0.28, 0.08, (x, y, 0.42), "MAT_STONE_LIGHT")

    # 桌脚地苔 ×2
    for i, sx in enumerate((-1.0, 1.0)):
        add_cyl(f"StoneTable_MossGround_{i}", 8, 0.14, 0.03, (0.44 * sx, 0.2875, 0.015), "MAT_STONE_MOSS")

    apply_rot_scale()
    report_bounds("stone_table_set")
    tpl.validate_and_report(max_tris=1200)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "stone_table_set.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\stone_table_set.blend"),
    )


if __name__ == "__main__":
    build()
