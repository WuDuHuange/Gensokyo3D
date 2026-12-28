"""Hillside overlook wooden rail standard segment (overlook_rail) — TASK-QUE-003 subtask A.

Spec: specs/SHRINE_SURROUNDINGS_SPEC_02.md §3.6 (SHRINE_SURROUNDINGS_SPEC_02, MSS-02 砚, v1.0).
Target envelope: 2.00 (X) x 0.16 (Y) x 1.11 (Z) m, min_z == 0.0, front faces -Y.
Tri budget: <= 700. No LIGHT anchor. X-tileable: next segment at x += 2.00.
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


def add_brace(name, verts, radius, depth, a, b, mat):
    """Slanted cylinder with axis A -> B via to_track_quat('Z', 'Y')."""
    center = (Vector(a) + Vector(b)) * 0.5
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=center)
    obj = bpy.context.active_object
    direction = (Vector(b) - Vector(a)).normalized()
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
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

    # ORIGINAL: 后山木护栏标准段为规格表 §3.6 的 C 级原创补全（动机 A 级：眺望台「一览幻想乡」）；
    # 不施朱漆（朱漆保留给核心地标），原木 + 交叉斜撑。

    # 柱脚石 ×2 + 立柱 ×2 + 柱帽 ×2（中心 ±0.92，柱脚石外缘正好在 x = ±1.000）
    for i, sx in enumerate((-1.0, 1.0)):
        add_cyl(f"OverlookRail_Footing_{i}", 8, 0.08, 0.08, (0.92 * sx, 0.0, 0.04), "MAT_STONE_DARK")
        add_cyl(f"OverlookRail_Post_{i}", 8, 0.055, 0.96, (0.92 * sx, 0.0, 0.54), "MAT_WOOD_AGED")
        add_cone(
            f"OverlookRail_PostCap_{i}", 4, 0.075, 0.0, 0.09, (0.92 * sx, 0.0, 1.065), "MAT_WOOD_DARK"
        )

    # 上横栏 / 中横栏（沿 X，长 2.00，端面 x = ±1.000，穿入两根立柱）
    add_cyl(
        "OverlookRail_TopRail_0", 8, 0.045, 2.00, (0.0, 0.0, 0.84), "MAT_WOOD_WARM", rot=(0.0, math.pi / 2, 0.0)
    )
    add_cyl(
        "OverlookRail_MidRail_0", 8, 0.04, 2.00, (0.0, 0.0, 0.46), "MAT_WOOD_WARM", rot=(0.0, math.pi / 2, 0.0)
    )

    # 交叉斜撑 ×2（6 边圆柱，长 1.969，轴 A -> B）
    add_brace(
        "OverlookRail_BraceA_0", 6, 0.03, 1.969, (-0.92, 0.0, 0.10), (0.92, 0.0, 0.80), "MAT_WOOD_WARM"
    )
    add_brace(
        "OverlookRail_BraceB_0", 6, 0.03, 1.969, (0.92, 0.0, 0.10), (-0.92, 0.0, 0.80), "MAT_WOOD_WARM"
    )

    apply_rot_scale()
    report_bounds("overlook_rail")
    tpl.validate_and_report(max_tris=700)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "overlook_rail.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\overlook_rail.blend"),
    )


if __name__ == "__main__":
    build()
