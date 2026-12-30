"""Vegetable & fruit crate stack (market_crates) for Human Village — TASK-QUE-004 subtask A.

Spec: specs/VILLAGE_STREET_SPEC_01.md §3.8 (VILLAGE_STREET_SPEC_01, MSS-02 砚, v1.0).
Target envelope: 1.124 (X) x 0.977 (Y) x 0.467 (Z) m, min_z == 0.0.
Tri budget: <= 900. No LIGHT anchor. No random: all coordinates hard-coded.

# ORIGINAL: 蔬菜水果木箱堆为规格表 §3.8 的 C 级原创补全（市井摊贩通用外摆；白萝卜/青菜/红果三色为原创配色）。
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


def add_sphere(name, segments, rings, radius, center, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius, location=center)
    return _register(bpy.context.active_object, name, mat)


def world_bounds():
    bpy.context.view_layer.update()
    xs, ys, zs, mats = [], [], [], set()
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
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs), mats


def recentre():
    minx, maxx, miny, maxy, minz, maxz, _ = world_bounds()
    delta = Vector((-(minx + maxx) / 2.0, -(miny + maxy) / 2.0, -minz))
    for obj in bpy.context.scene.objects:
        obj.location = obj.location + delta
    bpy.context.view_layer.update()
    return delta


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
    minx, maxx, miny, maxy, minz, maxz, mats = world_bounds()
    print(
        f"[BBOX] {label}: X[{minx:.3f},{maxx:.3f}] Y[{miny:.3f},{maxy:.3f}] Z[{minz:.3f},{maxz:.3f}] "
        f"-> L={maxx - minx:.3f} W={maxy - miny:.3f} H={maxz - minz:.3f}"
    )
    print(f"[MATS] {label}: {', '.join(sorted(mats))}")


def build() -> None:
    tpl.reset_scene()

    YAW_C = 0.12
    YAW_D = -0.28

    # ---------------- 箱 A（不转，落地） ----------------
    add_box("CrateA_Bottom", (0.50, 0.40, 0.03), (-0.288, 0.258, 0.015), "MAT_WOOD_AGED")
    add_box("CrateA_WallF", (0.54, 0.035, 0.19), (-0.288, 0.055, 0.125), "MAT_WOOD_WARM")
    add_box("CrateA_WallB", (0.54, 0.035, 0.19), (-0.288, 0.460, 0.125), "MAT_WOOD_WARM")
    add_box("CrateA_WallL", (0.035, 0.37, 0.19), (-0.540, 0.258, 0.125), "MAT_WOOD_WARM")
    add_box("CrateA_WallR", (0.035, 0.37, 0.19), (-0.035, 0.258, 0.125), "MAT_WOOD_WARM")

    # ---------------- 箱 B（不转，落地，装青菜） ----------------
    add_box("CrateB_Bottom", (0.50, 0.40, 0.03), (0.292, 0.258, 0.015), "MAT_WOOD_WARM")
    add_box("CrateB_WallF", (0.54, 0.035, 0.19), (0.292, 0.055, 0.125), "MAT_WOOD_AGED")
    add_box("CrateB_WallB", (0.54, 0.035, 0.19), (0.292, 0.460, 0.125), "MAT_WOOD_AGED")
    add_box("CrateB_WallL", (0.035, 0.37, 0.19), (0.040, 0.258, 0.125), "MAT_WOOD_AGED")
    add_box("CrateB_WallR", (0.035, 0.37, 0.19), (0.545, 0.258, 0.125), "MAT_WOOD_AGED")

    # ---------------- 箱 C（叠在 A 上，绕 Z +0.12） ----------------
    rot_c = (0.0, 0.0, YAW_C)
    add_box("CrateC_Bottom", (0.50, 0.40, 0.03), (-0.268, 0.238, 0.235), "MAT_WOOD_AGED", rot=rot_c)
    add_box("CrateC_WallF", (0.54, 0.035, 0.19), (-0.244, 0.037, 0.345), "MAT_WOOD_WARM", rot=rot_c)
    add_box("CrateC_WallB", (0.54, 0.035, 0.19), (-0.292, 0.439, 0.345), "MAT_WOOD_WARM", rot=rot_c)
    add_box("CrateC_WallL", (0.035, 0.37, 0.19), (-0.518, 0.207, 0.345), "MAT_WOOD_WARM", rot=rot_c)
    add_box("CrateC_WallR", (0.035, 0.37, 0.19), (-0.017, 0.268, 0.345), "MAT_WOOD_WARM", rot=rot_c)

    # ---------------- 箱 D（落地，绕 Z -0.28，装红果） ----------------
    rot_d = (0.0, 0.0, YAW_D)
    add_box("CrateD_Bottom", (0.50, 0.40, 0.03), (0.202, -0.202, 0.015), "MAT_WOOD_WARM", rot=rot_d)
    add_box("CrateD_WallF", (0.54, 0.035, 0.19), (0.146, -0.397, 0.125), "MAT_WOOD_AGED", rot=rot_d)
    add_box("CrateD_WallB", (0.54, 0.035, 0.19), (0.258, -0.008, 0.125), "MAT_WOOD_AGED", rot=rot_d)
    add_box("CrateD_WallL", (0.035, 0.37, 0.19), (-0.040, -0.133, 0.125), "MAT_WOOD_AGED", rot=rot_d)
    add_box("CrateD_WallR", (0.035, 0.37, 0.19), (0.445, -0.272, 0.125), "MAT_WOOD_AGED", rot=rot_d)

    # ---------------- 箱 B 内青菜：锥台菜堆 + 4 簇菜叶 ----------------
    add_cone("Crate_GreensHeap", 4, 0.200, 0.050, 0.380, (0.292, 0.258, 0.220), "MAT_LEAF_GREEN")
    for i, (tx, ty) in enumerate(((0.142, 0.178), (0.422, 0.178), (0.162, 0.348), (0.402, 0.338))):
        add_cone(f"Crate_GreensTuft_{i}", 4, 0.075, 0.0, 0.260, (tx, ty, 0.160), "MAT_LEAF_GREEN")

    # ---------------- 箱 C 内：稻草垫 + 5 根白萝卜（轴沿 Y，粗端朝 -Y 接叶） ----------------
    add_box("Crate_StrawPad", (0.44, 0.34, 0.03), (-0.268, 0.238, 0.265), "MAT_ROPE_STRAW", rot=rot_c)

    ROT_Y_AXIS = (math.pi / 2.0, 0.0, 0.0)  # 圆柱/圆台轴向由 +Z 转到 -Y（局部 -Z 端落在 +Y，局部 +Z 端落在 -Y）
    # 下层 3 根（中心 z 0.330）：粗端 r0.050 朝 -Y（前端），细端 r0.035 朝 +Y
    for i, dx in enumerate((-0.358, -0.268, -0.178)):
        add_cone(f"Crate_Daikon_{i}", 6, 0.035, 0.050, 0.300, (dx, 0.198, 0.330), "MAT_CLOTH_WHITE", rot=ROT_Y_AXIS)
        add_cone(f"Crate_DaikonLeaf_{i}", 4, 0.050, 0.0, 0.120, (dx, 0.018, 0.330), "MAT_LEAF_GREEN", rot=ROT_Y_AXIS)
    # 上层 2 根（中心 z 0.417）
    for i, dx in enumerate((-0.323, -0.213)):
        add_cone(f"Crate_DaikonTop_{i}", 6, 0.035, 0.050, 0.300, (dx, 0.198, 0.417), "MAT_CLOTH_WHITE", rot=ROT_Y_AXIS)
        add_cone(f"Crate_DaikonLeafTop_{i}", 4, 0.050, 0.0, 0.120, (dx, 0.018, 0.417), "MAT_LEAF_GREEN", rot=ROT_Y_AXIS)

    # ---------------- 箱 D 内：7 颗红果（6 段 × 3 环 UV 球 r0.055，3 层堆叠） ----------------
    fruits = [
        (0.082, -0.302, 0.085),
        (0.202, -0.322, 0.085),
        (0.312, -0.262, 0.085),
        (0.142, -0.182, 0.085),
        (0.142, -0.272, 0.163),
        (0.262, -0.242, 0.163),
        (0.202, -0.262, 0.241),
    ]
    for i, c in enumerate(fruits):
        add_sphere(f"Crate_Fruit_{i}", 6, 3, 0.055, c, "MAT_CLOTH_RED")

    delta = recentre()
    apply_rot_scale()
    print(f"[RECENTRE] dx={delta.x:+.5f} dy={delta.y:+.5f} dz={delta.z:+.5f}")
    report_bounds("market_crates")
    tpl.validate_and_report(max_tris=900)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "market_crates.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\human-village\market_crates.blend"),
    )


if __name__ == "__main__":
    build()
