"""Scarlet Devil Mansion red-brick + wrought-iron wall segment (sdm_wall_segment) — TASK-QUE-006 subtask A.

Spec: handoff-que/CURRENT_TASK.md §三·A.4.
Strict module width 4.000 m (X in [-2.000, +2.000], seams flush, tiles with no gap/overlap),
height 2.850 m, depth 0.500 m (Y in [-0.250, +0.250]). min_z == 0.0, front faces -Y.
Stone plinth + red brick low wall + stone coping + two stone-capped brick piers + 25 black iron
spear bars in a dense fence. Tri budget: <= 900. No LIGHT anchor.
Materials: MAT_STONE_DARK / MAT_STONE_LIGHT / MAT_CLOTH_RED / MAT_METAL_IRON.

Design note (documented in TASK_LOG.md):
  Each segment carries a full pier at either end: pier centre x = +-1.78, shaft 0.34 sq so the
  outer abacus face lands exactly on x = +-2.000. When two modules abut, the neighbouring piers
  meet face to face at the seam (abacus 0.44 + 0.44 -> 0.88 m twin pier cluster, brick shafts
  0.34 + 0.34 with a 0.10 m vertical reveal between them because shafts are inset 0.05 m from
  the abacus edge). Plinth, plinth cap and wall coping stay continuous across the seam.

# ORIGINAL: 红魔馆红砖铁艺围墙标准段为 TASK-QUE-006 任务单第 4 条的 C 级原创补全（欧式庄园围墙通用形制）。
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


def add_cone(name, verts, r1, r2, depth, center, mat, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cone_add(
        vertices=verts, radius1=r1, radius2=r2, depth=depth, location=center, rotation=rot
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
        mw = obj.matrix_world
        for v in obj.data.vertices:
            w = mw @ v.co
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

    # ---------------- 通长石基座（4.000 x 0.500 x 0.30）+ 基座压顶（4.000 x 0.440 x 0.10） ----------------
    add_box("Wall_Plinth", (4.000, 0.500, 0.300), (0.0, 0.0, 0.150), "MAT_STONE_DARK")
    add_box("Wall_PlinthCap", (4.000, 0.440, 0.100), (0.0, 0.0, 0.350), "MAT_STONE_LIGHT")

    # ---------------- 红砖矮墙（夹在两柱之间 x +-1.61）+ 石压顶（x +-1.58，顶 1.52） ----------------
    add_box("Wall_Brick", (3.220, 0.300, 1.000), (0.0, 0.0, 0.900), "MAT_CLOTH_RED")
    add_box("Wall_Coping", (3.160, 0.400, 0.120), (0.0, 0.0, 1.460), "MAT_STONE_LIGHT")

    # ---------------- 两端厚石帽砖柱：柱心 x = +-1.78 ----------------
    PX = 1.780
    CAP_R = 0.210 * math.sqrt(2.0)  # 4 边锥转 45° 后底边半宽 0.21（=0.42/2）
    for i, sx in enumerate((-1.0, 1.0)):
        x = PX * sx
        add_box(f"Wall_PierShaft_{i}", (0.340, 0.340, 1.900), (x, 0.0, 1.350), "MAT_CLOTH_RED")
        add_box(f"Wall_PierBand_{i}", (0.400, 0.400, 0.120), (x, 0.0, 1.460), "MAT_STONE_LIGHT")
        add_box(f"Wall_PierAbacus_{i}", (0.440, 0.440, 0.140), (x, 0.0, 2.370), "MAT_STONE_LIGHT")
        add_cone(
            f"Wall_PierCap_{i}", 4, CAP_R, 0.0, 0.260, (x, 0.0, 2.570),
            "MAT_STONE_DARK", rot=(0.0, 0.0, math.pi / 4.0),
        )
        add_cone(
            f"Wall_PierFinial_{i}", 6, 0.060, 0.0, 0.150, (x, 0.0, 2.775),
            "MAT_STONE_DARK",
        )

    # ---------------- 黑铁尖矛栅栏：上下横杆 + 25 根矛杆（间距 0.13，尖顶 2.78） ----------------
    add_box("Wall_RailTop", (3.220, 0.050, 0.070), (0.0, 0.0, 2.360), "MAT_METAL_IRON")
    add_box("Wall_RailBottom", (3.220, 0.050, 0.070), (0.0, 0.0, 1.700), "MAT_METAL_IRON")
    n_spears = 25
    for i in range(n_spears):
        x = -1.56 + i * 0.13
        add_box(f"Wall_Spear_{i:02d}", (0.030, 0.030, 1.120), (x, 0.0, 2.080), "MAT_METAL_IRON")
        add_cone(
            f"Wall_SpearTip_{i:02d}", 4, 0.036, 0.0, 0.140, (x, 0.0, 2.710),
            "MAT_METAL_IRON", rot=(0.0, 0.0, math.pi / 4.0),
        )

    apply_rot_scale()
    print(f"[WALL] x_seam=+-2.000 pier_x=+-{PX:.3f} pier_abacus_outer=+-{PX + 0.22:.3f} spears={n_spears}")
    report_bounds("sdm_wall_segment")
    tpl.validate_and_report(max_tris=900)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "sdm_wall_segment.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\misty-lake-sdm\sdm_wall_segment.blend"),
    )


if __name__ == "__main__":
    build()
