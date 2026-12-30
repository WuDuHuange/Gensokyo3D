"""Izakaya banner & lantern rack (izakaya_lantern_rack) for Human Village — TASK-QUE-004 subtask A.

Spec: specs/VILLAGE_STREET_SPEC_01.md §3.7 (VILLAGE_STREET_SPEC_01, MSS-02 砚, v1.0).
Target envelope: 2.720 (X) x 0.787 (Y) x 2.490 (Z) m, min_z == 0.0, plaque/lantern/sugidama side faces -Y.
Tri budget: <= 1000. One LIGHT anchor: LIGHT_IZAKAYA @ (0, 0.117, 1.900) (post/beam centreline y = +0.117).
Sugidama uses MAT_STONE_MOSS (approved colour substitute, spec §1.4 ruling 1).

# ORIGINAL: 居酒屋酒旗与灯笼架为规格表 §3.7 的 C 级原创补全，动机锚点为 A 级「居酒屋夜间营业」业态（不使用专有名）。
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

    Y0 = 0.117  # 柱梁中心线（居中后最终坐标）

    # ---------------- 石础 ×2 + 立柱 ×2 + 顶梁 ----------------
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"Izakaya_Base_{i}", (0.22, 0.22, 0.10), (0.980 * sx, Y0, 0.050), "MAT_STONE_DARK")
        add_box(f"Izakaya_Post_{i}", (0.10, 0.10, 2.20), (0.980 * sx, Y0, 1.200), "MAT_WOOD_DARK")
    add_box("Izakaya_TopBeam", (2.60, 0.14, 0.12), (0.0, Y0, 2.360), "MAT_WOOD_DARK")

    # ---------------- 黑瓦双坡小檐 + 屋脊（前坡 +0.38，后坡 -0.38） ----------------
    add_box(
        "Izakaya_RoofSlopeBack", (2.70, 0.30, 0.04), (0.0, Y0 + 0.130, 2.380), "MAT_ROOF_TILE_DARK", rot=(-0.38, 0.0, 0.0)
    )
    add_box(
        "Izakaya_RoofSlopeFront", (2.70, 0.30, 0.04), (0.0, Y0 - 0.130, 2.380), "MAT_ROOF_TILE_DARK", rot=(0.38, 0.0, 0.0)
    )
    add_box("Izakaya_RoofRidge", (2.72, 0.10, 0.07), (0.0, Y0, 2.455), "MAT_ROOF_TILE_DARK")

    # ---------------- 中横撑 + 斜撑 ×2 ----------------
    add_box("Izakaya_TieBeam", (2.10, 0.08, 0.08), (0.0, Y0, 1.300), "MAT_WOOD_WARM")
    add_box("Izakaya_BraceL", (0.06, 0.06, 0.42), (-0.790, Y0, 2.150), "MAT_WOOD_AGED", rot=(0.0, 0.751, 0.0))
    add_box("Izakaya_BraceR", (0.06, 0.06, 0.42), (0.790, Y0, 2.150), "MAT_WOOD_AGED", rot=(0.0, -0.751, 0.0))

    # ---------------- 檐下 3 盏纸灯笼（绳 + 铁盖 + 灯体 + 底盘），x = -0.55 / 0 / +0.55 ----------------
    for i, lx in enumerate((-0.550, 0.0, 0.550)):
        add_cyl(f"Izakaya_LanternCord_{i}", 6, 0.012, 0.140, (lx, Y0, 2.230), "MAT_ROPE_STRAW")
        add_cone(f"Izakaya_LanternTop_{i}", 8, 0.110, 0.070, 0.060, (lx, Y0, 2.130), "MAT_METAL_IRON")
        add_cyl(f"Izakaya_LanternBody_{i}", 10, 0.150, 0.400, (lx, Y0, 1.900), "MAT_LANTERN_PAPER")
        add_cone(f"Izakaya_LanternBot_{i}", 8, 0.070, 0.100, 0.050, (lx, Y0, 1.675), "MAT_METAL_IRON")

    # ---------------- 右端酒旗（红底 + 白带 + 白纹章 + 下杆） ----------------
    add_box("Izakaya_Banner", (0.36, 0.02, 1.10), (1.120, Y0, 1.780), "MAT_CLOTH_RED")
    add_box("Izakaya_BannerBand", (0.37, 0.026, 0.14), (1.120, Y0, 2.020), "MAT_CLOTH_WHITE")
    add_box("Izakaya_BannerCrest", (0.16, 0.026, 0.16), (1.120, Y0, 1.620), "MAT_CLOTH_WHITE")
    add_box("Izakaya_BannerRodBottom", (0.40, 0.04, 0.04), (1.120, Y0, 1.210), "MAT_WOOD_WARM")

    # ---------------- 左柱杉玉：木托 + 绳 + 苔绿球（MAT_STONE_MOSS 代用） ----------------
    add_box("Izakaya_SugidamaBracket", (0.04, 0.30, 0.04), (-0.980, Y0 - 0.160, 1.820), "MAT_WOOD_WARM")
    add_cyl("Izakaya_SugidamaCord", 6, 0.012, 0.180, (-0.980, Y0 - 0.290, 1.720), "MAT_ROPE_STRAW")
    add_ellipsoid("Izakaya_Sugidama", 8, 4, (0.220, 0.220, 0.210), (-0.980, Y0 - 0.290, 1.420), "MAT_STONE_MOSS")

    # ---------------- 牌匾：框 + 面（顶梁前脸 -Y 侧） ----------------
    add_box("Izakaya_PlaqueFrame", (0.64, 0.03, 0.24), (0.0, Y0 - 0.075, 2.330), "MAT_WOOD_DARK")
    add_box("Izakaya_PlaqueFace", (0.56, 0.04, 0.18), (0.0, Y0 - 0.090, 2.330), "MAT_WOOD_WARM")

    delta = recentre()
    apply_rot_scale()

    # LIGHT 锚点：中间灯笼体中心（随平移修正，应仍为 (0, 0.117, 1.900)）
    ax, ay, az = 0.0 + delta.x, Y0 + delta.y, 1.900 + delta.z
    tpl.add_light_anchor("LIGHT_IZAKAYA", (ax, ay, az))
    print(f"[LIGHT] LIGHT_IZAKAYA @ ({ax:.4f}, {ay:.4f}, {az:.4f})")

    print(f"[RECENTRE] dx={delta.x:+.5f} dy={delta.y:+.5f} dz={delta.z:+.5f}")
    report_bounds("izakaya_lantern_rack")
    tpl.validate_and_report(max_tris=1000)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "izakaya_lantern_rack.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\human-village\izakaya_lantern_rack.blend"),
    )


if __name__ == "__main__":
    build()
