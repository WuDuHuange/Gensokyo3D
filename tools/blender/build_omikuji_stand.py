"""Omikuji stand (omikuji_stand) for Hakurei Shrine — TASK-QUE-001 subtask B.

Spec: specs/SHRINE_PROPS_SPEC_01.md §3.3 (SHRINE_PROPS_SPEC_01, MSS-02 砚, v1.0).
Target envelope: 1.28 (X) x 0.82 (Y) x 1.58 (Z) m, min_z == 0.0, front faces -Y.
Tri budget: <= 1500. Night anchor: LIGHT_OMIKUJI @ (0.0, -0.26, 1.16).
"""

import math
import random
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


def add_cyl(name, radius, depth, center, mat, verts=8, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=verts, radius=radius, depth=depth, location=center, rotation=rot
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
    rng = random.Random(42)

    # ORIGINAL: 神签抽签台为规格表 §3.3 的 C 级原创补全（一设无神签设施）；
    # 12 支签条对应 hakurei_shrine_copy.json 的 omikuji_01..12。
    pitch = math.atan2(1.54 - 1.34, 0.38)

    # 台面、台腿 x4、横枨 x4、下层搁板
    add_box("OmikujiStand_Top_0", (1.10, 0.62, 0.05), (0.0, 0.0, 0.745), "MAT_WOOD_WARM")
    leg = 0
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_box(
                f"OmikujiStand_Leg_{leg}",
                (0.07, 0.07, 0.72),
                (0.48 * sx, 0.25 * sy, 0.36),
                "MAT_WOOD_DARK",
            )
            leg += 1
    for i, sy in enumerate((-1.0, 1.0)):
        add_box(
            f"OmikujiStand_ApronFB_{i}",
            (1.02, 0.035, 0.08),
            (0.0, 0.25 * sy, 0.64),
            "MAT_WOOD_DARK",
        )
    for i, sx in enumerate((-1.0, 1.0)):
        # 左/右横枨沿 Y 向延伸 0.54 m
        add_box(
            f"OmikujiStand_ApronLR_{i}",
            (0.035, 0.54, 0.08),
            (0.48 * sx, 0.0, 0.64),
            "MAT_WOOD_DARK",
        )
    add_box("OmikujiStand_Shelf_0", (0.98, 0.54, 0.035), (0.0, 0.0, 0.2175), "MAT_WOOD_WARM")

    # 后立柱 / 前立柱 x2、檐檩 x2、屋面板 x2、屋脊盖
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(
            f"OmikujiStand_BackPost_{i}",
            (0.06, 0.06, 0.57),
            (0.50 * sx, 0.26, 1.055),
            "MAT_WOOD_DARK",
        )
        add_box(
            f"OmikujiStand_FrontPost_{i}",
            (0.06, 0.06, 0.57),
            (0.50 * sx, -0.26, 1.055),
            "MAT_WOOD_DARK",
        )
    for i, sy in enumerate((-1.0, 1.0)):
        add_box(
            f"OmikujiStand_EaveBeam_{i}",
            (1.16, 0.06, 0.06),
            (0.0, 0.26 * sy, 1.37),
            "MAT_WOOD_DARK",
        )
        # 屋面板：+Y 侧绕 X 轴 -pitch，-Y 侧 +pitch。
        # 脊端取 s=0.005（外角 z=1.5775，压于屋脊盖顶 1.58 之下），檐端延至 s=0.44，总宽贴合 0.82
        add_box(
            f"OmikujiStand_RoofSlab_{i}",
            (1.24, 0.435, 0.045),
            (0.0, 0.2074 * sy, 1.4563),
            "MAT_ROOF_TILE_DARK",
            rot=(-pitch * sy, 0.0, 0.0),
        )
    add_box("OmikujiStand_RidgeCap_0", (1.28, 0.09, 0.08), (0.0, 0.0, 1.54), "MAT_ROOF_TILE_DARK")

    # 签纸板（背面嵌入后立柱 5 mm，顶边嵌入檐檩 2 cm）
    add_box("OmikujiStand_PaperBoard_0", (0.86, 0.04, 0.41), (0.0, 0.215, 1.155), "MAT_WOOD_WARM")

    # 签筒 + 筒盖 + 铜钮
    add_cyl("OmikujiStand_Drum_0", 0.14, 0.26, (-0.16, -0.02, 0.90), "MAT_WOOD_WARM", verts=6)
    add_cyl("OmikujiStand_DrumLid_0", 0.15, 0.035, (-0.16, -0.02, 1.0475), "MAT_WOOD_DARK", verts=6)
    add_cyl("OmikujiStand_DrumKnob_0", 0.022, 0.07, (-0.16, -0.02, 1.10), "MAT_METAL_BRASS", verts=8)

    # 签条 x12：以签筒轴心为圆心、r = 0.09 均布，Random(42) 抖动 ±4°，下端插入筒盖
    for i in range(12):
        ang = math.radians(i * 30.0) + math.radians(rng.uniform(-4.0, 4.0))
        x = -0.16 + 0.09 * math.cos(ang)
        y = -0.02 + 0.09 * math.sin(ang)
        add_box(
            f"OmikujiStand_Stick_{i}",
            (0.012, 0.012, 0.15),
            (x, y, 1.115),
            "MAT_WOOD_AGED",
            rot=(0.0, 0.0, ang),
        )

    # 赛钱/签纸箱 + 箱盖 + 投币口铜片
    add_box("OmikujiStand_DrawerBox_0", (0.30, 0.22, 0.15), (0.30, 0.0, 0.845), "MAT_WOOD_DARK")
    add_box("OmikujiStand_DrawerLid_0", (0.32, 0.24, 0.03), (0.30, 0.0, 0.935), "MAT_WOOD_WARM")
    add_box(
        "OmikujiStand_SlotPlate_0", (0.10, 0.035, 0.006), (0.30, 0.0, 0.953), "MAT_METAL_BRASS"
    )

    # 签纸卷 x6 + 红绳 x6（背面嵌入签纸板前脸 2 mm）
    for i, x in enumerate((-0.30, -0.18, -0.06, 0.06, 0.18, 0.30)):
        add_cyl(
            f"OmikujiStand_PaperRoll_{i}", 0.022, 0.26, (x, 0.175, 1.15), "MAT_CLOTH_WHITE", verts=6
        )
        add_box(
            f"OmikujiStand_RollTie_{i}", (0.05, 0.03, 0.012), (x, 0.175, 1.15), "MAT_CLOTH_RED"
        )

    # 檐下吊纸灯 + 吊绳（上端接前檐檩底 1.34）
    add_cyl(
        "OmikujiStand_Lantern_0", 0.07, 0.16, (0.0, -0.26, 1.16), "MAT_LANTERN_PAPER", verts=6
    )
    add_box("OmikujiStand_Cord_0", (0.010, 0.010, 0.10), (0.0, -0.26, 1.29), "MAT_ROPE_STRAW")

    # 夜景真灯锚点：吊纸灯中心
    tpl.add_light_anchor("LIGHT_OMIKUJI", (0.0, -0.26, 1.16))

    apply_rot_scale()
    report_bounds("omikuji_stand")
    tpl.validate_and_report(max_tris=1500)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "omikuji_stand.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\omikuji_stand.blend"),
    )


if __name__ == "__main__":
    build()
