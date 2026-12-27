"""Wooden fence standard segment (wooden_fence) for Hakurei Shrine — TASK-QUE-002.

Spec: specs/SHRINE_PROPS_SPEC_01.md §3.8 (SHRINE_PROPS_SPEC_01, MSS-02 砚, v1.0).
Target envelope: 2.00 (X) x 0.16 (Y) x 0.98 (Z) m, min_z == 0.0, front faces -Y.
Tri budget: <= 800. No night anchor. X-tileable: next segment at x += 2.00.

Deviations (documented in TASK_LOG.md):
1. Y envelope: table coordinates for Rails (y = +0.015) and Pickets (y = -0.0325) give
   Y in [-0.050, +0.080] -> width 0.130 m, off-centre +0.015 m (both outside the
   ±0.02 m / centred acceptance). Rails and Pickets are shifted -0.030 m in Y
   (Rails y = -0.015, Pickets y = -0.0625) so Pickets front sits at y = -0.080 and
   the envelope is Y in [-0.080, +0.080] = 0.160 m, centred. Rails still penetrate
   both Posts (Posts span y -0.045..+0.045) and their front faces are flush with the
   Post front face (y = -0.045).
2. X envelope at the tile boundary x = ±1.000: with Cap (0.11) and Footing (0.16)
   centred at ±0.955 they would reach ±1.010 / ±1.035 (L = 2.070, and adjacent
   segments' caps would overlap 20 mm at each seam). Cap centre moved to ±0.945
   (0.890..1.000) and Footing centre to ±0.920 (0.840..1.000): both outer faces land
   exactly on x = ±1.000; Post (0.910..1.000) stays fully inside the Footing; at a
   seam two Caps/Footings meet face-to-face with no overlap; total L = 2.000 m.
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

    # ORIGINAL: 参道木栅栏为规格表 §3.8 的 C 级原创补全（一设未点名的参道边界设施）。
    # Y 向基准：立柱/柱帽/柱脚石居中于 y=0；横木 y=-0.015；竖板 y=-0.0625（见文件头偏差说明）
    RAIL_Y = -0.015
    PICKET_Y = -0.0625

    # 立柱 x2（外缘正好落在 x = ±1.000）+ 柱帽 x2 + 柱脚石 x2
    # 柱帽 / 柱脚石 x 中心内收，使其外缘同样落在 x = ±1.000（见文件头偏差说明 2、3）
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"WoodenFence_Post_{i}", (0.09, 0.09, 0.92), (0.955 * sx, 0.0, 0.46), "MAT_WOOD_AGED")
        add_box(f"WoodenFence_Cap_{i}", (0.11, 0.11, 0.06), (0.945 * sx, 0.0, 0.95), "MAT_WOOD_DARK")
        add_box(
            f"WoodenFence_Footing_{i}", (0.16, 0.16, 0.05), (0.920 * sx, 0.0, 0.025), "MAT_STONE_DARK"
        )

    # 横木 x2：x ∈ [-1.00, 1.00]，两端穿入立柱、端面与立柱外缘齐平
    for i, z in enumerate((0.275, 0.755)):
        add_box(f"WoodenFence_Rail_{i}", (2.00, 0.06, 0.07), (0.0, RAIL_Y, z), "MAT_WOOD_AGED")

    # 竖板 x9：x = -0.80..+0.80 步长 0.20，背面贴横木前脸（y = -0.045），z 0.06–0.78
    for i in range(9):
        x = -0.80 + 0.20 * i
        add_box(
            f"WoodenFence_Picket_{i}", (0.09, 0.035, 0.72), (x, PICKET_Y, 0.42), "MAT_WOOD_AGED"
        )

    apply_rot_scale()
    report_bounds("wooden_fence")
    tpl.validate_and_report(max_tris=800)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "wooden_fence.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\wooden_fence.blend"),
    )


if __name__ == "__main__":
    build()
