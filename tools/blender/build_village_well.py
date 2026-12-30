"""Ancient stone well with timber frame (village_well) for Human Village — TASK-QUE-004 subtask A.

Spec: specs/VILLAGE_STREET_SPEC_01.md §3.2 (VILLAGE_STREET_SPEC_01, MSS-02 砚, v1.0).
Target envelope: 2.120 (X) x 1.900 (Y) x 2.235 (Z) m, min_z == 0.0, bucket side faces -Y.
Tri budget: <= 1500. No LIGHT anchor. No real well hole (dark disc only).

# ORIGINAL: 古石水井与木质井架为规格表 §3.2 的 C 级原创补全（村落公共水井通用设施，原文未点名井位）。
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

    # ---------------- 方石台 + 八角井圈 + 压顶 + 深色井口 ----------------
    add_box("Well_Plinth", (1.90, 1.90, 0.08), (0.0, 0.0, 0.040), "MAT_STONE_LIGHT")
    add_cone("Well_Curb", 8, 0.860, 0.800, 0.540, (0.0, 0.0, 0.350), "MAT_STONE_DARK")
    add_cone("Well_CurbTop", 8, 0.900, 0.880, 0.080, (0.0, 0.0, 0.660), "MAT_STONE_LIGHT")
    add_cyl("Well_Mouth", 8, 0.600, 0.012, (0.0, 0.0, 0.706), "MAT_STONE_DARK")

    # ---------------- 井架：双柱 + 顶梁 + 中横撑 + 斜撑 ×2 ----------------
    add_box("Well_Post_0", (0.12, 0.12, 1.92), (-0.820, 0.0, 1.040), "MAT_WOOD_DARK")
    add_box("Well_Post_1", (0.12, 0.12, 1.92), (0.820, 0.0, 1.040), "MAT_WOOD_DARK")
    add_box("Well_TopBeam", (1.90, 0.11, 0.12), (0.0, 0.0, 2.060), "MAT_WOOD_AGED")
    add_box("Well_TieBeam", (1.76, 0.07, 0.08), (0.0, 0.0, 1.600), "MAT_WOOD_AGED")
    add_box("Well_BraceL", (0.06, 0.06, 0.32), (-0.660, 0.0, 1.865), "MAT_WOOD_AGED", rot=(0.0, 0.675, 0.0))
    add_box("Well_BraceR", (0.06, 0.06, 0.32), (0.660, 0.0, 1.865), "MAT_WOOD_AGED", rot=(0.0, -0.675, 0.0))

    # ---------------- 铁吊架 + 滑轮轴 + 木滑轮 ----------------
    add_box("Well_AxleHangerL", (0.04, 0.06, 0.18), (-0.115, 0.0, 1.930), "MAT_METAL_IRON")
    add_box("Well_AxleHangerR", (0.04, 0.06, 0.18), (0.115, 0.0, 1.930), "MAT_METAL_IRON")
    add_cyl("Well_Axle", 6, 0.035, 0.260, (0.0, 0.0, 1.880), "MAT_METAL_IRON", rot=AXIS_X)
    add_cyl("Well_PulleyWheel", 10, 0.240, 0.070, (0.0, 0.0, 1.880), "MAT_WOOD_WARM", rot=AXIS_X)

    # ---------------- 井绳 + 吊桶 + 双箍 + 桶梁 ----------------
    add_cyl("Well_Rope", 6, 0.022, 0.620, (0.0, -0.240, 1.570), "MAT_ROPE_STRAW")
    add_cone("Well_Bucket", 8, 0.130, 0.160, 0.280, (0.0, -0.240, 1.120), "MAT_WOOD_WARM")
    add_cyl("Well_BucketHoopLow", 8, 0.145, 0.030, (0.0, -0.240, 1.040), "MAT_METAL_IRON")
    add_cyl("Well_BucketHoopHigh", 8, 0.162, 0.030, (0.0, -0.240, 1.190), "MAT_METAL_IRON")
    add_box("Well_BucketHandle", (0.32, 0.03, 0.03), (0.0, -0.240, 1.275), "MAT_ROPE_STRAW")

    # ---------------- 黑瓦双坡小檐 + 屋脊（前坡 +0.42 落向 -Y，后坡 -0.42 落向 +Y） ----------------
    add_box("Well_RoofSlopeBack", (2.06, 0.79, 0.06), (0.0, 0.330, 1.9925), "MAT_ROOF_TILE_DARK", rot=(-0.42, 0.0, 0.0))
    add_box("Well_RoofSlopeFront", (2.06, 0.79, 0.06), (0.0, -0.330, 1.9925), "MAT_ROOF_TILE_DARK", rot=(0.42, 0.0, 0.0))
    add_box("Well_RoofRidge", (2.12, 0.14, 0.10), (0.0, 0.0, 2.185), "MAT_ROOF_TILE_DARK")

    # ---------------- 台面东南角空桶 + 桶箍 ----------------
    add_cone("Well_Bucket2", 8, 0.110, 0.135, 0.260, (0.740, -0.740, 0.210), "MAT_WOOD_WARM")
    add_cyl("Well_Bucket2Hoop", 8, 0.140, 0.030, (0.740, -0.740, 0.290), "MAT_METAL_IRON")

    delta = recentre()
    apply_rot_scale()
    print(f"[RECENTRE] dx={delta.x:+.5f} dy={delta.y:+.5f} dz={delta.z:+.5f}")
    report_bounds("village_well")
    tpl.validate_and_report(max_tris=1500)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "village_well.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\human-village\village_well.blend"),
    )


if __name__ == "__main__":
    build()
