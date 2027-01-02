"""Formal trimmed hedge with red roses in a stone planter (sdm_rose_hedge) — TASK-QUE-006 subtask A.

Spec: handoff-que/CURRENT_TASK.md §三·A.6.
Envelope: 3.000 (X) x 1.000 (Y) x 1.150 (Z) m, min_z == 0.0, front faces -Y.
Stone planter frame (walls + overhanging caps + 4 corner posts with pyramid tops), soil bed,
clipped three-step box hedge (MAT_LEAF_GREEN), 23 red rose buds (MAT_CLOTH_RED).
Tri budget: <= 1000. No LIGHT anchor.
Materials: MAT_STONE_LIGHT / MAT_STONE_DARK / MAT_WOOD_DARK / MAT_LEAF_GREEN / MAT_CLOTH_RED.

# ORIGINAL: 欧式修剪树篱与红玫瑰花坛为 TASK-QUE-006 任务单第 6 条的 C 级原创补全（红魔馆前庭玫瑰园意象的通用形制）。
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

    # ---------------- 石砌花坛框：四壁 + 压顶 + 四角立柱（带四坡小尖帽） ----------------
    for i, sy in enumerate((-1.0, 1.0)):
        add_box(f"Hedge_WallLong_{i}", (3.000, 0.150, 0.340), (0.0, 0.425 * sy, 0.170), "MAT_STONE_LIGHT")
        add_box(f"Hedge_CapLong_{i}", (3.000, 0.190, 0.060), (0.0, 0.405 * sy, 0.370), "MAT_STONE_DARK")
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"Hedge_WallEnd_{i}", (0.150, 0.700, 0.340), (1.425 * sx, 0.0, 0.170), "MAT_STONE_LIGHT")
        add_box(f"Hedge_CapEnd_{i}", (0.190, 0.740, 0.060), (1.405 * sx, 0.0, 0.370), "MAT_STONE_DARK")
    POST_R = 0.140  # 4 边锥转 45° -> 底边半宽 = r/sqrt2 = 0.099（小于柱身半宽 0.10）
    p = 0
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_box(f"Hedge_Post_{p}", (0.200, 0.200, 0.470), (1.400 * sx, 0.400 * sy, 0.235), "MAT_STONE_LIGHT")
            add_cone(
                f"Hedge_PostCap_{p}", 4, POST_R, 0.0, 0.070, (1.400 * sx, 0.400 * sy, 0.505),
                "MAT_STONE_DARK", rot=(0.0, 0.0, math.pi / 4.0),
            )
            p += 1

    # ---------------- 土床（框内，顶 0.40） ----------------
    add_box("Hedge_Soil", (2.700, 0.700, 0.100), (0.0, 0.0, 0.350), "MAT_WOOD_DARK")

    # ---------------- 规整修剪绿篱：三级收分方盒（0.40 -> 1.10） ----------------
    add_box("Hedge_BodyLow", (2.660, 0.700, 0.440), (0.0, 0.0, 0.620), "MAT_LEAF_GREEN")
    add_box("Hedge_BodyMid", (2.580, 0.620, 0.160), (0.0, 0.0, 0.920), "MAT_LEAF_GREEN")
    add_box("Hedge_BodyTop", (2.460, 0.500, 0.100), (0.0, 0.0, 1.050), "MAT_LEAF_GREEN")

    # ---------------- 红玫瑰花苞 x23（12 顶 + 7 下层侧 + 4 中层侧），顶与花苞尖均不超 z=1.150 ----------------
    BUD_R1, BUD_R2, BUD_H = 0.058, 0.010, 0.100
    top_buds = (
        (-1.10, -0.10), (-0.86, 0.11), (-0.58, -0.14), (-0.30, 0.08),
        (-0.02, -0.12), (0.26, 0.10), (0.52, -0.08), (0.78, 0.12),
        (1.04, -0.11), (1.14, 0.07), (-0.44, 0.17), (0.66, 0.19),
    )
    n = 0
    z_top = 1.150 - BUD_H * 0.5  # 1.100 -> 苞尖正好 1.150，苞底 1.050 埋进篱顶 5 cm
    for (x, y) in top_buds:
        add_cone(f"Hedge_RoseTop_{n:02d}", 6, BUD_R1, BUD_R2, BUD_H, (x, y, z_top), "MAT_CLOTH_RED")
        n += 1
    # 下层侧花（绿篱低体 y=+-0.35，花苞基座嵌入 2 cm，尖指向外侧）
    low_front = (-1.00, -0.34, 0.30, 0.92)
    low_back = (-0.66, 0.06, 0.72)
    for x in low_front:
        add_cone(
            f"Hedge_RoseSideF_{n:02d}", 6, BUD_R1, BUD_R2, BUD_H,
            (x, -0.35 + 0.02 - BUD_H * 0.5, 0.620), "MAT_CLOTH_RED", rot=(math.pi / 2.0, 0.0, 0.0),
        )
        n += 1
    for x in low_back:
        add_cone(
            f"Hedge_RoseSideB_{n:02d}", 6, BUD_R1, BUD_R2, BUD_H,
            (x, 0.35 - 0.02 + BUD_H * 0.5, 0.620), "MAT_CLOTH_RED", rot=(-math.pi / 2.0, 0.0, 0.0),
        )
        n += 1
    # 中层侧花（绿篱中体 y=+-0.31，略小一号）
    mid_front = (-0.95, -0.30, 0.34, 0.98)
    for x in mid_front:
        add_cone(
            f"Hedge_RoseMidF_{n:02d}", 6, BUD_R1 * 0.88, BUD_R2, BUD_H * 0.88,
            (x, -0.31 + 0.02 - BUD_H * 0.44, 0.920), "MAT_CLOTH_RED", rot=(math.pi / 2.0, 0.0, 0.0),
        )
        n += 1

    apply_rot_scale()
    print(f"[HEDGE] buds={n} frame=3.000x1.000x0.400 hedge_top=1.100 bud_top=1.150")
    report_bounds("sdm_rose_hedge")
    tpl.validate_and_report(max_tris=1000)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "sdm_rose_hedge.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\misty-lake-sdm\sdm_rose_hedge.blend"),
    )


if __name__ == "__main__":
    build()
