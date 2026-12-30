"""Two-wheel wooden hand cart (wooden_cart) for Human Village — TASK-QUE-004 subtask A.

Spec: specs/VILLAGE_STREET_SPEC_01.md §3.3 (VILLAGE_STREET_SPEC_01, MSS-02 砚, v1.0).
Target envelope: 1.240 (X) x 2.270 (Y) x 1.530 (Z) m, min_z == 0.0, shafts (handles) face -Y.
Tri budget: <= 1400. No LIGHT anchor.

# ORIGINAL: 木质手推货车为规格表 §3.3 的 C 级原创补全（江户町家物流通用器形，作 E191.5 门前「进货中」叙事）。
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


def add_ellipsoid(name, segments, rings, radii, center, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1.0, location=center)
    obj = bpy.context.active_object
    obj.scale = radii
    return _register(obj, name, mat)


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

    AXIS_X = (0.0, math.pi / 2.0, 0.0)

    # ---------------- 双大轮（12 边木轮 + 铁箍 + 铁毂）+ 通轴 ----------------
    for i, sx in enumerate((-1.0, 1.0)):
        add_cyl(f"Cart_Wheel_{i}", 12, 0.420, 0.080, (0.560 * sx, 0.415, 0.440), "MAT_WOOD_DARK", rot=AXIS_X)
        add_cyl(f"Cart_Tyre_{i}", 12, 0.440, 0.060, (0.560 * sx, 0.415, 0.440), "MAT_METAL_IRON", rot=AXIS_X)
        add_cyl(f"Cart_Hub_{i}", 6, 0.090, 0.120, (0.560 * sx, 0.415, 0.440), "MAT_METAL_IRON", rot=AXIS_X)
    add_cyl("Cart_Axle", 6, 0.045, 1.240, (0.0, 0.415, 0.440), "MAT_METAL_IRON", rot=AXIS_X)

    # ---------------- 车厢：底板 + 两侧栏板 ----------------
    add_box("Cart_Bed", (0.86, 1.60, 0.06), (0.0, 0.265, 0.800), "MAT_WOOD_AGED")
    add_box("Cart_SideRail_0", (0.07, 1.72, 0.12), (-0.430, 0.275, 0.880), "MAT_WOOD_DARK")
    add_box("Cart_SideRail_1", (0.07, 1.72, 0.12), (0.430, 0.275, 0.880), "MAT_WOOD_DARK")

    # ---------------- 车辕 ×2 + 握把 ×2 ----------------
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"Cart_Handle_{i}", (0.06, 0.86, 0.07), (0.320 * sx, -0.705, 0.820), "MAT_WOOD_WARM")
        add_box(f"Cart_HandleGrip_{i}", (0.09, 0.16, 0.09), (0.320 * sx, -1.055, 0.820), "MAT_WOOD_AGED")

    # ---------------- 四支腿（后 2 + 前 2） ----------------
    legs = [(-0.380, 0.935), (0.380, 0.935), (-0.320, -0.385), (0.320, -0.385)]
    for i, (lx, ly) in enumerate(legs):
        add_box(f"Cart_Leg_{i}", (0.07, 0.07, 0.78), (lx, ly, 0.390), "MAT_WOOD_DARK")

    # ---------------- 货物：木箱 A（草袋压顶）+ 木箱 B（白布苫盖垂边） ----------------
    add_box("Cart_CrateA", (0.52, 0.46, 0.34), (-0.140, 0.515, 1.000), "MAT_WOOD_WARM")
    add_box("Cart_CrateABand", (0.54, 0.48, 0.04), (-0.140, 0.515, 1.100), "MAT_WOOD_DARK")
    add_box("Cart_CrateB", (0.44, 0.40, 0.30), (0.160, -0.005, 0.980), "MAT_WOOD_AGED")
    add_box("Cart_CrateBBand", (0.46, 0.42, 0.04), (0.160, -0.005, 1.060), "MAT_WOOD_DARK")

    # 草袋：8 段 × 4 环椭圆球（半径 0.240 / 0.220 / 0.180），坐箱 A 顶 1.17
    add_ellipsoid("Cart_StrawBag", 8, 4, (0.240, 0.220, 0.180), (-0.140, 0.515, 1.350), "MAT_ROPE_STRAW")

    # 苫布 + 前垂片
    add_box("Cart_ClothTarp", (0.50, 0.46, 0.03), (0.160, -0.005, 1.145), "MAT_CLOTH_WHITE")
    add_box("Cart_ClothFlap", (0.50, 0.03, 0.22), (0.160, -0.250, 1.040), "MAT_CLOTH_WHITE")

    delta = recentre()
    apply_rot_scale()
    print(f"[RECENTRE] dx={delta.x:+.5f} dy={delta.y:+.5f} dz={delta.z:+.5f}")
    report_bounds("wooden_cart")
    tpl.validate_and_report(max_tris=1400)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "wooden_cart.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\human-village\wooden_cart.blend"),
    )


if __name__ == "__main__":
    build()
