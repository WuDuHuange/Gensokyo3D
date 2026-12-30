"""Street-side washi paper andon lamp post (street_andon) for Human Village — TASK-QUE-004 subtask A.

Spec: specs/VILLAGE_STREET_SPEC_01.md §3.4 (VILLAGE_STREET_SPEC_01, MSS-02 砚, v1.0).
Target envelope: 0.481 (X) x 0.481 (Y) x 2.300 (Z) m, min_z == 0.0 (four identical faces).
Tri budget: <= 600. One LIGHT anchor: LIGHT_ANDON @ (0, 0, 1.340).

# ORIGINAL: 街角和风立式纸灯柱为规格表 §3.4 的 C 级原创补全（町家街道夜间照明通用形制）。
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

    # 石座两级
    add_box("Andon_Base", (0.46, 0.46, 0.10), (0.0, 0.0, 0.050), "MAT_STONE_DARK")
    add_box("Andon_BaseTop", (0.38, 0.38, 0.05), (0.0, 0.0, 0.125), "MAT_STONE_LIGHT")

    # 四角木柱
    idx = 0
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_box(f"Andon_Post_{idx}", (0.045, 0.045, 1.87), (0.150 * sx, 0.150 * sy, 1.085), "MAT_WOOD_DARK")
            idx += 1

    # 和纸灯箱（夜间自发光）
    add_box("Andon_Paper", (0.27, 0.27, 0.76), (0.0, 0.0, 1.340), "MAT_LANTERN_PAPER")

    # 上下两圈横档（X 向 2 根 + Y 向 2 根）
    for lvl, z in (("Bot", 0.960), ("Top", 1.720)):
        for i, sy in enumerate((-1.0, 1.0)):
            add_box(f"Andon_RailX_{lvl}_{i}", (0.36, 0.035, 0.035), (0.0, 0.150 * sy, z), "MAT_WOOD_DARK")
        for i, sx in enumerate((-1.0, 1.0)):
            add_box(f"Andon_RailY_{lvl}_{i}", (0.035, 0.36, 0.035), (0.150 * sx, 0.0, z), "MAT_WOOD_DARK")

    # 四面竖格栅 ×8（Y 面 4 根 + X 面 4 根）
    k = 0
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_box(
                f"Andon_LatticeY{k}", (0.025, 0.025, 0.74), (0.060 * sx, 0.155 * sy, 1.340), "MAT_WOOD_DARK"
            )
            k += 1
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_box(
                f"Andon_LatticeX{k}", (0.025, 0.025, 0.74), (0.155 * sx, 0.060 * sy, 1.340), "MAT_WOOD_DARK"
            )
            k += 1

    # 顶板 + 4 边宝形顶（绕 Z 45° 后底边轴对齐，半边长 0.34/√2 = 0.240）+ 黄铜宝珠顶
    add_box("Andon_CapPlate", (0.40, 0.40, 0.04), (0.0, 0.0, 2.040), "MAT_WOOD_DARK")
    add_cone(
        "Andon_CapRoof", 4, 0.340, 0.030, 0.180, (0.0, 0.0, 2.150), "MAT_ROOF_TILE_DARK", rot=(0.0, 0.0, math.pi * 0.25)
    )
    add_cone("Andon_Finial", 6, 0.040, 0.020, 0.060, (0.0, 0.0, 2.270), "MAT_METAL_BRASS")

    delta = recentre()
    apply_rot_scale()

    # LIGHT 锚点：和纸体中心
    ax, ay, az = 0.0 + delta.x, 0.0 + delta.y, 1.340 + delta.z
    tpl.add_light_anchor("LIGHT_ANDON", (ax, ay, az))
    print(f"[LIGHT] LIGHT_ANDON @ ({ax:.4f}, {ay:.4f}, {az:.4f})")

    print(f"[RECENTRE] dx={delta.x:+.5f} dy={delta.y:+.5f} dz={delta.z:+.5f}")
    report_bounds("street_andon")
    tpl.validate_and_report(max_tris=600)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "street_andon.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\human-village\street_andon.blend"),
    )


if __name__ == "__main__":
    build()
