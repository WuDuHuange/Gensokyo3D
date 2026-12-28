"""Roadside mossy Jizo statue (jizo_statue) for Hakurei Shrine — TASK-QUE-003 subtask A.

Spec: specs/SHRINE_SURROUNDINGS_SPEC_02.md §3.1 (SHRINE_SURROUNDINGS_SPEC_02, MSS-02 砚, v1.0).
Target envelope: 0.72 (X) x 0.64 (Y) x 1.23 (Z) m, min_z == 0.0, front faces -Y.
Tri budget: <= 1200. No LIGHT anchor.

Deviation (documented in TASK_LOG.md):
  §3.1 Halo: keeping the table centre (0, +0.10, 1.02) with r = 0.27 puts the halo top at
  z = 1.29, which exceeds the 1.23 m target height by 0.06 m (out of tolerance). Radius
  (0.27) and x/y are kept; the centre is lowered to z = 0.962 so the halo top lands at
  z = 1.232 (same as MossHead top) -> total height 1.232 m ~ 1.23 m, halo still concentric
  in X and clearly visible around the head (6.7 cm rim at head mid-height).
"""

import math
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


def add_sphere(name, segs, rings, radius, center, mat, scale=(1.0, 1.0, 1.0)):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segs, ring_count=rings, radius=radius, location=center
    )
    obj = bpy.context.active_object
    obj.scale = scale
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

    # ORIGINAL: 路边苔藓地藏像为规格表 §3.1 的 C 级原创补全（一设未提路边地藏）；
    # 取「小石台 + 红布围兜 + 合掌」通用形制，红围兜为纯色几何、不含文字图案。

    # 双层石台
    add_box("Jizo_BaseLower_0", (0.72, 0.64, 0.16), (0.0, 0.0, 0.08), "MAT_STONE_DARK")
    add_box("Jizo_BaseUpper_0", (0.54, 0.48, 0.12), (0.0, 0.0, 0.22), "MAT_STONE_MOSS")

    # 石身（8 边圆台 0.18 -> 0.15，h 0.60）+ 8 段 × 4 环球头
    add_frustum("Jizo_Body_0", 8, 0.18, 0.15, 0.60, (0.0, 0.0, 0.58), "MAT_STONE_LIGHT")
    add_sphere("Jizo_Head_0", 8, 4, 0.20, (0.0, 0.0, 1.00), "MAT_STONE_LIGHT", scale=(1.0, 0.95, 1.08))

    # 头光（12 边圆柱，轴向沿 Y）+ 红围兜垂片（绕 X 轴 -0.0997 rad）+ 领圈
    # 偏差（见文件头）：表列头光中心 z=1.02 配 r=0.27 会顶到 z=1.29（超总高 1.23 6 cm），
    # 故保持 r=0.27 与 x/y 不动，中心 z 下移至 0.962（顶 1.232 = 总高 1.23）。
    add_cyl("Jizo_Halo_0", 12, 0.27, 0.05, (0.0, 0.10, 0.962), "MAT_STONE_DARK", rot=(math.pi / 2, 0.0, 0.0))
    add_box("Jizo_Bib_0", (0.34, 0.035, 0.28), (0.0, -0.1785, 0.74), "MAT_CLOTH_RED", rot=(-0.0997, 0.0, 0.0))
    add_cyl("Jizo_BibCollar_0", 8, 0.185, 0.05, (0.0, 0.0, 0.875), "MAT_CLOTH_RED")

    # 合掌 + 头顶青苔
    add_box("Jizo_Hands_0", (0.16, 0.07, 0.16), (0.0, -0.195, 0.56), "MAT_STONE_LIGHT")
    add_cyl("Jizo_MossHead_0", 8, 0.06, 0.04, (0.02, 0.02, 1.212), "MAT_STONE_MOSS")

    # 台角青苔 A / B
    add_cyl("Jizo_MossBaseA_0", 8, 0.07, 0.035, (-0.29, -0.24, 0.17), "MAT_STONE_MOSS")
    add_cyl("Jizo_MossBaseB_0", 8, 0.06, 0.03, (0.29, 0.24, 0.168), "MAT_STONE_MOSS")

    # 供杯 ×2（6 边圆柱）
    for i, sx in enumerate((-1.0, 1.0)):
        add_cyl(f"Jizo_Cup_{i}", 6, 0.05, 0.08, (0.19 * sx, -0.19, 0.32), "MAT_STONE_LIGHT")

    apply_rot_scale()
    report_bounds("jizo_statue")
    tpl.validate_and_report(max_tris=1200)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "jizo_statue.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\jizo_statue.blend"),
    )


if __name__ == "__main__":
    build()
