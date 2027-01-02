"""Lakeside wooden pier (lake_pier) for Misty Lake — TASK-QUE-006 subtask A.

Spec: handoff-que/CURRENT_TASK.md §三·A.1.
Target envelope: 2.400 (X) x 6.500 (Y) x 2.970 (Z) m, min_z == 0.0, lake end faces -Y.
Deck top at z = 1.45 m; piles reach down to z = 0.0; railings, two mooring bollards and one
hanging lantern at the lake end. Tri budget: <= 1600. One LIGHT anchor: LIGHT_PIER @ lantern centre.
Materials: MAT_WOOD_AGED / MAT_WOOD_WARM / MAT_WOOD_DARK / MAT_METAL_IRON / MAT_LANTERN_PAPER / MAT_ROPE_STRAW.

# ORIGINAL: 湖畔木栈桥码头为 TASK-QUE-006 任务单第 1 条的 C 级原创补全（湖畔通用木栈桥形制；
# 一设仅提到雾之湖有湖岸水域，未点名栈桥）。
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

    DECK_TOP = 1.45
    PLANK_T = 0.06
    LEN_Y = 6.5
    WIDTH_X = 2.4

    # ---------------- 桥面木板 ×16（沿 Y 铺设，板间留 2 cm 缝，第 3/8/12 块为补换的暖色新板） ----------------
    n_planks = 16
    gap = 0.02
    plank_d = (LEN_Y - (n_planks - 1) * gap) / n_planks  # 0.3875
    y0 = -LEN_Y / 2.0 + plank_d / 2.0
    for i in range(n_planks):
        y = y0 + i * (plank_d + gap)
        mat = "MAT_WOOD_WARM" if i in (3, 8, 12) else "MAT_WOOD_AGED"
        add_box(f"Pier_Plank_{i:02d}", (WIDTH_X, plank_d, PLANK_T), (0.0, y, DECK_TOP - PLANK_T / 2.0), mat)

    # ---------------- 桥面下纵梁 ×3（沿 Y） + 横梁 ×4（沿 X） ----------------
    STRINGER_TOP = DECK_TOP - PLANK_T  # 1.39
    STRINGER_H = 0.18
    for i, sx in enumerate((-0.92, 0.0, 0.92)):
        add_box(
            f"Pier_Stringer_{i}", (0.16, 6.30, STRINGER_H),
            (sx, 0.0, STRINGER_TOP - STRINGER_H / 2.0), "MAT_WOOD_DARK",
        )
    CROSS_TOP = STRINGER_TOP - STRINGER_H  # 1.21
    CROSS_H = 0.18
    pile_ys = (-3.05, -1.02, 1.02, 3.05)
    for i, yc in enumerate(pile_ys):
        add_box(
            f"Pier_CrossBeam_{i}", (2.28, 0.16, CROSS_H),
            (0.0, yc, CROSS_TOP - CROSS_H / 2.0), "MAT_WOOD_DARK",
        )

    # ---------------- 木桩 ×8（8 边，落地 z=0，桩顶托住横梁底 1.03） ----------------
    PILE_TOP = CROSS_TOP - CROSS_H  # 1.03
    for i, sy in enumerate((-1.0, 1.0)):
        for j, yc in enumerate(pile_ys):
            add_cyl(
                f"Pier_Pile_{i}_{j}", 8, 0.105, PILE_TOP,
                (1.02 * sy, yc, PILE_TOP / 2.0), "MAT_WOOD_AGED",
            )

    # ---------------- 桩间斜撑 ×4（每侧两跨，逐跨抬向栈桥中心） ----------------
    brace_pitch = math.atan2(0.64, 1.97)  # 0.3142 rad
    brace_len = math.hypot(1.97, 0.64)  # 2.0714
    for i, sx in enumerate((-1.02, 1.02)):
        add_box(
            f"Pier_BraceAft_{i}", (0.075, brace_len, 0.09),
            (sx, -2.035, 0.64), "MAT_WOOD_DARK", rot=(brace_pitch, 0.0, 0.0),
        )
        add_box(
            f"Pier_BraceFore_{i}", (0.075, brace_len, 0.09),
            (sx, 2.035, 0.64), "MAT_WOOD_DARK", rot=(-brace_pitch, 0.0, 0.0),
        )

    # ---------------- 桥面两侧封边板 ×2（贴桥面外缘、压在纵梁外侧） ----------------
    for i, sx in enumerate((-1.17, 1.17)):
        add_box(
            f"Pier_Fascia_{i}", (0.06, 6.44, 0.12),
            (sx, 0.0, DECK_TOP - PLANK_T - 0.06), "MAT_WOOD_DARK",
        )

    # ---------------- 木栏杆：立柱 ×8（右前角改作灯柱） + 上下横栏各 2 ----------------
    POST_X = 1.10
    POST_W = 0.09
    POST_TOP = 2.35
    post_ys = (-3.12, -1.05, 1.05, 3.12)
    for i, sx in enumerate((-1.0, 1.0)):
        for j, yc in enumerate(post_ys):
            if sx > 0 and j == 0:
                continue  # 右前角由灯柱替代
            add_box(
                f"Pier_RailPost_{i}_{j}", (POST_W, POST_W, POST_TOP - DECK_TOP),
                (POST_X * sx, yc, (DECK_TOP + POST_TOP) / 2.0), "MAT_WOOD_DARK",
            )
    rail_len = 6.33
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(
            f"Pier_TopRail_{i}", (0.08, rail_len, 0.08),
            (POST_X * sx, 0.0, 2.28), "MAT_WOOD_WARM",
        )
        add_box(
            f"Pier_MidRail_{i}", (0.06, rail_len, 0.06),
            (POST_X * sx, 0.0, 1.90), "MAT_WOOD_AGED",
        )

    # ---------------- 右前角灯柱 + 挑臂 + 斜撑 + 挂灯 ----------------
    LAMP_X = POST_X  # 1.10
    LAMP_Y = -3.12
    LAMP_TOP = 2.92
    add_box(
        "Pier_LampPost", (0.10, 0.10, LAMP_TOP - DECK_TOP),
        (LAMP_X, LAMP_Y, (DECK_TOP + LAMP_TOP) / 2.0), "MAT_WOOD_DARK",
    )
    add_box("Pier_LampPostCap", (0.13, 0.13, 0.05), (LAMP_X, LAMP_Y, LAMP_TOP + 0.025), "MAT_METAL_IRON")
    # 挑臂：由灯柱向栈桥内侧（-X）伸出 0.46 m
    ARM_Z = 2.84
    ARM_LEN = 0.46
    ARM_END_X = LAMP_X - 0.07 - ARM_LEN / 2.0  # 0.80 -> arm spans 0.57..1.03
    add_box("Pier_LampArm", (ARM_LEN, 0.07, 0.07), (ARM_END_X, LAMP_Y, ARM_Z), "MAT_METAL_IRON")
    # 斜撑：灯柱 (LAMP_X-0.05, 2.64) -> 挑臂 (0.72, 2.815)
    br_dx, br_dz = 0.33, 0.175
    br_len = math.hypot(br_dx, br_dz)
    br_ry = -math.atan2(br_dz, br_dx)
    add_box(
        "Pier_LampBrace", (br_len, 0.05, 0.05),
        ((LAMP_X - 0.05 + 0.72) / 2.0, LAMP_Y, (2.64 + 2.815) / 2.0),
        "MAT_METAL_IRON", rot=(0.0, br_ry, 0.0),
    )
    # 挂灯：吊绳 + 铁顶盖 + 和纸灯体 + 铁底盘 + 底部尖饰；灯体中心即 LIGHT_PIER
    LAN_X = 0.63
    LAN_Z = 2.435
    add_cyl("Pier_LampCord", 6, 0.016, 0.10, (LAN_X, LAMP_Y, 2.755), "MAT_METAL_IRON")
    add_cone("Pier_LampRoof", 8, 0.125, 0.04, 0.09, (LAN_X, LAMP_Y, 2.655), "MAT_METAL_IRON")
    add_cyl("Pier_LampBody", 10, 0.095, 0.32, (LAN_X, LAMP_Y, LAN_Z), "MAT_LANTERN_PAPER")
    add_cyl("Pier_LampBase", 8, 0.075, 0.045, (LAN_X, LAMP_Y, 2.2525), "MAT_METAL_IRON")
    add_cone("Pier_LampFinial", 6, 0.0, 0.035, 0.06, (LAN_X, LAMP_Y, 2.20), "MAT_METAL_IRON")

    # ---------------- 系船桩 ×2（栈桥临水端内侧，带柱帽与草绳绕圈） ----------------
    for i, sx in enumerate((-0.86, 0.86)):
        add_cyl(f"Pier_Bollard_{i}", 8, 0.085, 0.42, (sx, -2.52, DECK_TOP + 0.21), "MAT_WOOD_DARK")
        add_cyl(f"Pier_BollardCap_{i}", 8, 0.105, 0.06, (sx, -2.52, DECK_TOP + 0.42 + 0.03), "MAT_WOOD_DARK")
        add_cyl(f"Pier_BollardRope_{i}", 8, 0.098, 0.11, (sx, -2.52, DECK_TOP + 0.16), "MAT_ROPE_STRAW")

    apply_rot_scale()

    tpl.add_light_anchor("LIGHT_PIER", (LAN_X, LAMP_Y, LAN_Z))
    print(f"[LIGHT] LIGHT_PIER @ ({LAN_X:.4f}, {LAMP_Y:.4f}, {LAN_Z:.4f})")
    print(f"[PIER] deck_top={DECK_TOP:.3f} deck=6.500x2.400 piles_to_z=0.000 plank_d={plank_d:.4f}")

    report_bounds("lake_pier")
    tpl.validate_and_report(max_tris=1600)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "lake_pier.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\misty-lake-sdm\lake_pier.blend"),
    )


if __name__ == "__main__":
    build()
