"""Water ablution pavilion (chozuya) for Hakurei Shrine — TASK-QUE-002.

Spec: specs/SHRINE_PROPS_SPEC_01.md §3.1 (SHRINE_PROPS_SPEC_01, MSS-02 砚, v1.0).
Target envelope: 2.68 (X) x 2.04 (Y) x 2.55 (Z) m, min_z == 0.0, front faces -Y.
Tri budget: <= 3500 (expected 616). Night anchor: LIGHT_CHOZUYA @ (0.0, -0.62, 1.78).

Deviations (documented in TASK_LOG.md, all inside the ±0.02 m acceptance or invisible):
1. RoofSlab: §3.1 slab is 1.06 m long (s ∈ [-0.06, 1.00]) with centre (0, ±0.440, 2.309).
   (a) Ridge line (0, 2.48) is read as the slab MID-plane: §3.1's own contact check
       ("板底在 y=±0.56 处 z=2.161，与额枋顶 2.16 贴合") only holds with the mid-plane
       reading, which is also the only reading that keeps the slab's ridge end inside the
       copper RidgeCap (top 2.55) and total height at 2.55. Centre is therefore the
       mid-line point at s_mid = (0, ±0.47426, 2.24765) — 0.045 m from the printed
       centre along the roof normal (the printed value carries a half-thickness offset).
   (b) Eave end set to s_max = 1.11623 (length 1.17623) so the eave's outer top corner
       reaches y = ±1.02 -> width 2.04 (printed length gives only 1.83).
   Pitch unchanged 26.10°; underside still z = 2.161 at y = 0.56 on the 2.16 beam top;
   ridge top corner z = 2.5423 < 2.55, tucked inside the RidgeCap (y ±0.08, z 2.45–2.55).
2. Water disc radius 0.36 -> 0.365 m so it beds 5 mm into the rim's inner wall (r 0.36)
   instead of sharing a coincident cylinder wall with it (avoids z-fighting).
"""

import math
import sys
from pathlib import Path

import bmesh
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


def add_cyl(name, radius, depth, center, mat, verts=8, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=verts, radius=radius, depth=depth, location=center, rotation=rot
    )
    return _register(bpy.context.active_object, name, mat)


def add_mesh(name, verts, faces, mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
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

    # ORIGINAL: 手水舍为规格表 §3.1 的 C 级原创补全（一设只提神社参道与香火稀少，
    # 未点名手水舍形制）；素朴木柱 + 深灰小瓦顶 + 铜绿屋脊，不施朱漆。

    # 铺地石、踏石
    add_box("Chozuya_Paving_0", (2.64, 2.04, 0.06), (0.0, 0.0, 0.03), "MAT_STONE_DARK")
    add_box("Chozuya_StepStone_0", (0.90, 0.44, 0.04), (0.0, -0.70, 0.08), "MAT_STONE_LIGHT")

    # 立柱 x4
    k = 0
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_box(f"Chozuya_Post_{k}", (0.14, 0.14, 1.92), (0.92 * sx, 0.62 * sy, 1.02), "MAT_WOOD_DARK")
            k += 1

    # 前后额枋 x2、侧向额枋 x2（同高十字搭接，z 1.98–2.16）
    for i, sy in enumerate((-1.0, 1.0)):
        add_box(f"Chozuya_BeamFB_{i}", (2.12, 0.12, 0.18), (0.0, 0.62 * sy, 2.07), "MAT_WOOD_DARK")
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"Chozuya_BeamLR_{i}", (0.12, 1.38, 0.18), (0.92 * sx, 0.0, 2.07), "MAT_WOOD_DARK")

    # 屋面板 x2：脊线 (y=0, z=2.48)、檐口坡向 (dy=0.98, dz=-0.48)，pitch = 26.10°
    # 脊线/檐口线取板中面：板厚 0.08，板底在 y = ±0.56 处 z = 2.161，与额枋顶 2.16 贴合
    # 脊端 s = -0.06（板顶脊角 z = 2.5423，收在铜绿屋脊盖 2.45–2.55 内）；
    # 檐端 s_max 使外檐上角 y = ±1.02（总宽 2.04）
    pitch = math.atan2(0.48, 0.98)
    cp, sp = math.cos(pitch), math.sin(pitch)
    thick = 0.08
    s_min = -0.06
    s_max = (1.02 - 0.5 * thick * sp) / cp
    length = s_max - s_min
    s_mid = 0.5 * (s_min + s_max)
    cy = s_mid * cp
    cz = 2.48 - s_mid * sp
    print(f"[ROOF] pitch={math.degrees(pitch):.3f}deg length={length:.4f} s_max={s_max:.5f} cy={cy:.5f} cz={cz:.5f}")
    print(
        f"[ROOF] ridge top corner z={cz + 0.5 * length * sp + 0.5 * thick * cp:.4f} (cap top 2.55), "
        f"underside z@y=0.56={2.48 - 0.5 * thick / cp - (sp / cp) * 0.56:.4f} (beam top 2.16)"
    )
    for i, sy in enumerate((-1.0, 1.0)):
        add_box(
            f"Chozuya_RoofSlab_{i}",
            (2.64, length, thick),
            (0.0, cy * sy, cz),
            "MAT_ROOF_TILE_DARK",
            rot=(-pitch * sy, 0.0, 0.0),
        )
    add_box("Chozuya_RidgeCap_0", (2.68, 0.16, 0.10), (0.0, 0.0, 2.50), "MAT_ROOF_COPPER_AGED")

    # 山墙三角板 x2：厚 0.04，底边 y ±0.62 @ z 2.16，顶点 (0, 2.46)，中心 x = ±0.92
    tri_yz = [(-0.62, 2.16), (0.62, 2.16), (0.0, 2.46)]
    for i, sx in enumerate((-1.0, 1.0)):
        x0, x1 = 0.92 * sx - 0.02, 0.92 * sx + 0.02
        verts = [(x0, y, z) for (y, z) in tri_yz] + [(x1, y, z) for (y, z) in tri_yz]
        faces = [
            (0, 1, 2),
            (3, 4, 5),
            (0, 1, 4, 3),
            (1, 2, 5, 4),
            (2, 0, 3, 5),
        ]
        add_mesh(f"Chozuya_Gable_{i}", verts, faces, "MAT_WOOD_DARK")

    # 石钵身：8 边圆台 r 0.38(底) -> 0.44(顶)，h 0.56，z 0.06–0.62
    bpy.ops.mesh.primitive_cone_add(
        vertices=8, radius1=0.38, radius2=0.44, depth=0.56, location=(0.0, 0.02, 0.34)
    )
    _register(bpy.context.active_object, "Chozuya_BasinBody_0", "MAT_STONE_LIGHT")

    # 石钵沿：8 边环，外 r 0.50 / 内 r 0.36，厚 0.07，z 0.62–0.69（压在钵身顶）
    n = 8
    cx0, cy0 = 0.0, 0.02
    z_bot, z_top = 0.62, 0.69
    verts = []
    for z in (z_bot, z_top):
        for r in (0.50, 0.36):
            for k in range(n):
                ang = k * math.tau / n
                verts.append((cx0 + r * math.cos(ang), cy0 + r * math.sin(ang), z))
    # layout: bottom layer (z_bot) = outer 0..7 / inner 8..15; top layer (z_top) = outer 16..23 / inner 24..31
    OB, IB, OT, IT = 0, 8, 16, 24
    faces = []
    for k in range(n):
        k2 = (k + 1) % n
        faces.append((OB + k, OB + k2, OT + k2, OT + k))  # outer wall
        faces.append((IB + k, IT + k, IT + k2, IB + k2))  # inner wall
        faces.append((OT + k, OT + k2, IT + k2, IT + k))  # top annulus
        faces.append((OB + k, IB + k, IB + k2, OB + k2))  # bottom annulus
    add_mesh("Chozuya_BasinRim_0", verts, faces, "MAT_STONE_MOSS")

    # 水面：8 边圆盘 r 0.365（嵌进钵沿内壁 5 mm），h 0.02，z 0.635–0.655
    add_cyl("Chozuya_Water_0", 0.365, 0.02, (0.0, 0.02, 0.645), "MAT_STONE_DARK", verts=8)

    # 竹笕立管：8 边圆柱 r 0.035，h 0.90，z 0.06–0.96
    add_cyl("Chozuya_Riser_0", 0.035, 0.90, (-0.30, 0.64, 0.51), "MAT_WOOD_AGED", verts=8)

    # 出水竹：8 边圆柱 r 0.032，长 0.70，轴 A(-0.30, 0.64, 0.93) -> B(-0.02, 0.02, 0.80)
    A_spout = Vector((-0.30, 0.64, 0.93))
    B_spout = Vector((-0.02, 0.02, 0.80))
    v_spout = B_spout - A_spout
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=8, radius=0.032, depth=0.70, location=0.5 * (A_spout + B_spout)
    )
    spout = bpy.context.active_object
    spout.rotation_mode = "QUATERNION"
    spout.rotation_quaternion = v_spout.normalized().to_track_quat("Z", "Y")
    _register(spout, "Chozuya_Spout_0", "MAT_WOOD_AGED")

    # 捆绳 x2：套在立管上部
    for i, z in enumerate((0.855, 0.905)):
        add_cyl(f"Chozuya_Rope_{i}", 0.045, 0.05, (-0.30, 0.64, z), "MAT_ROPE_STRAW", verts=8)

    # 柄杓架立杆 x2（立于踏石顶）+ 横杆（后缘与钵沿前缘搭接 2.5 mm）
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"Chozuya_RailPost_{i}", (0.04, 0.04, 0.62), (0.34 * sx, -0.50, 0.41), "MAT_WOOD_AGED")
    add_box("Chozuya_LadleRail_0", (0.76, 0.045, 0.045), (0.0, -0.50, 0.7425), "MAT_WOOD_AGED")

    # 柄杓 x3：杯（8 边圆柱 r 0.05 h 0.07，坐于横杆顶）+ 柄（6 边圆柱 r 0.012 长 0.44）
    for i, x in enumerate((-0.22, 0.0, 0.22)):
        add_cyl(f"Chozuya_LadleCup_{i}", 0.05, 0.07, (x, -0.50, 0.80), "MAT_WOOD_WARM", verts=8)
        add_cyl(
            f"Chozuya_LadleHandle_{i}",
            0.012,
            0.44,
            (x, -0.74, 0.777),
            "MAT_WOOD_WARM",
            verts=6,
            rot=(math.pi / 2, 0.0, 0.0),
        )

    # 檐下吊纸灯 + 吊绳（上端接前额枋底 z = 1.98）
    add_cyl("Chozuya_Lantern_0", 0.09, 0.20, (0.0, -0.62, 1.78), "MAT_LANTERN_PAPER", verts=6)
    add_box("Chozuya_LanternCord_0", (0.012, 0.012, 0.10), (0.0, -0.62, 1.93), "MAT_ROPE_STRAW")

    # 夜景真灯锚点：檐下吊纸灯中心
    tpl.add_light_anchor("LIGHT_CHOZUYA", (0.0, -0.62, 1.78))

    apply_rot_scale()
    report_bounds("chozuya")
    tpl.validate_and_report(max_tris=3500)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "chozuya.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\chozuya.blend"),
    )


if __name__ == "__main__":
    build()
