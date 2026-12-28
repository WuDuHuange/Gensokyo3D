"""Wooden waypost sign (waypost_sign) for Hakurei Shrine — TASK-QUE-003 subtask A.

Spec: specs/SHRINE_SURROUNDINGS_SPEC_02.md §3.2 (SHRINE_SURROUNDINGS_SPEC_02, MSS-02 砚, v1.0).
Target envelope: 1.24 (X) x 0.32 (Y) x 2.28 (Z) m, min_z == 0.0, front faces -Y.
Tri budget: <= 600. No LIGHT anchor.
"""

import math
import sys
from pathlib import Path

import bpy
import bmesh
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


def add_tip_prism(name, x_base, x_tip, z_lo, z_hi, y_half, mat):
    """Triangular prism extruded along Y: base edge in XZ at x_base, apex at x_tip."""
    z_mid = 0.5 * (z_lo + z_hi)
    yc = -0.085
    verts = [
        (x_base, yc - y_half, z_lo),
        (x_base, yc - y_half, z_hi),
        (x_tip, yc - y_half, z_mid),
        (x_base, yc + y_half, z_lo),
        (x_base, yc + y_half, z_hi),
        (x_tip, yc + y_half, z_mid),
    ]
    faces = [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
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

    # ORIGINAL: 山道木质指路牌为规格表 §3.2 的 C 级原创补全（动机 A 级：妖怪兽道连接博丽神社与人间村落）；
    # 牌面无字，上牌箭头指局部 +X（博丽神社）、下牌箭头指局部 -X（人间之里），箭头为纯几何。

    # 石础 + 础上青苔
    add_cyl("Waypost_Footing_0", 8, 0.16, 0.10, (0.0, 0.0, 0.05), "MAT_STONE_DARK")
    add_cyl("Waypost_MossFooting_0", 8, 0.05, 0.025, (-0.08, -0.08, 0.11), "MAT_STONE_MOSS")

    # 立柱（6 边）+ 柱帽（6 边圆锥）
    add_cyl("Waypost_Post_0", 6, 0.075, 2.10, (0.10, 0.0, 1.11), "MAT_WOOD_DARK")
    add_cone("Waypost_PostCap_0", 6, 0.095, 0.0, 0.12, (0.10, 0.0, 2.22), "MAT_WOOD_DARK")

    # 上牌（博丽神社，箭头指 +X）+ 上牌箭头
    add_box("Waypost_BoardShrine_0", (0.92, 0.05, 0.20), (0.0, -0.085, 1.82), "MAT_WOOD_WARM")
    add_tip_prism("Waypost_TipShrine_0", 0.46, 0.62, 1.72, 1.92, 0.025, "MAT_WOOD_WARM")

    # 下牌（人间之里，箭头指 -X）+ 下牌箭头
    add_box("Waypost_BoardVillage_0", (0.92, 0.05, 0.20), (0.0, -0.085, 1.46), "MAT_WOOD_WARM")
    add_tip_prism("Waypost_TipVillage_0", -0.46, -0.62, 1.36, 1.56, 0.025, "MAT_WOOD_WARM")

    # 黑铁钉帽 ×4（轴向沿 Y，嵌入牌面 5 mm）
    for i, (x, z) in enumerate(((0.06, 1.82), (0.14, 1.82), (0.06, 1.46), (0.14, 1.46))):
        add_cyl(
            f"Waypost_Nail_{i}", 6, 0.018, 0.02, (x, -0.115, z), "MAT_METAL_IRON", rot=(math.pi / 2, 0.0, 0.0)
        )

    apply_rot_scale()
    report_bounds("waypost_sign")
    tpl.validate_and_report(max_tris=600)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "waypost_sign.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\waypost_sign.blend"),
    )


if __name__ == "__main__":
    build()
