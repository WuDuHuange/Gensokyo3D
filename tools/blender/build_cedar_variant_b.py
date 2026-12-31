"""Wide, gnarled twin-fork ancient cedar variant (cedar_variant_b) — TASK-QUE-005 module A.

Same sculpt language as hakurei_cedar_tree (buttress roots, curved trunk, real
branches with twigs, irregular faceted needle clusters, random.Random(42)) but a
shorter (9.5 m), broader, weathered twin-stem old cedar for mixing into groves.
min_z == 0.0, front faces -Y. Tri budget: <= 1600. No LIGHT anchor.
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

TARGET_HEIGHT = 9.5
TRI_BUDGET = 1600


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
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    sx, sy, sz = size_xyz
    rot = Euler(rot_xyz, "XYZ").to_matrix()
    for v in bm.verts:
        n = 0.78 + rng.random() * 0.44
        m = 0.80 + rng.random() * 0.36
        p = Vector((v.co.x * sx * n, v.co.y * sy * n, v.co.z * sz * m))
        v.co = center + rot @ p
    return create_mesh_object(name, bm, "MAT_LEAF_GREEN")


def build():
    tpl.reset_scene()
    rng = random.Random(42)

    # ---- short thick gnarled trunk (leans slightly) then forks into two stems
    trunk = [
        (Vector((0.00, 0.00, 0.00)), 0.64),
        (Vector((-0.04, 0.03, 0.70)), 0.55),
        (Vector((-0.10, 0.00, 1.70)), 0.47),
        (Vector((-0.02, 0.06, 2.70)), 0.40),
        (Vector((0.02, 0.05, 3.20)), 0.37),
    ]
    stem_a = [
        (Vector((0.04, 0.04, 2.95)), 0.31),
        (Vector((0.42, -0.12, 4.45)), 0.255),
        (Vector((0.82, 0.04, 6.05)), 0.19),
        (Vector((1.08, 0.20, 7.55)), 0.11),
        (Vector((1.20, 0.10, 8.95)), 0.035),
    ]
    stem_b = [
        (Vector((-0.04, 0.05, 2.95)), 0.29),
        (Vector((-0.56, 0.28, 4.25)), 0.235),
        (Vector((-1.06, 0.58, 5.65)), 0.175),
        (Vector((-1.42, 0.72, 7.05)), 0.10),
        (Vector((-1.56, 0.58, 8.20)), 0.030),
    ]

    def path_at(path, z):
        for i in range(len(path) - 1):
            z0, z1 = path[i][0].z, path[i + 1][0].z
            if z <= z1 or i == len(path) - 2:
                t = max(0.0, min(1.0, (z - z0) / (z1 - z0)))
                return path[i][0].lerp(path[i + 1][0], t), path[i][1] + (path[i + 1][1] - path[i][1]) * t
        return path[-1][0], path[-1][1]

    # ---- wood: trunk + 6 heavy buttress roots
    bm_wood = bmesh.new()
    add_tube(bm_wood, [p for p, _ in trunk], [r for _, r in trunk], sides=10)
    for i in range(6):
        ang = 0.10 + i * (math.tau / 6.0) + rng.uniform(-0.18, 0.18)
        d = Vector((math.cos(ang), math.sin(ang), 0.0))
        side = Vector((-d.y, d.x, 0.0))
        pts = [
            Vector((-0.03, 0.0, 1.05)) + d * 0.20,
            d * 0.74 + Vector((-0.02, 0.0, 0.38)) + side * rng.uniform(-0.08, 0.08),
            d * 1.38 + Vector((0.0, 0.0, 0.070)) + side * rng.uniform(-0.10, 0.10),
        ]
        add_tube(bm_wood, pts, [0.24, 0.155, 0.062], sides=5)
    create_mesh_object("CedarVariantB_Trunk", bm_wood, "MAT_WOOD_DARK")

    # ---- two stems
    bm_stem = bmesh.new()
    add_tube(bm_stem, [p for p, _ in stem_a], [r for _, r in stem_a], sides=9)
    add_tube(bm_stem, [p for p, _ in stem_b], [r for _, r in stem_b], sides=9)
    create_mesh_object("CedarVariantB_Stems", bm_stem, "MAT_WOOD_DARK")

    # ---- branches (4 on each stem) + twigs
    bm_branch = bmesh.new()
    # (stem, branch base z, length, azimuth deg)
    branch_defs = [
        ("a", 4.60, 2.75, 200.0),
        ("a", 5.75, 2.55, 65.0),
        ("a", 6.95, 2.15, 285.0),
        ("a", 7.95, 1.55, 130.0),
        ("b", 5.15, 2.65, 15.0),
        ("b", 6.15, 2.35, 150.0),
        ("b", 7.00, 1.90, 250.0),
        ("b", 7.65, 1.35, 330.0),
    ]
    branch_pts = []
    branch_meta = []
    for i, (which, zb, lb, az_deg) in enumerate(branch_defs):
        path = stem_a if which == "a" else stem_b
        az = math.radians(az_deg) + rng.uniform(-0.20, 0.20)
        d = Vector((math.cos(az), math.sin(az), 0.0))
        perp = Vector((-d.y, d.x, 0.0))
        c0, _ = path_at(path, zb)
        rise = (0.10 if i < 4 else 0.16) * lb
        p0 = c0 + d * 0.05
        p1 = p0 + d * (0.40 * lb) + Vector((0.0, 0.0, 0.60 * rise)) + perp * rng.uniform(-0.10, 0.10)
        p2 = p0 + d * (0.76 * lb) + Vector((0.0, 0.0, 1.00 * rise)) + perp * rng.uniform(-0.16, 0.16)
        p3 = p0 + d * (1.00 * lb) + Vector((0.0, 0.0, 0.82 * rise)) + perp * rng.uniform(-0.24, 0.24)
        r0 = 0.125 - 0.005 * i
        add_tube(bm_branch, [p0, p1, p2, p3], [r0, 0.66 * r0, 0.44 * r0, 0.025], sides=5)
        branch_pts.append([p0, p1, p2, p3])
        branch_meta.append((d, perp, zb))

    def branch_point(pts, s):
        if s <= 0.40:
            return pts[0].lerp(pts[1], s / 0.40)
        if s <= 0.76:
            return pts[1].lerp(pts[2], (s - 0.40) / 0.36)
        return pts[2].lerp(pts[3], (s - 0.76) / 0.24)

    clusters = []
    twig_specs = []
    for i, pts in enumerate(branch_pts):
        d, perp, zb = branch_meta[i]
        if i < 4:
            s_slots = [(0.56, 1.02), (0.80, 1.00), (1.00, 0.88)]
        else:
            s_slots = [(0.74, 0.96), (1.00, 0.88)]
        size_f = max(0.72, min(1.25, 1.22 - 0.060 * (zb - 4.5)))
        for s, smul in s_slots:
            bp = branch_point(pts, s)
            off = (
                perp * rng.uniform(-0.34, 0.34)
                + d * rng.uniform(-0.12, 0.28)
                + Vector((0.0, 0.0, rng.uniform(-0.34, 0.02)))
            )
            ctr = bp + off
            sf = size_f * smul * (0.86 + rng.random() * 0.32)
            size = (1.06 * sf, 1.06 * sf, 0.70 * sf)
            rot = (rng.uniform(-0.20, 0.20), rng.uniform(-0.20, 0.20), rng.uniform(0.0, math.tau))
            clusters.append((ctr, size, rot))
            tb = branch_point(pts, max(0.05, s - 0.16))
            to = ctr - (ctr - tb).normalized() * 0.14
            twig_specs.append((tb, to))

    crown = [
        (Vector((1.22, 0.10, 9.10)), (0.92, 0.92, 0.60)),
        (Vector((0.78, -0.30, 8.70)), (0.90, 0.90, 0.58)),
        (Vector((1.62, 0.44, 8.62)), (0.86, 0.86, 0.56)),
        (Vector((-1.62, 0.56, 8.42)), (0.94, 0.92, 0.60)),
        (Vector((-1.10, 0.24, 8.78)), (0.86, 0.86, 0.56)),
    ]
    for c, s in crown:
        rot = (rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14), rng.uniform(0.0, math.tau))
        clusters.append((c, s, rot))

    for tb, to in twig_specs:
        add_tube(bm_branch, [tb, tb.lerp(to, 0.6), to], [0.040, 0.028, 0.018], sides=3)
    create_mesh_object("CedarVariantB_Branches", bm_branch, "MAT_WOOD_DARK")

    for idx, (ctr, size, rot) in enumerate(clusters):
        add_cluster(f"CedarVariantB_Foliage_{idx:02d}", ctr, size, rng, rot)

    # ---- normalise: exact height 9.5, min_z == 0, X/Y bbox centred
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
    factor = TARGET_HEIGHT / (maxz - minz)
    offset = Vector((-(minx + maxx) * 0.5, -(miny + maxy) * 0.5, -minz)) * factor
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        for v in obj.data.vertices:
            v.co = v.co * factor + offset
        obj.data.update()
    print(f"[NORMALISE] scale={factor:.4f} offset=({offset.x:.3f},{offset.y:.3f},{offset.z:.3f})")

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
        f"[BBOX] cedar_variant_b: X[{min(xs):.3f},{max(xs):.3f}] Y[{min(ys):.3f},{max(ys):.3f}] "
        f"Z[{min(zs):.3f},{max(zs):.3f}] -> L={max(xs) - min(xs):.3f} "
        f"W={max(ys) - min(ys):.3f} H={max(zs) - min(zs):.3f}"
    )
    print(f"[MATS] cedar_variant_b: {', '.join(sorted(mats))}")
    print(f"[PARTS] trunk/roots=1 stems=1 branches/twigs=1 foliage_clusters={len(clusters)} roots=6 branches={len(branch_pts)} stems=2")
    tpl.validate_and_report(max_tris=TRI_BUDGET)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "cedar_variant_b.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\shared-props\cedar_variant_b.blend"),
    )


if __name__ == "__main__":
    build()
