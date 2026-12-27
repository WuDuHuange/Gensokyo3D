"""Ema rack (ema_rack) for Hakurei Shrine — TASK-QUE-001 subtask B.

Spec: specs/SHRINE_PROPS_SPEC_01.md §3.2 (SHRINE_PROPS_SPEC_01, MSS-02 砚, v1.0).
Target envelope: 2.28 (X) x 0.74 (Y) x 2.20 (Z) m, min_z == 0.0, front faces -Y.
Tri budget: <= 1500.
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

    # ORIGINAL: 绘马架为《博丽神社外围道具规格表》§3.2 的 C 级原创补全（一设未点名绘马设施）。
    # 屋顶坡度由脊线 (y=0, z=2.12) 与檐口线 (y=±0.32, z=1.94) 求得。
    pitch = math.atan2(2.12 - 1.94, 0.32)

    # 石基座 x2 + 立柱 x2 + 可选斜撑 x2（立柱内侧 -> 顶梁底）
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"EmaRack_Base_{i}", (0.22, 0.38, 0.10), (0.80 * sx, 0.0, 0.05), "MAT_STONE_DARK")
        add_box(f"EmaRack_Post_{i}", (0.10, 0.10, 1.76), (0.80 * sx, 0.0, 0.98), "MAT_WOOD_DARK")
        a = Vector((0.75 * sx, 0.0, 1.55))
        b = Vector((0.95 * sx, 0.0, 1.87))
        brace = add_box(
            f"EmaRack_Brace_{i}", (0.05, 0.05, 0.38), tuple((a + b) / 2.0), "MAT_WOOD_DARK"
        )
        brace.rotation_mode = "QUATERNION"
        brace.rotation_quaternion = (b - a).to_track_quat("Z", "Y")

    # 挂木横档 x4（背面贴立柱前脸 y = -0.05）
    rail_z = (1.11, 1.33, 1.55, 1.77)
    for i, rz in enumerate(rail_z):
        add_box(f"EmaRack_HangRail_{i}", (1.62, 0.05, 0.06), (0.0, -0.075, rz), "MAT_WOOD_WARM")

    # 顶梁 + 檩条 x2 + 屋面板 x2 + 屋脊盖
    add_box("EmaRack_TopBeam_0", (2.28, 0.24, 0.14), (0.0, 0.0, 1.93), "MAT_WOOD_DARK")
    for i, sy in enumerate((-1.0, 1.0)):
        add_box(f"EmaRack_Purlin_{i}", (2.00, 0.06, 0.06), (0.0, 0.09 * sy, 2.011), "MAT_WOOD_DARK")
        # 屋面板：+Y 侧绕 X 轴 -pitch，-Y 侧 +pitch；板长由 0.38 调整为 0.45 以贴合总宽 0.74
        add_box(
            f"EmaRack_RoofSlab_{i}",
            (2.24, 0.45, 0.05),
            (0.0, 0.160 * sy, 2.059),
            "MAT_ROOF_TILE_DARK",
            rot=(-pitch * sy, 0.0, 0.0),
        )
    add_box("EmaRack_RidgeCap_0", (2.28, 0.10, 0.10), (0.0, 0.0, 2.15), "MAT_ROOF_TILE_DARK")

    # 绘马 x24（4 排 x 6 列）+ 红绳 x24；红绳长 0.065 使下端与绘马顶搭接 7.5 mm
    cols = (-0.65, -0.39, -0.13, 0.13, 0.39, 0.65)
    for r, rz in enumerate(rail_z):
        for c, cx in enumerate(cols):
            idx = r * 6 + c
            ema_mat = "MAT_WOOD_WARM" if (r + c) % 2 == 0 else "MAT_WOOD_AGED"
            add_box(f"EmaRack_Ema_{idx}", (0.115, 0.014, 0.085), (cx, -0.105, rz - 0.0925), ema_mat)
            add_box(
                f"EmaRack_EmaCord_{idx}",
                (0.010, 0.010, 0.065),
                (cx, -0.100, rz - 0.025),
                "MAT_CLOTH_RED",
            )

    apply_rot_scale()
    report_bounds("ema_rack")
    tpl.validate_and_report(max_tris=1500)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "ema_rack.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\ema_rack.blend"),
    )


if __name__ == "__main__":
    build()
