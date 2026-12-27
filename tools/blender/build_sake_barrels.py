"""Offering sake barrels (sake_barrels) for Hakurei Shrine — TASK-QUE-001 subtask B.

Spec: specs/SHRINE_PROPS_SPEC_01.md §3.6 (SHRINE_PROPS_SPEC_01, MSS-02 砚, v1.0).
Target envelope: 1.56 (X) x 0.56 (Y) x 1.52 (Z) m, min_z == 0.0, front faces -Y.
Tri budget: <= 1500 (1272 used — no bevels, no extra segments). No night anchor.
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


def add_cyl(name, radius, depth, center, mat, verts=12, rot=(0.0, 0.0, 0.0)):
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

    # ORIGINAL: 供奉酒樽叠放为规格表 §3.6 的原创补全（动机锚点：一设「神社是主要宴会场所」）。
    # 6 桶 3-2-1 金字塔；桶身 / 草绳箍 / 桶盖均为 12 边圆柱，默认顶点朝向使前脸顶点位于 y = -r。

    # 垫木 x3 + 底板条 x3
    for i, x in enumerate((-0.60, 0.0, 0.60)):
        add_box(f"SakeBarrels_Skid_{i}", (0.10, 0.56, 0.10), (x, 0.0, 0.05), "MAT_WOOD_DARK")
    for i, y in enumerate((-0.21, 0.0, 0.21)):
        add_box(f"SakeBarrels_DeckSlat_{i}", (1.56, 0.14, 0.04), (0.0, y, 0.12), "MAT_WOOD_AGED")

    # 酒樽 3-2-1：底层 3（桶底 z 0.14）、中层 2（0.60）、顶层 1（1.06）
    rows = (
        ((-0.48, 0.0, 0.48), 0.14),
        ((-0.24, 0.24), 0.60),
        ((0.0,), 1.06),
    )
    idx = 0
    for xs, z_bottom in rows:
        for cx in xs:
            add_cyl(
                f"SakeBarrels_Barrel_{idx}",
                0.24,
                0.46,
                (cx, 0.0, z_bottom + 0.23),
                "MAT_WOOD_WARM",
                verts=12,
            )
            # 桶盖：与桶顶齐平内嵌（+0.44 ~ +0.46），上层桶可直接落座
            add_cyl(
                f"SakeBarrels_Lid_{idx}",
                0.21,
                0.02,
                (cx, 0.0, z_bottom + 0.45),
                "MAT_WOOD_AGED",
                verts=12,
            )
            # 草绳箍 x2：相对桶底 +0.06~0.11 与 +0.35~0.40
            add_cyl(
                f"SakeBarrels_HoopLow_{idx}",
                0.252,
                0.05,
                (cx, 0.0, z_bottom + 0.085),
                "MAT_ROPE_STRAW",
                verts=12,
            )
            add_cyl(
                f"SakeBarrels_HoopHigh_{idx}",
                0.252,
                0.05,
                (cx, 0.0, z_bottom + 0.375),
                "MAT_ROPE_STRAW",
                verts=12,
            )
            # 白纸酒标：背面贴桶身前脸 y = -0.24，两道箍之间
            add_box(
                f"SakeBarrels_Label_{idx}",
                (0.22, 0.008, 0.20),
                (cx, -0.244, z_bottom + 0.23),
                "MAT_CLOTH_WHITE",
            )
            # 朱印：贴酒标右上角，嵌入酒标 1 mm
            add_box(
                f"SakeBarrels_Seal_{idx}",
                (0.05, 0.004, 0.05),
                (cx + 0.07, -0.249, z_bottom + 0.28),
                "MAT_CLOTH_RED",
            )
            idx += 1

    apply_rot_scale()
    report_bounds("sake_barrels")
    tpl.validate_and_report(max_tris=1500)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "sake_barrels.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\sake_barrels.blend"),
    )


if __name__ == "__main__":
    build()
