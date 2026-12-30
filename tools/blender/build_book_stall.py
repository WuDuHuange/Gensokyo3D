"""Open-air book stall / shelf (book_stall) for Human Village — TASK-QUE-004 subtask A.

Spec: specs/VILLAGE_STREET_SPEC_01.md §3.6 (VILLAGE_STREET_SPEC_01, MSS-02 砚, v1.0).
Target envelope: 2.000 (X) x 0.980 (Y) x 1.625 (Z) m, min_z == 0.0, table (customer side) faces -Y.
Tri budget: <= 1200. No LIGHT anchor. All books are plain boxes (no text / no texture).

# ORIGINAL: 露天书摊/杂货货架为规格表 §3.6 的 C 级原创补全，动机锚点为 A 级「借书屋」业态（不使用专有名）。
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

BOOK_COVER_MATS = [
    "MAT_WOOD_DARK",
    "MAT_CLOTH_RED",
    "MAT_WOOD_WARM",
    "MAT_CLOTH_WHITE",
    "MAT_WOOD_AGED",
]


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

    # ---------------- 前部长桌：桌面 + 4 腿 + 2 横撑 + 前挡板 ----------------
    add_box("Stall_TableTop", (2.00, 0.72, 0.06), (0.0, -0.130, 0.780), "MAT_WOOD_WARM")
    legs = [(-0.900, -0.410), (0.900, -0.410), (-0.900, 0.150), (0.900, 0.150)]
    for i, (lx, ly) in enumerate(legs):
        add_box(f"Stall_Leg_{i}", (0.07, 0.07, 0.75), (lx, ly, 0.375), "MAT_WOOD_DARK")
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"Stall_Stretcher_{i}", (0.05, 0.56, 0.05), (0.900 * sx, -0.130, 0.220), "MAT_WOOD_AGED")
    add_box("Stall_FrontApron", (1.90, 0.04, 0.12), (0.0, -0.470, 0.690), "MAT_WOOD_DARK")

    # ---------------- 后部三层书架：背板 + 2 侧板 + 3 层板 + 顶板 + 题签板 ----------------
    add_box("Stall_ShelfBack", (1.94, 0.03, 1.58), (0.0, 0.470, 0.790), "MAT_WOOD_AGED")
    add_box("Stall_ShelfSide_0", (0.05, 0.28, 1.58), (-0.945, 0.330, 0.790), "MAT_WOOD_DARK")
    add_box("Stall_ShelfSide_1", (0.05, 0.28, 1.58), (0.945, 0.330, 0.790), "MAT_WOOD_DARK")
    for i, z in enumerate((0.500, 0.920, 1.320)):
        add_box(f"Stall_ShelfBoard_{i}", (1.90, 0.28, 0.04), (0.0, 0.330, z), "MAT_WOOD_WARM")
    add_box("Stall_ShelfTop", (1.98, 0.32, 0.05), (0.0, 0.330, 1.600), "MAT_WOOD_DARK")
    add_box("Stall_ShelfPlaque", (0.62, 0.03, 0.16), (0.0, 0.160, 1.500), "MAT_WOOD_WARM")

    # ---------------- 书摞：书架 3 层 31 本 + 桌面 10 本（每本 0.26 × 0.20 × 0.045，+0.045 叠高） ----------------
    # (x, y, 第 1 本中心 z, 本数)
    stacks = [
        # 书架第 1 层（层板顶 0.520）
        (-0.660, 0.330, 0.542, 4),
        (-0.050, 0.330, 0.542, 4),
        (0.600, 0.330, 0.542, 3),
        # 书架第 2 层（层板顶 0.940）
        (-0.620, 0.330, 0.962, 4),
        (0.020, 0.330, 0.962, 3),
        (0.660, 0.330, 0.962, 4),
        # 书架第 3 层（层板顶 1.340）
        (-0.600, 0.330, 1.363, 3),
        (0.100, 0.330, 1.363, 3),
        (0.620, 0.330, 1.363, 3),
        # 桌面（桌面顶 0.810）
        (-0.580, -0.130, 0.833, 3),
        (-0.200, -0.150, 0.833, 3),
        (0.280, -0.080, 0.833, 4),
    ]
    idx = 0
    for sx, sy, z0, n in stacks:
        for k in range(n):
            add_box(
                f"Stall_Book{idx:02d}",
                (0.26, 0.20, 0.045),
                (sx, sy, z0 + 0.045 * k),
                BOOK_COVER_MATS[idx % 5],
            )
            idx += 1
    assert idx == 41, idx

    # ---------------- 竖立展示书 ×3（桌面 x 0.600 / 0.655 / 0.710） ----------------
    up_mats = ["MAT_WOOD_DARK", "MAT_CLOTH_RED", "MAT_WOOD_WARM"]
    for i, ux in enumerate((0.600, 0.655, 0.710)):
        add_box(f"Stall_BookUp{i}", (0.045, 0.18, 0.26), (ux, -0.270, 0.940), up_mats[i])

    # ---------------- 卷轴箱（桌面左后角） ----------------
    add_box("Stall_ScrollBox", (0.36, 0.26, 0.22), (-0.800, 0.130, 0.920), "MAT_WOOD_DARK")

    delta = recentre()
    apply_rot_scale()
    print(f"[RECENTRE] dx={delta.x:+.5f} dy={delta.y:+.5f} dz={delta.z:+.5f}")
    report_bounds("book_stall")
    tpl.validate_and_report(max_tris=1200)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "book_stall.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\human-village\book_stall.blend"),
    )


if __name__ == "__main__":
    build()
