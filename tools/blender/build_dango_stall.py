"""Dango tea-house street stall (dango_stall) for Human Village — TASK-QUE-004 subtask A.

Spec: specs/VILLAGE_STREET_SPEC_01.md §3.1 (VILLAGE_STREET_SPEC_01, MSS-02 砚, v1.0).
Target envelope: 2.640 (X) x 1.323 (Y) x 2.460 (Z) m, min_z == 0.0, customer side (counter/noren) faces -Y.
Tri budget: <= 2200. One LIGHT anchor: LIGHT_STALL @ (1.100, -0.532, 1.730).

Deviation (documented in TASK_LOG.md):
  §3.1 awning strips (0.44 x 1.30 x 0.03 at y = 0.018) and valance (y = -0.632) give a real Y span of
  [-0.642, +0.6614] = 1.303 m (19.6 mm short of the 1.323 m target; the table's "±0.662" mixes up the
  valance front edge -0.642 with -0.662). To hit the §2 envelope exactly without changing the bars,
  roof slope, height or the LIGHT_STALL anchor: strip length 1.30 -> 1.32 m, strip centre y 0.018 ->
  0.008785 (chosen so rear corner sits at +0.662 and strip top stays 2.460), valance centre y -0.632 ->
  -0.652 (front edge -0.662; its rear face still overlaps the strip front edge by 2.4 mm and z 2.08-2.24
  still straddles the strip's front-bottom corner z 2.210-2.239). Result Y in [-0.662, +0.662] = 1.324 m.

# ORIGINAL: 和风团子茶屋屋台为规格表 §3.1 的 C 级原创补全（人里市井食肆业态的街头延伸，江户移动茶摊通用形制）。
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

    AXIS_X = (0.0, math.pi / 2.0, 0.0)
    AWN = 0.168  # 遮阳布 / 椽条倾角（绕 X，rx>0 抬 +Y 端）

    # ---------------- 后部双木轮 + 铁轴 + 前部双支腿 ----------------
    for i, sx in enumerate((-1.0, 1.0)):
        add_cyl(f"Dango_Wheel_{i}", 8, 0.260, 0.080, (1.140 * sx, 0.248, 0.260), "MAT_WOOD_DARK", rot=AXIS_X)
    add_cyl("Dango_Axle", 6, 0.035, 2.360, (0.0, 0.248, 0.260), "MAT_METAL_IRON", rot=AXIS_X)
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"Dango_Leg_{i}", (0.07, 0.07, 0.30), (0.860 * sx, -0.232, 0.150), "MAT_WOOD_DARK")

    # ---------------- 摊体 + 前挡板条 ×3 + 台面 ----------------
    add_box("Dango_Body", (2.20, 0.80, 0.62), (0.0, 0.118, 0.610), "MAT_WOOD_AGED")
    for i, bx in enumerate((-0.720, 0.0, 0.720)):
        add_box(f"Dango_Batten_{i}", (0.05, 0.03, 0.58), (bx, -0.287, 0.610), "MAT_WOOD_DARK")
    add_box("Dango_CounterTop", (2.40, 0.94, 0.08), (0.0, 0.088, 0.960), "MAT_WOOD_WARM")

    # ---------------- 四柱（前矮后高）+ 前后横杆 + 椽条 ×2 ----------------
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"Dango_PostF_{i}", (0.07, 0.07, 1.26), (1.100 * sx, -0.312, 1.630), "MAT_WOOD_DARK")
        add_box(f"Dango_PostB_{i}", (0.07, 0.07, 1.42), (1.100 * sx, 0.488, 1.710), "MAT_WOOD_DARK")
    add_box("Dango_AwningBarF", (2.30, 0.06, 0.06), (0.0, -0.312, 2.260), "MAT_WOOD_DARK")
    add_box("Dango_AwningBarB", (2.30, 0.06, 0.06), (0.0, 0.488, 2.420), "MAT_WOOD_DARK")
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"Dango_Rafter_{i}", (0.05, 1.14, 0.05), (1.120 * sx, 0.088, 2.340), "MAT_WOOD_DARK", rot=(AWN, 0.0, 0.0))

    # ---------------- 遮阳布条 ×6（红白交替）+ 檐口垂边 ----------------
    # 偏差（见文件头）：布条长 1.30 -> 1.32、中心 y 0.018 -> 0.008785、垂边 y -0.632 -> -0.652
    strip_len = 1.32
    strip_y = 0.662 - (0.5 * strip_len * math.cos(AWN) + 0.015 * math.sin(AWN))
    for i, bx in enumerate((-1.100, -0.660, -0.220, 0.220, 0.660, 1.100)):
        mat = "MAT_CLOTH_RED" if i % 2 == 0 else "MAT_CLOTH_WHITE"
        add_box(f"Dango_AwningStrip_{i}", (0.44, strip_len, 0.03), (bx, strip_y, 2.335), mat, rot=(AWN, 0.0, 0.0))
    add_box("Dango_Valance", (2.64, 0.02, 0.16), (0.0, -0.652, 2.160), "MAT_CLOTH_RED")

    # ---------------- 暖帘杆 + 三幅暖帘 + 白纹章 ----------------
    add_box("Dango_NorenRod", (1.24, 0.04, 0.04), (0.0, -0.362, 2.220), "MAT_WOOD_WARM")
    for i, nx in enumerate((-0.380, 0.0, 0.380)):
        add_box(f"Dango_Noren_{i}", (0.34, 0.02, 0.44), (nx, -0.362, 1.980), "MAT_CLOTH_RED")
    add_box("Dango_NorenCrest", (0.15, 0.012, 0.15), (0.0, -0.374, 1.990), "MAT_CLOTH_WHITE")

    # ---------------- 右前柱挑出的挂灯：灯臂 + 灯绳 + 顶盖 + 灯体 + 底盘 ----------------
    add_box("Dango_LanternArm", (0.04, 0.30, 0.04), (1.100, -0.452, 2.140), "MAT_WOOD_DARK")
    add_cyl("Dango_LanternCord", 6, 0.012, 0.160, (1.100, -0.532, 2.040), "MAT_ROPE_STRAW")
    add_cone("Dango_LanternTop", 8, 0.110, 0.070, 0.060, (1.100, -0.532, 1.940), "MAT_METAL_IRON")
    add_cyl("Dango_LanternBody", 10, 0.130, 0.400, (1.100, -0.532, 1.730), "MAT_LANTERN_PAPER")
    add_cone("Dango_LanternBot", 8, 0.070, 0.100, 0.050, (1.100, -0.532, 1.505), "MAT_METAL_IRON")

    # ---------------- 台面左半：团子托盘 ×2 + 竹签 ×4 + 三色团子 ×12 ----------------
    tray_x = (-0.620, -0.120)
    for i, tx in enumerate(tray_x):
        add_cyl(f"Dango_Tray_{i}", 10, 0.170, 0.030, (tx, -0.052, 1.015), "MAT_WOOD_WARM")
    DANGO_MATS = ("MAT_CLOTH_RED", "MAT_CLOTH_WHITE", "MAT_LEAF_GREEN")
    s = 0
    for tx in tray_x:
        for ty in (-0.092, -0.012):
            add_box(f"Dango_Skewer_{s}", (0.24, 0.016, 0.016), (tx, ty, 1.075), "MAT_ROPE_STRAW")
            for k, off in enumerate((-0.070, 0.0, 0.070)):
                add_sphere(f"Dango_Ball_{s}_{k}", 6, 4, 0.045, (tx + off, ty, 1.075), DANGO_MATS[k])
            s += 1

    # ---------------- 台面右半：铁壶 + 3 只木杯 + 菜单牌 ----------------
    add_cone("Dango_TeapotBody", 8, 0.110, 0.085, 0.140, (0.620, -0.032, 1.070), "MAT_METAL_IRON")
    add_cone("Dango_TeapotLid", 6, 0.055, 0.030, 0.035, (0.620, -0.032, 1.157), "MAT_METAL_IRON")
    add_box("Dango_TeapotSpout", (0.035, 0.10, 0.035), (0.620, -0.157, 1.080), "MAT_METAL_IRON")
    cups = ((0.860, -0.152), (0.940, -0.072), (0.840, -0.012))
    for i, (cx, cy) in enumerate(cups):
        add_cone(f"Dango_Cup_{i}", 6, 0.032, 0.050, 0.070, (cx, cy, 1.035), "MAT_WOOD_WARM")
    add_box("Dango_MenuFrame", (0.34, 0.025, 0.24), (0.240, -0.232, 1.110), "MAT_WOOD_DARK", rot=(-0.20, 0.0, 0.0))
    add_box("Dango_MenuFace", (0.28, 0.02, 0.17), (0.240, -0.247, 1.110), "MAT_WOOD_WARM", rot=(-0.20, 0.0, 0.0))

    delta = recentre()
    apply_rot_scale()

    # LIGHT 锚点：挂灯灯体中心
    ax, ay, az = 1.100 + delta.x, -0.532 + delta.y, 1.730 + delta.z
    tpl.add_light_anchor("LIGHT_STALL", (ax, ay, az))
    print(f"[LIGHT] LIGHT_STALL @ ({ax:.4f}, {ay:.4f}, {az:.4f})")

    print(f"[RECENTRE] dx={delta.x:+.5f} dy={delta.y:+.5f} dz={delta.z:+.5f}")
    report_bounds("dango_stall")
    tpl.validate_and_report(max_tris=2200)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "dango_stall.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\human-village\dango_stall.blend"),
    )


if __name__ == "__main__":
    build()
