"""Mossy ancient stone stele (stone_stele) for Hakurei Shrine — TASK-QUE-003 subtask A.

Spec: specs/SHRINE_SURROUNDINGS_SPEC_02.md §3.5 (SHRINE_SURROUNDINGS_SPEC_02, MSS-02 砚, v1.0).
Target envelope: 0.86 (X) x 0.50 (Y) x 1.92 (Z) m, min_z == 0.0, front faces -Y.
Tri budget: <= 800. No LIGHT anchor.

Deviation (documented in TASK_LOG.md):
  §3.5 MossBaseB: table centre y = 0.195 with r = 0.06 reaches y = +0.255 (8-gon has a
  vertex on +Y), i.e. 5 mm past the lower base edge (Y envelope 0.505, off-centre +2.5 mm).
  Centre moved to y = 0.190 -> outer edge exactly y = +0.250 (x edge stays 0.430);
  envelope becomes 0.86 x 0.50 x 1.92 centred.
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


def add_cap(name, center, mat):
    """4-gon pyramid: rotate 45 deg about Z, then scale (0.438, 0.212, 1) -> 0.62 x 0.30 base."""
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.0, radius2=0.0, depth=0.18, location=center)
    obj = bpy.context.active_object
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    obj.rotation_euler = (0.0, 0.0, math.radians(45.0))
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (0.438, 0.212, 1.0)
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

    # ORIGINAL: 参道苔藓古石碑为规格表 §3.5 的 C 级原创补全（一设未提石碑）；
    # 碑文为 2 列 × 4 字苔绿方块、无字形，属纯色几何符号。

    # 双层石座
    add_box("Stele_BaseLower_0", (0.86, 0.50, 0.18), (0.0, 0.0, 0.09), "MAT_STONE_DARK")
    add_box("Stele_BaseUpper_0", (0.68, 0.38, 0.14), (0.0, 0.0, 0.25), "MAT_STONE_MOSS")

    # 碑身 + 攒尖石顶
    add_box("Stele_Body_0", (0.52, 0.20, 1.42), (0.0, 0.0, 1.03), "MAT_STONE_LIGHT")
    add_cap("Stele_Cap_0", (0.0, 0.0, 1.83), "MAT_STONE_DARK")

    # 碑面（嵌入碑身 1 cm）+ 碑文方块 ×8（2 列 × 4 字）
    add_box("Stele_Panel_0", (0.34, 0.03, 0.86), (0.0, -0.105, 1.10), "MAT_STONE_DARK")
    glyph = 0
    for z in (1.38, 1.26, 1.14, 1.02):
        for x in (-0.07, 0.07):
            add_box(f"Stele_Glyph_{glyph}", (0.05, 0.008, 0.05), (x, -0.123, z), "MAT_STONE_MOSS")
            glyph += 1

    # 座角青苔 ×2
    # 偏差（见文件头）：表列 MossBaseB 中心 y=0.195 配 r=0.06 会伸到 y=+0.255（Y 向偏 +5 mm），
    # 收到 y=0.190 后外缘正好落在下层石座 y=+0.250 上（x 外缘 0.430 不变）。
    add_cyl("Stele_MossBaseA_0", 8, 0.055, 0.03, (-0.37, -0.195, 0.19), "MAT_STONE_MOSS")
    add_cyl("Stele_MossBaseB_0", 8, 0.06, 0.03, (0.37, 0.190, 0.19), "MAT_STONE_MOSS")

    # 碑身苔斑 ×2
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(
            f"Stele_MossPatch_{i}", (0.10, 0.012, 0.16), (0.205 * sx, -0.104, 0.46), "MAT_STONE_MOSS"
        )

    apply_rot_scale()
    report_bounds("stone_stele")
    tpl.validate_and_report(max_tris=800)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "stone_stele.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\stone_stele.blend"),
    )


if __name__ == "__main__":
    build()
