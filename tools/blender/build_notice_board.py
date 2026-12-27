"""Shrine notice board (notice_board) for Hakurei Shrine — TASK-QUE-002.

Spec: specs/SHRINE_PROPS_SPEC_01.md §3.5 (SHRINE_PROPS_SPEC_01, MSS-02 砚, v1.0).
Target envelope: 1.68 (X) x 0.47 (Y) x 2.06 (Z) m, min_z == 0.0, front faces -Y.
Tri budget: <= 1000. No night anchor.

Deviation (documented in TASK_LOG.md):
  §3.5 Ridge line (0, 2.02) is read as the slab MID-plane: that matches the spec's own
  checks "板底 1.996 @ 脊线" and "顶面嵌入脊檩 4 mm–2 cm". Centre is therefore the
  mid-line point at s_mid = 0.13: (0, ±0.10968, 1.95021) instead of the printed
  (0, ±0.120, 1.967) (which carries a half-thickness offset). Length stays the spec's
  0.27 m (s ∈ [-0.005, 0.265]) and the resulting eave corner y = ±0.2343 gives width
  0.469 m (table 0.47, within tolerance); top ridge corner z = 2.0396 < 2.06.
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

    # ORIGINAL: 境内木质公告牌为规格表 §3.5 的 C 级原创补全（一设只提神社境内告示，
    # 未点名具体牌体）；纸面 5 张告示中前 3 张对应 hakurei_shrine_copy.json 的 noticeBoard[0..2]。

    # 石基座 x2 + 立柱 x2
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"NoticeBoard_Base_{i}", (0.22, 0.34, 0.12), (0.66 * sx, 0.0, 0.06), "MAT_STONE_DARK")
        add_box(f"NoticeBoard_Post_{i}", (0.09, 0.09, 1.78), (0.66 * sx, 0.0, 1.01), "MAT_WOOD_DARK")

    # 板芯：背面 y = -0.040，与立柱前脸 y = -0.045 搭接 5 mm
    add_box("NoticeBoard_Panel_0", (1.33, 0.065, 0.90), (0.0, -0.0725, 1.25), "MAT_WOOD_WARM")

    # 边框立梃 x2 + 横档 x2（横档两端嵌入立梃 2 cm）
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"NoticeBoard_Stile_{i}", (0.07, 0.07, 1.04), (0.665 * sx, -0.08, 1.25), "MAT_WOOD_DARK")
    for i, z in enumerate((1.735, 0.765)):
        add_box(f"NoticeBoard_FrameRail_{i}", (1.30, 0.07, 0.07), (0.0, -0.08, z), "MAT_WOOD_DARK")

    # 张贴纸面（和纸底，代用 MAT_PLASTER_WHITE）：y -0.109..-0.101，背面嵌入板芯 4 mm
    add_box("NoticeBoard_Paper_0", (1.14, 0.008, 0.78), (0.0, -0.105, 1.20), "MAT_PLASTER_WHITE")

    # 告示纸 x5（上排 3 张 z = 1.40；下排 2 张 z = 1.02）+ 朱印 x5
    notices = [
        (-0.38, 1.40),
        (0.0, 1.40),
        (0.38, 1.40),
        (-0.22, 1.02),
        (0.22, 1.02),
    ]
    for i, (x, z) in enumerate(notices):
        add_box(f"NoticeBoard_Notice_{i}", (0.30, 0.006, 0.36), (x, -0.114, z), "MAT_CLOTH_WHITE")
        add_box(
            f"NoticeBoard_Seal_{i}", (0.045, 0.004, 0.045), (x + 0.105, -0.118, z - 0.13), "MAT_CLOTH_RED"
        )

    # 顶梁、脊檩
    add_box("NoticeBoard_TopBeam_0", (1.48, 0.10, 0.10), (0.0, 0.0, 1.91), "MAT_WOOD_DARK")
    add_box("NoticeBoard_RidgePurlin_0", (1.46, 0.08, 0.06), (0.0, 0.0, 1.97), "MAT_WOOD_DARK")

    # 屋面板 x2：脊线 (0, 2.02) → 檐口 (0.22, 1.88)，pitch = atan2(0.14, 0.22) = 32.47°
    # 脊线/檐口线取板中面：s ∈ [-0.005, 0.265]，板长 0.27、板厚 0.04；
    # 板底在脊线处 z = 1.996（压入脊檩顶 2.00 约 4 mm），板顶脊角 z = 2.0396 < 2.06（收在屋脊盖内）
    pitch = math.atan2(0.14, 0.22)
    cp, sp = math.cos(pitch), math.sin(pitch)
    thick = 0.04
    s_min, s_max = -0.005, 0.265
    length = s_max - s_min
    s_mid = 0.5 * (s_min + s_max)
    cy = s_mid * cp
    cz = 2.02 - s_mid * sp
    print(
        f"[ROOF] pitch={math.degrees(pitch):.3f}deg length={length:.4f} cy={cy:.5f} cz={cz:.5f} "
        f"underside@ridge={2.02 - 0.5 * thick / cp:.4f} top_ridge_corner={cz + 0.5 * length * sp + 0.5 * thick * cp:.4f}"
    )
    for i, sy in enumerate((-1.0, 1.0)):
        add_box(
            f"NoticeBoard_RoofSlab_{i}",
            (1.64, length, thick),
            (0.0, cy * sy, cz),
            "MAT_ROOF_TILE_DARK",
            rot=(-pitch * sy, 0.0, 0.0),
        )
    add_box("NoticeBoard_RidgeCap_0", (1.68, 0.10, 0.08), (0.0, 0.0, 2.02), "MAT_ROOF_TILE_DARK")

    apply_rot_scale()
    report_bounds("notice_board")
    tpl.validate_and_report(max_tris=1000)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "notice_board.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\notice_board.blend"),
    )


if __name__ == "__main__":
    build()
