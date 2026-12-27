"""Stylized low-to-mid-poly Hakurei Shrine Sakura tree (Blender 5.3+, deterministic)."""

import math
from pathlib import Path
import random
import sys
import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_template as tpl


def create_mesh_object(name: str, bm: bmesh.types.BMesh, mat_name: str) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    tpl.assign_material(obj, mat_name)
    return obj


def build_branch_tube(
    bm: bmesh.types.BMesh,
    points: list[tuple[Vector, float]],
    sides: int = 8,
) -> None:
    rings: list[list[bmesh.types.BMVert]] = []
    for idx, (pt, radius) in enumerate(points):
        if idx == 0:
            tangent = (points[1][0] - pt).normalized()
        elif idx == len(points) - 1:
            tangent = (pt - points[idx - 1][0]).normalized()
        else:
            tangent = (points[idx + 1][0] - points[idx - 1][0]).normalized()

        ref = Vector((1.0, 0.0, 0.0)) if abs(tangent.x) < 0.85 else Vector((0.0, 1.0, 0.0))
        side = tangent.cross(ref).normalized()
        up = side.cross(tangent).normalized()

        ring = []
        for s in range(sides):
            ang = (s / sides) * math.tau
            v_pos = pt + (side * math.cos(ang) + up * math.sin(ang)) * radius
            ring.append(bm.verts.new(v_pos))
        rings.append(ring)

    for i in range(len(rings) - 1):
        for s in range(sides):
            sn = (s + 1) % sides
            bm.faces.new((rings[i][s], rings[i + 1][s], rings[i + 1][sn], rings[i][sn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def add_blossom_cluster(
    name: str,
    center: tuple[float, float, float],
    scale: tuple[float, float, float],
    rng: random.Random,
) -> None:
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=center)
    obj = bpy.context.active_object
    obj.name = name
    # Organic faceted cloud-like Japanese cherry blossom canopy
    for v in obj.data.vertices:
        n = 0.86 + rng.random() * 0.28
        v.co.x *= scale[0] * n
        v.co.y *= scale[1] * n
        v.co.z *= scale[2] * (0.88 + rng.random() * 0.20)
    tpl.assign_material(obj, "MAT_LEAF_SAKURA")


def build() -> None:
    tpl.reset_scene()
    rng = random.Random(202604)

    bm_trunk = bmesh.new()

    # Main gently curving gnarled trunk grounded firmly at z=0
    trunk_pts = [
        (Vector((0.0, 0.0, 0.0)), 0.42),
        (Vector((0.05, -0.04, 0.65)), 0.31),
        (Vector((0.14, -0.06, 1.55)), 0.26),
        (Vector((0.08, 0.04, 2.45)), 0.23),
        (Vector((-0.02, 0.08, 3.25)), 0.17),
    ]
    build_branch_tube(bm_trunk, trunk_pts, sides=10)

    # Flared surface roots gripping the ground
    for i in range(5):
        ang = i * (math.tau / 5.0) + 0.25
        root_pts = [
            (Vector((math.cos(ang) * 0.18, math.sin(ang) * 0.18, 0.35)), 0.16),
            (Vector((math.cos(ang) * 0.55, math.sin(ang) * 0.55, 0.08)), 0.11),
            (Vector((math.cos(ang) * 0.85, math.sin(ang) * 0.85, 0.0)), 0.05),
        ]
        build_branch_tube(bm_trunk, root_pts, sides=6)

    # 5 main spreading limbs ending inside the canopy clusters
    branch_specs = [
        (Vector((0.08, 0.02, 2.35)), Vector((1.25, -0.65, 3.35)), Vector((2.15, -1.05, 3.85)), 0.14, 0.06),
        (Vector((0.06, 0.04, 2.50)), Vector((-1.15, -0.85, 3.55)), Vector((-2.05, -1.25, 4.10)), 0.14, 0.06),
        (Vector((0.02, 0.06, 2.65)), Vector((-0.95, 1.15, 3.65)), Vector((-1.75, 1.85, 4.25)), 0.13, 0.06),
        (Vector((0.04, 0.06, 2.75)), Vector((1.10, 1.05, 3.80)), Vector((1.85, 1.65, 4.45)), 0.13, 0.06),
        (Vector((-0.02, 0.08, 3.10)), Vector((0.05, 0.10, 4.15)), Vector((0.15, 0.05, 4.95)), 0.12, 0.05),
    ]
    canopy_centers: list[tuple[Vector, tuple[float, float, float]]] = []

    for p0, p1, p2, r0, r2 in branch_specs:
        build_branch_tube(bm_trunk, [(p0, r0), (p1, (r0 + r2) * 0.55), (p2, r2)], sides=7)
        canopy_centers.append((p2, (1.45, 1.35, 0.85)))
        canopy_centers.append(((p1 + p2) * 0.5 + Vector((0.0, 0.0, 0.45)), (1.20, 1.15, 0.78)))

    create_mesh_object("SakuraTrunk", bm_trunk, "MAT_WOOD_DARK")

    # Central crown blossom clusters
    canopy_centers.append((Vector((0.0, 0.0, 5.15)), (1.95, 1.85, 1.05)))
    canopy_centers.append((Vector((0.85, 0.15, 4.65)), (1.55, 1.45, 0.90)))
    canopy_centers.append((Vector((-0.85, -0.10, 4.75)), (1.55, 1.45, 0.90)))

    for idx, (pos, scl) in enumerate(canopy_centers):
        add_blossom_cluster(f"SakuraCanopy_{idx}", (pos.x, pos.y, pos.z), scl, rng)

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    tpl.validate_and_report(max_tris=3500)

    repo_root = Path(__file__).resolve().parents[2]
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "hakurei_sakura_tree.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\shared-props\hakurei_sakura_tree.blend"),
    )


if __name__ == "__main__":
    build()
