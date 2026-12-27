"""Bamboo broom, rake and fallen-leaf piles (broom_leaves) — TASK-QUE-002.

Spec: specs/SHRINE_PROPS_SPEC_01.md §3.7 (SHRINE_PROPS_SPEC_01, MSS-02 砚, v1.0).
Design envelope: 1.22 (X) x 0.90 (Y) x 1.16 (Z) m; recentred in X/Y by actual bbox
before export, min_z stays 0.0; front faces -Y. Tri budget: <= 1200. No night anchor.

Implementation notes / two deliberate readings of §3.7 (documented in TASK_LOG.md):
1. Bristle head: §3.7 places the cone axis T(-0.30,-0.26,0.00) -> C(0.26,-0.20,1.16),
   tilt 25.9°, frustum s ∈ [0, 0.42]. With T at z = 0 the tilted bottom rim dips to
   z = -0.083 m (would fail min_z == 0 / |min_z| <= 0.02). The bristle is therefore
   built along the exact axis and cut by the ground plane z = 0 (bmesh bisect, cut
   filled flat), so the bristle rests flat on the ground while C stays fixed at the
   post-top contact point (0.26, -0.20, 1.16) and total height stays ≈ 1.16 m.
2. Leaf piles: UV sphere 8 segments, ring_count = 6, lower half deleted at the
   equator -> open-bottom dome of 40 tris each (3 x 40 = 120, matching §3.7's
   "去底半球 40" count) whose base ring sits exactly on z = 0 when centred at z = 0.
   (An 8x4 sphere minus its bottom fan would also be 40 tris but its rim ring would
   sit at z = -0.707*scale_z, i.e. below ground.)
"""

import math
import random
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


def add_cyl_axis(name, radius, depth, center, mat, quat, verts=8):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=center)
    obj = bpy.context.active_object
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = quat
    return _register(obj, name, mat)


def add_cone_axis(name, r_bottom, r_top, depth, center, mat, quat, verts=8):
    bpy.ops.mesh.primitive_cone_add(
        vertices=verts, radius1=r_bottom, radius2=r_top, depth=depth, location=center
    )
    obj = bpy.context.active_object
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = quat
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


def world_bounds():
    bpy.context.view_layer.update()
    xs, ys, zs, mats = [], [], [], set()
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        mats.add(obj.data.materials[0].name)
        for corner in obj.bound_box:
            w = obj.matrix_world @ Vector(corner)
            xs.append(w.x)
            ys.append(w.y)
            zs.append(w.z)
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs), mats


def report_bounds(label: str) -> None:
    minx, maxx, miny, maxy, minz, maxz, mats = world_bounds()
    print(
        f"[BBOX] {label}: X[{minx:.3f},{maxx:.3f}] Y[{miny:.3f},{maxy:.3f}] "
        f"Z[{minz:.3f},{maxz:.3f}] -> L={maxx - minx:.3f} "
        f"W={maxy - miny:.3f} H={maxz - minz:.3f}"
    )
    print(f"[MATS] {label}: {', '.join(sorted(mats))}")


def centre_xy_ground() -> None:
    """Translate every mesh so X/Y bbox is centred on 0 while min_z stays at 0."""
    minx, maxx, miny, maxy, minz, _maxz, _mats = world_bounds()
    dx = -0.5 * (minx + maxx)
    dy = -0.5 * (miny + maxy)
    dz = -minz
    print(f"[RECENTRE] dx={dx:.4f} dy={dy:.4f} dz={dz:.4f}")
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            obj.location.x += dx
            obj.location.y += dy
            obj.location.z += dz
    bpy.context.view_layer.update()


def build() -> None:
    tpl.reset_scene()
    rng = random.Random(42)

    # ORIGINAL: 竹扫帚/竹耙/落叶堆为规格表 §3.7 的 C 级原创补全（一设只提「香火稀少、
    # 境内清扫」，未点名扫帚）；材质代用见 §1.3：竹材 -> MAT_WOOD_AGED，帚头/捆扎 -> MAT_ROPE_STRAW。

    # 柱基 + 立柱
    add_box("BroomLeaves_PostBase_0", (0.22, 0.22, 0.06), (0.30, -0.20, 0.03), "MAT_STONE_DARK")
    add_box("BroomLeaves_Post_0", (0.08, 0.08, 1.10), (0.30, -0.20, 0.61), "MAT_WOOD_AGED")

    # 竹帚轴线 T -> C：总长 1.2895 m，与竖直夹角 25.9°
    T = Vector((-0.30, -0.26, 0.00))
    C = Vector((0.26, -0.20, 1.16))
    axis = (C - T).normalized()
    q_broom = axis.to_track_quat("Z", "Y")

    # 帚头（8 边圆台 r 0.19 -> 0.075，高 0.42，s ∈ [0, 0.42]）
    bristle = add_cone_axis(
        "BroomLeaves_Bristle_0", 0.19, 0.075, 0.42, T + axis * 0.21, "MAT_ROPE_STRAW", q_broom
    )
    # 烘焙旋转后按地面 z = 0 裁切：保留 z >= 0 部分并封平切面（min_z == 0）
    bpy.ops.object.select_all(action="DESELECT")
    bristle.select_set(True)
    bpy.context.view_layer.objects.active = bristle
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bm = bmesh.new()
    bm.from_mesh(bristle.data)
    bmesh.ops.bisect_plane(
        bm,
        geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
        dist=1e-6,
        plane_co=(0.0, 0.0, -bristle.location.z),
        plane_no=(0.0, 0.0, 1.0),
        clear_inner=True,
        clear_outer=False,
    )
    cut_edges = [e for e in bm.edges if e.is_boundary]
    bmesh.ops.holes_fill(bm, edges=cut_edges, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(bristle.data)
    bm.free()
    bristle.data.update()
    print(
        f"[BRISTLE] local cut: min_z_world={min((bristle.matrix_world @ v.co).z for v in bristle.data.vertices):.4f}, "
        f"faces={len(bristle.data.polygons)}"
    )

    # 帚头捆扎箍（s ∈ [0.34, 0.40]）+ 竹帚柄（s ∈ [0.40, 1.29]，下端嵌入帚头 2 cm）
    add_cyl_axis("BroomLeaves_BristleBand_0", 0.10, 0.06, T + axis * 0.37, "MAT_ROPE_STRAW", q_broom)
    add_cyl_axis("BroomLeaves_BroomHandle_0", 0.018, 0.89, T + axis * 0.845, "MAT_WOOD_AGED", q_broom)

    # 竹耙：横档 + 耙齿 x5 + 耙柄
    add_box("BroomLeaves_RakeBar_0", (0.26, 0.03, 0.03), (0.50, 0.02, 0.105), "MAT_WOOD_AGED")
    for i, dx in enumerate((-0.11, -0.055, 0.0, 0.055, 0.11)):
        add_box(
            f"BroomLeaves_RakeTine_{i}", (0.012, 0.012, 0.11), (0.50 + dx, 0.02, 0.055), "MAT_WOOD_AGED"
        )
    A_rake = Vector((0.50, 0.02, 0.11))
    B_rake = Vector((0.34, -0.16, 1.06))
    v_rake = B_rake - A_rake
    q_rake = v_rake.normalized().to_track_quat("Z", "Y")
    add_cyl_axis(
        "BroomLeaves_RakeHandle_0",
        0.014,
        v_rake.length,
        0.5 * (A_rake + B_rake),
        "MAT_WOOD_AGED",
        q_rake,
        verts=6,
    )

    # 落叶堆 x3：8 段 UV 半球（ring_count=6，去下半球，赤道环落在 z=0），各 40 面
    piles = [
        ((-0.06, 0.12, 0.0), (0.50, 0.32, 0.15)),
        ((0.30, 0.18, 0.0), (0.28, 0.22, 0.09)),
        ((-0.38, 0.12, 0.0), (0.20, 0.16, 0.07)),
    ]
    for i, (center, scale) in enumerate(piles):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=1.0, location=(0, 0, 0))
        obj = bpy.context.active_object
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-6], context="VERTS")
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
        obj.scale = scale
        obj.location = center
        _register(obj, f"BroomLeaves_LeafPile_{i}", "MAT_LEAF_GREEN")

    # 散落花瓣 x10 + 落叶 x4：单面四边片 0.07 x 0.045，z = 0.004，Random(42) 逐件抽 (x, y, rotZ)
    for i in range(10):
        x = rng.uniform(-0.55, 0.55)
        y = rng.uniform(-0.42, 0.42)
        rz = rng.uniform(0.0, math.tau)
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(x, y, 0.004), rotation=(0.0, 0.0, rz))
        obj = bpy.context.active_object
        obj.scale = (0.07, 0.045, 1.0)
        _register(obj, f"BroomLeaves_Petal_{i}", "MAT_LEAF_SAKURA")
    for i in range(4):
        x = rng.uniform(-0.55, 0.55)
        y = rng.uniform(-0.42, 0.42)
        rz = rng.uniform(0.0, math.tau)
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(x, y, 0.004), rotation=(0.0, 0.0, rz))
        obj = bpy.context.active_object
        obj.scale = (0.07, 0.045, 1.0)
        _register(obj, f"BroomLeaves_Leaf_{i}", "MAT_LEAF_GREEN")

    apply_rot_scale()
    centre_xy_ground()
    report_bounds("broom_leaves")
    tpl.validate_and_report(max_tris=1200)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "broom_leaves.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\broom_leaves.blend"),
    )


if __name__ == "__main__":
    build()
