"""Arched wooden bridge over the old pond (pond_bridge) — TASK-QUE-003 subtask A.

Spec: specs/SHRINE_SURROUNDINGS_SPEC_02.md §3.3 (SHRINE_SURROUNDINGS_SPEC_02, MSS-02 砚, v1.0).
Target envelope: 4.20 (X) x 1.00 (Y) x 2.69 (Z) m, min_z == 0.0, front faces -Y.
Tri budget: <= 1800. No LIGHT anchor. Local +X = east bank, local -X = pond side.

Deviation (documented in TASK_LOG.md):
  §3.3 PostCap: a 4-gon cone in default orientation is a diamond with corners at +-0.075
  on the axes; on posts at y = +-0.45 / x = +-2.05 that reaches Y = +-0.525 and X = +-2.125
  (envelope 4.25 x 1.05, both out of tolerance). Caps are rotated 45 deg about Z so the
  cone reads as an axis-aligned square cap (half-width 0.075/sqrt2 = 0.053 > post r 0.05,
  covering the post). Envelope becomes 4.206 x 1.006 x 2.689 (within +-0.02 of the target).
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


def add_rod(name, verts, radius, depth, a, b, mat):
    """Slanted cylinder with axis A -> B via to_track_quat('Z', 'Y')."""
    center = (Vector(a) + Vector(b)) * 0.5
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=center)
    obj = bpy.context.active_object
    direction = (Vector(b) - Vector(a)).normalized()
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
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

    # ORIGINAL: 古池弧形小木桥为规格表 §3.3 的 C 级原创补全（一设未提神社有池与桥）；
    # 形制取低拱三段折线（中段水平 + 两坡 22.62°）+ 原木栏杆，不含水面。

    # 桥面坡度：中段水平 x∈[-0.92,0.92]，坡段顶面由 (±0.90, 1.90) 降至 (±2.10, 1.40)
    pitch = math.atan2(0.50, 1.20)  # 0.394791 rad
    cp, sp = math.cos(pitch), math.sin(pitch)

    deck_e = (1.50 - 0.04 * sp, 1.65 - 0.04 * cp)
    str_e = (1.50 - 0.15 * sp, 1.65 - 0.15 * cp)
    print(
        f"[BRIDGE] pitch={math.degrees(pitch):.3f}deg deck_center=({deck_e[0]:.4f},{deck_e[1]:.4f}) "
        f"stringer_center=({str_e[0]:.4f},{str_e[1]:.4f})"
    )

    # 西桥台身 + 台帽 + 东端门槛石
    add_box("PondBridge_AbutmentW_0", (0.62, 0.80, 1.24), (-1.75, 0.0, 0.62), "MAT_STONE_DARK")
    add_box("PondBridge_AbutmentWCap_0", (0.70, 1.00, 0.08), (-1.75, 0.0, 1.28), "MAT_STONE_MOSS")
    add_box("PondBridge_LandingStone_0", (0.38, 1.00, 0.14), (1.91, 0.0, 1.25), "MAT_STONE_LIGHT")

    # 桥面三段
    add_box("PondBridge_DeckCenter_0", (1.84, 1.00, 0.08), (0.0, 0.0, 1.86), "MAT_WOOD_AGED")
    add_box(
        "PondBridge_DeckEast_0", (1.30, 1.00, 0.08), (deck_e[0], 0.0, deck_e[1]),
        "MAT_WOOD_AGED", rot=(0.0, pitch, 0.0),
    )
    add_box(
        "PondBridge_DeckWest_0", (1.30, 1.00, 0.08), (-deck_e[0], 0.0, deck_e[1]),
        "MAT_WOOD_AGED", rot=(0.0, -pitch, 0.0),
    )

    # 纵梁：中段 ×2、东坡 ×2、西坡 ×2
    for i, sy in enumerate((-1.0, 1.0)):
        add_box(f"PondBridge_StringerC_{i}", (1.84, 0.10, 0.14), (0.0, 0.42 * sy, 1.75), "MAT_WOOD_DARK")
        add_box(
            f"PondBridge_StringerE_{i}", (1.30, 0.10, 0.14), (str_e[0], 0.42 * sy, str_e[1]),
            "MAT_WOOD_DARK", rot=(0.0, pitch, 0.0),
        )
        add_box(
            f"PondBridge_StringerW_{i}", (1.30, 0.10, 0.14), (-str_e[0], 0.42 * sy, str_e[1]),
            "MAT_WOOD_DARK", rot=(0.0, -pitch, 0.0),
        )

    # 栏杆柱 ×8 + 柱帽 ×8（x = ±0.95 中心 z 2.2092；x = ±2.05 中心 z 1.7508）
    post_z = {0.95: 2.209167, 2.05: 1.750833}
    p = 0
    for sx in (-1.0, 1.0):
        for ax in (0.95, 2.05):
            x = ax * sx
            zc = post_z[ax]
            top = zc + 0.39
            for sy in (-1.0, 1.0):
                y = 0.45 * sy
                add_cyl(f"PondBridge_Post_{p}", 8, 0.05, 0.78, (x, y, zc), "MAT_WOOD_AGED")
                add_cone(
                    f"PondBridge_PostCap_{p}", 4, 0.075, 0.0, 0.09, (x, y, top + 0.045),
                    "MAT_WOOD_DARK", rot=(0.0, 0.0, math.pi / 4),
                )
                p += 1

    # 上栏：中段 ×2（沿 X 长 1.90）+ 东坡 / 西坡 ×2（斜杆，轴 (0.95,2.50)->(2.05,2.05)）
    for i, sy in enumerate((-1.0, 1.0)):
        y = 0.45 * sy
        add_cyl(
            f"PondBridge_TopRailC_{i}", 8, 0.045, 1.90, (0.0, y, 2.50), "MAT_WOOD_WARM",
            rot=(0.0, math.pi / 2, 0.0),
        )
        add_rod(
            f"PondBridge_TopRailE_{i}", 8, 0.045, 1.188,
            (0.95, y, 2.50), (2.05, y, 2.05), "MAT_WOOD_WARM",
        )
        add_rod(
            f"PondBridge_TopRailW_{i}", 8, 0.045, 1.188,
            (-0.95, y, 2.50), (-2.05, y, 2.05), "MAT_WOOD_WARM",
        )

    # 中栏：中段 ×2（沿 X 长 1.90）+ 东坡 / 西坡 ×2（轴 (0.95,2.14)->(2.05,1.69)）
    for i, sy in enumerate((-1.0, 1.0)):
        y = 0.45 * sy
        add_cyl(
            f"PondBridge_MidRailC_{i}", 8, 0.04, 1.90, (0.0, y, 2.14), "MAT_WOOD_WARM",
            rot=(0.0, math.pi / 2, 0.0),
        )
        add_rod(
            f"PondBridge_MidRailE_{i}", 8, 0.04, 1.188,
            (0.95, y, 2.14), (2.05, y, 1.69), "MAT_WOOD_WARM",
        )
        add_rod(
            f"PondBridge_MidRailW_{i}", 8, 0.04, 1.188,
            (-0.95, y, 2.14), (-2.05, y, 1.69), "MAT_WOOD_WARM",
        )

    apply_rot_scale()
    report_bounds("pond_bridge")
    tpl.validate_and_report(max_tris=1800)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "pond_bridge.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\pond_bridge.blend"),
    )


if __name__ == "__main__":
    build()
