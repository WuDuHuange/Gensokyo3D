"""Realistic ancient Japanese cedar (Sugi) for Hakurei Shrine — TASK-QUE-005 module A.

Re-sculpts the old "stacked green cones" toy cedar into a natural tree:
  - thick, gently curved & leaning trunk with buttress roots
  - 8 ascending / slightly drooping branches + short twigs
  - 24 irregular faceted needle clusters (deterministic random.Random(42))
Target height: ~11.6 m (task: 11~12 m), min_z == 0.0, front faces -Y.
Tri budget: <= 1600. No LIGHT anchor.
"""

import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector

_TOOLS_DIR = Path(r"C:\dev\Gensokyo3D\tools\blender")
sys.path.insert(0, str(Path(__file__).resolve().parent))
if _TOOLS_DIR.is_dir():
    sys.path.insert(0, str(_TOOLS_DIR))
import prop_template as tpl

TARGET_HEIGHT = 11.6
TARGET_H = TARGET_HEIGHT
TRI_BUDGET = 1600


# ---------------------------------------------------------------- mesh helpers

def create_mesh_object(name, bm, mat):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    tpl.assign_material(obj, mat)
    return obj


def tube_frames(pts, radii):
    """Per-point (tangent, side, up) frames along a polyline, parallel-transport style."""
    frames = []
    for i in range(len(pts)):
        if i == 0:
            tangent = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tangent = (pts[-1] - pts[-2]).normalized()
        else:
            tangent = (pts[i + 1] - pts[i - 1]).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(tangent.z) < 0.85 else Vector((1.0, 0.0, 0.0))
        side = tangent.cross(ref).normalized()
        up = side.cross(tangent).normalized()
        frames.append((pts[i], radii[i], side, up))
    return frames


def add_tube(bm, pts, radii, sides, cap_start=True, cap_end=True):
    frames = tube_frames(pts, radii)
    rings = []
    for pt, radius, side, up in frames:
        ring = []
        for s in range(sides):
            ang = (s / sides) * math.tau
            ring.append(bm.verts.new(pt + (side * math.cos(ang) + up * math.sin(ang)) * radius))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for s in range(sides):
            sn = (s + 1) % sides
            bm.faces.new((rings[i][s], rings[i + 1][s], rings[i + 1][sn], rings[i][sn]))
    if cap_start:
        bm.faces.new(list(reversed(rings[0])))
    if cap_end:
        bm.faces.new(rings[-1])


def add_cluster(name, center, size_xyz, rng, rot_xyz):
    """Faceted irregular needle cluster (deformed ico-sphere, 20 tris)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    sx, sy, sz = size_xyz
    rot = Euler(rot_xyz, "XYZ").to_matrix()
    for v in bm.verts:
        n = 0.80 + rng.random() * 0.40
        m = 0.82 + rng.random() * 0.32
        p = Vector((v.co.x * sx * n, v.co.y * sy * n, v.co.z * sz * m))
        v.co = center + rot @ p
    return create_mesh_object(name, bm, "MAT_LEAF_GREEN")


# --------------------------------------------------------------------- build

def build():
    tpl.reset_scene()
    rng = random.Random(42)

    # ---- trunk spine: gently curved, slightly leaning toward +X / +Y upper half
    trunk = [
        (Vector((0.00, 0.00, 0.00)), 0.50),
        (Vector((0.03, -0.02, 0.55)), 0.42),
        (Vector((0.10, -0.05, 1.50)), 0.35),
        (Vector((0.20, -0.02, 3.00)), 0.30),
        (Vector((0.24, 0.08, 4.80)), 0.255),
        (Vector((0.18, 0.14, 6.60)), 0.205),
        (Vector((0.10, 0.12, 8.30)), 0.15),
        (Vector((0.04, 0.08, 9.80)), 0.09),
        (Vector((0.00, 0.05, 11.00)), 0.035),
    ]

    def trunk_at(z):
        for i in range(len(trunk) - 1):
            z0, z1 = trunk[i][0].z, trunk[i + 1][0].z
            if z <= z1 or i == len(trunk) - 2:
                t = max(0.0, min(1.0, (z - z0) / (z1 - z0)))
                c = trunk[i][0].lerp(trunk[i + 1][0], t)
                r = trunk[i][1] + (trunk[i + 1][1] - trunk[i][1]) * t
                return c, r
        return trunk[-1][0], trunk[-1][1]

    # ---- wood: trunk + buttress roots
    bm_wood = bmesh.new()
    add_tube(bm_wood, [p for p, _ in trunk], [r for _, r in trunk], sides=10)

    root_angles = []
    for i in range(5):
        ang = 0.18 + i * (math.tau / 5.0) + rng.uniform(-0.20, 0.20)
        root_angles.append(ang)
        d = Vector((math.cos(ang), math.sin(ang), 0.0))
        base = Vector((0.03, 0.0, 0.92))
        pts = [
            base + d * 0.16,
            d * 0.58 + Vector((0.02, 0.0, 0.34)) + d.cross(Vector((0, 0, 1))) * rng.uniform(-0.06, 0.06),
            d * 1.08 + Vector((0.0, 0.0, 0.062)) + d.cross(Vector((0, 0, 1))) * rng.uniform(-0.08, 0.08),
        ]
        add_tube(bm_wood, pts, [0.20, 0.135, 0.055], sides=5)
    wood_trunk = create_mesh_object("CedarTrunk", bm_wood, "MAT_WOOD_DARK")

    # ---- branches + twigs
    bm_branch = bmesh.new()
    z_list = [3.40, 4.10, 4.80, 5.50, 6.20, 6.90, 7.60, 8.25]
    l_list = [3.20, 3.10, 2.95, 2.70, 2.40, 2.05, 1.70, 1.35]
    branch_pts = []
    branch_meta = []
    for i, (zb, lb) in enumerate(zip(z_list, l_list)):
        az = 0.40 + i * 2.399 + rng.uniform(-0.22, 0.22)
        d = Vector((math.cos(az), math.sin(az), 0.0))
        perp = Vector((-d.y, d.x, 0.0))
        c0, _ = trunk_at(zb)
        rise = (0.12 if i < 4 else 0.20) * lb
        p0 = c0 + d * 0.06
        p1 = p0 + d * (0.42 * lb) + Vector((0.0, 0.0, 0.55 * rise)) + perp * rng.uniform(-0.08, 0.08)
        p2 = p0 + d * (0.78 * lb) + Vector((0.0, 0.0, 1.00 * rise)) + perp * rng.uniform(-0.14, 0.14)
        p3 = p0 + d * (1.00 * lb) + Vector((0.0, 0.0, 0.86 * rise)) + perp * rng.uniform(-0.22, 0.22)
        r0 = 0.135 - 0.006 * i
        add_tube(bm_branch, [p0, p1, p2, p3], [r0, 0.66 * r0, 0.42 * r0, 0.025], sides=5)
        branch_pts.append([p0, p1, p2, p3])
        branch_meta.append((d, perp))

    def branch_point(pts, s):
        if s <= 0.42:
            return pts[0].lerp(pts[1], s / 0.42)
        if s <= 0.78:
            return pts[1].lerp(pts[2], (s - 0.42) / 0.36)
        return pts[2].lerp(pts[3], (s - 0.78) / 0.22)

    # ---- needle clusters: 24 total (19 on branches + 5 crown)
    clusters = []   # (center, size_xyz, rot_xyz)
    twig_specs = []
    for i, pts in enumerate(branch_pts):
        d, perp = branch_meta[i]
        zb = z_list[i]
        if i < 3:
            s_slots = [(0.56, 1.04), (0.80, 1.00), (1.00, 0.88)]
        else:
            s_slots = [(0.78, 0.98), (1.00, 0.86)]
        size_f = max(0.66, min(1.16, 1.16 - 0.062 * (zb - 3.4)))
        for s, smul in s_slots:
            bp = branch_point(pts, s)
            off = (
                perp * rng.uniform(-0.28, 0.28)
                + d * rng.uniform(-0.10, 0.24)
                + Vector((0.0, 0.0, rng.uniform(-0.20, 0.06)))
            )
            ctr = bp + off
            sf = size_f * smul * (0.86 + rng.random() * 0.30)
            size = (0.98 * sf, 0.98 * sf, 0.72 * sf)
            rot = (rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), rng.uniform(0.0, math.tau))
            clusters.append((ctr, size, rot))
            # twig: from branch (s - 0.16) into the cluster core
            tb = branch_point(pts, max(0.05, s - 0.16))
            to = ctr - (ctr - tb).normalized() * 0.12
            twig_specs.append((tb, to))

    crown = [
        ((0.10, 0.08, 11.26), (0.82, 0.82, 0.70)),
        ((0.46, -0.08, 10.80), (0.82, 0.82, 0.66)),
        ((-0.42, 0.22, 10.86), (0.84, 0.82, 0.68)),
        ((0.16, -0.30, 10.12), (0.74, 0.74, 0.62)),
        ((-0.22, 0.24, 9.52), (0.68, 0.68, 0.58)),
    ]
    for c, s in crown:
        rot = (rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), rng.uniform(0.0, math.tau))
        clusters.append((Vector(c), s, rot))

    for tb, to in twig_specs:
        add_tube(bm_branch, [tb, tb.lerp(to, 0.6), to], [0.036, 0.026, 0.017], sides=4)
    wood_branch = create_mesh_object("CedarBranches", bm_branch, "MAT_WOOD_DARK")

    for idx, (ctr, size, rot) in enumerate(clusters):
        add_cluster(f"CedarFoliage_{idx:02d}", ctr, size, rng, rot)

    # ---- normalise: exact height, min_z == 0, X/Y bbox centred
    xs, ys, zs = [], [], []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        for v in obj.data.vertices:
            xs.append(v.co.x)
            ys.append(v.co.y)
            zs.append(v.co.z)
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys), max(ys)
    minz, maxz = min(zs), max(zs)
    factor = TARGET_H / (maxz - minz)
    offset = Vector((-(minx + maxx) * 0.5, -(miny + maxy) * 0.5, -minz)) * factor
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        for v in obj.data.vertices:
            v.co = v.co * factor + offset
        obj.data.update()
    print(f"[NORMALISE] scale={factor:.4f} offset=({offset.x:.3f},{offset.y:.3f},{offset.z:.3f})")

    # ---- report
    bpy.context.view_layer.update()
    xs, ys, zs = [], [], []
    mats = set()
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        mats.add(obj.data.materials[0].name)
        for v in obj.data.vertices:
            xs.append(v.co.x)
            ys.append(v.co.y)
            zs.append(v.co.z)
    print(
        f"[BBOX] hakurei_cedar_tree: X[{min(xs):.3f},{max(xs):.3f}] Y[{min(ys):.3f},{max(ys):.3f}] "
        f"Z[{min(zs):.3f},{max(zs):.3f}] -> L={max(xs) - min(xs):.3f} "
        f"W={max(ys) - min(ys):.3f} H={max(zs) - min(zs):.3f}"
    )
    print(f"[MATS] hakurei_cedar_tree: {', '.join(sorted(mats))}")
    print(f"[PARTS] trunk/roots=1 branches/twigs=1 foliage_clusters={len(clusters)} roots=5 branches={len(branch_pts)}")
    tpl.validate_and_report(max_tris=TRI_BUDGET)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "hakurei_cedar_tree.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\shared-props\hakurei_cedar_tree.blend"),
    )


if __name__ == "__main__":
    build()
