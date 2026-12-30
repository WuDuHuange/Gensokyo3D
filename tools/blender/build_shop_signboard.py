"""A-frame shop signboard (shop_signboard) for Human Village street — TASK-QUE-004 subtask A.

Spec: specs/VILLAGE_STREET_SPEC_01.md §3.5 (VILLAGE_STREET_SPEC_01, MSS-02 砚, v1.0).
Target envelope: 0.780 (X) x 0.770 (Y) x 1.135 (Z) m, min_z == 0.0, front (panel side) faces -Y.
Tri budget: <= 500. No LIGHT anchor, no text / no texture.

# ORIGINAL: 和风立式店招木牌（A 字看板）为规格表 §3.5 的 C 级原创补全（江户商铺通用形制）；
# 6 个店名只进 UI 文案，不写进 GLB（零贴图色板约束）。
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

    TILT = 0.32
    ROOF = 0.42

    # 人字木板 ×2（前板面板侧朝 -Y）
    add_box("Sign_BoardFront", (0.64, 0.05, 1.02), (0.0, -0.165, 0.500), "MAT_WOOD_AGED", rot=(-TILT, 0.0, 0.0))
    add_box("Sign_BoardBack", (0.64, 0.05, 1.02), (0.0, 0.165, 0.500), "MAT_WOOD_AGED", rot=(TILT, 0.0, 0.0))

    # 正面上部浅色面板 + 深色横额条（随前板同倾角）
    add_box("Sign_FaceFront", (0.50, 0.025, 0.70), (0.0, -0.201, 0.512), "MAT_WOOD_WARM", rot=(-TILT, 0.0, 0.0))
    add_box("Sign_Header", (0.50, 0.03, 0.12), (0.0, -0.106, 0.796), "MAT_WOOD_DARK", rot=(-TILT, 0.0, 0.0))

    # 前后落地脚条
    add_box("Sign_FootFront", (0.68, 0.08, 0.05), (0.0, -0.345, 0.025), "MAT_WOOD_DARK")
    add_box("Sign_FootBack", (0.68, 0.08, 0.05), (0.0, 0.345, 0.025), "MAT_WOOD_DARK")

    # 顶板 + 铁铰链
    add_box("Sign_TopPlate", (0.60, 0.16, 0.03), (0.0, 0.0, 1.070), "MAT_WOOD_DARK")
    add_box("Sign_Hinge", (0.68, 0.11, 0.07), (0.0, 0.0, 1.020), "MAT_METAL_IRON")

    # 黑瓦小双坡顶（带脊）：前坡 +0.42、后坡 -0.42
    add_box(
        "Sign_RoofSlopeFront", (0.76, 0.26, 0.035), (0.0, -0.115, 1.055), "MAT_ROOF_TILE_DARK", rot=(ROOF, 0.0, 0.0)
    )
    add_box(
        "Sign_RoofSlopeBack", (0.76, 0.26, 0.035), (0.0, 0.115, 1.055), "MAT_ROOF_TILE_DARK", rot=(-ROOF, 0.0, 0.0)
    )
    add_box("Sign_RoofRidge", (0.78, 0.06, 0.05), (0.0, 0.0, 1.110), "MAT_ROOF_TILE_DARK")

    delta = recentre()
    apply_rot_scale()
    print(f"[RECENTRE] dx={delta.x:+.5f} dy={delta.y:+.5f} dz={delta.z:+.5f}")
    report_bounds("shop_signboard")
    tpl.validate_and_report(max_tris=500)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "shop_signboard.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\human-village\shop_signboard.blend"),
    )


if __name__ == "__main__":
    build()
