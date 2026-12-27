"""High-detail Myojin-style Vermilion Torii for Hakurei Shrine (Blender 5.3+)."""

import math
from pathlib import Path
import sys
import bmesh
import bpy
from mathutils import Matrix, Vector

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


def build_curved_beam(
    name: str,
    half_length: float,
    z_center: float,
    profile_yz: list[tuple[float, float]],
    sori_height: float,
    tip_taper: float,
    segments: int,
    mat_name: str,
) -> bpy.types.Object:
    """Sweep a 2D (y, z) cross-section along X with upward Myojin curve (sori)."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []

    for i in range(segments + 1):
        t = (i / segments) * 2.0 - 1.0  # -1 .. +1
        x = t * half_length
        u = abs(t)
        # Smooth upward curve concentrated near the eaves
        z_lift = sori_height * (u ** 2.6)
        # Slight outward flare / tip bevel angle
        slope = math.copysign(sori_height * 2.6 * (u ** 1.6) / max(half_length, 0.01), t)
        angle_y = -math.atan(slope) * 0.65
        scale = 1.0 + tip_taper * (u ** 2)

        ring = []
        for py, pz in profile_yz:
            # Rotate section slightly with beam curvature
            sy = py * scale
            sz = pz * scale
            vx = x - sz * math.sin(angle_y)
            vy = sy
            vz = z_center + z_lift + sz * math.cos(angle_y)
            ring.append(bm.verts.new((vx, vy, vz)))
        rings.append(ring)

    n_prof = len(profile_yz)
    for i in range(segments):
        r0 = rings[i]
        r1 = rings[i + 1]
        for j in range(n_prof):
            jn = (j + 1) % n_prof
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))

    # Cap both ends
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    return create_mesh_object(name, bm, mat_name)


def add_tapered_cylinder(
    name: str,
    p0: Vector,
    p1: Vector,
    r0: float,
    r1: float,
    verts: int,
    mat_name: str,
) -> bpy.types.Object:
    vec = p1 - p0
    length = vec.length
    mid = (p0 + p1) * 0.5
    bpy.ops.mesh.primitive_cone_add(
        vertices=verts,
        radius1=r0,
        radius2=r1,
        depth=length,
        location=mid,
    )
    obj = bpy.context.active_object
    obj.name = name
    rot = Vector((0, 0, 1)).rotation_difference(vec.normalized())
    obj.rotation_euler = rot.to_euler()
    tpl.assign_material(obj, mat_name)
    return obj


def add_box(
    name: str,
    location: tuple[float, float, float],
    dimensions: tuple[float, float, float],
    mat_name: str,
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = dimensions
    tpl.assign_material(obj, mat_name)
    return obj


def build_shimenawa(
    half_span: float,
    z_attach: float,
    sag: float,
    mat_rope: str,
    mat_paper: str,
) -> None:
    """Build curved sacred rope (shimenawa) and 5 folded white shide zigzags."""
    bm = bmesh.new()
    segs_x = 28
    segs_r = 10
    rings: list[list[bmesh.types.BMVert]] = []

    for i in range(segs_x + 1):
        t = (i / segs_x) * 2.0 - 1.0
        x = t * half_span
        z = z_attach - sag * (1.0 - t * t)
        # Thicker in the center, tapering toward the pillars
        radius = 0.045 + 0.085 * math.cos(t * math.pi * 0.5) ** 1.2
        tangent = Vector((1.0, 0.0, (2.0 * sag * t) / half_span)).normalized()
        up = Vector((0.0, 0.0, 1.0))
        side = tangent.cross(up).normalized()
        norm = side.cross(tangent).normalized()

        ring = []
        for j in range(segs_r):
            ang = (j / segs_r) * math.tau + i * 0.35  # subtle twist
            pt = Vector((x, 0.0, z)) + (side * math.cos(ang) + norm * math.sin(ang)) * radius
            ring.append(bm.verts.new(pt))
        rings.append(ring)

    for i in range(segs_x):
        for j in range(segs_r):
            jn = (j + 1) % segs_r
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    create_mesh_object("Shimenawa", bm, mat_rope)

    # 5 folded paper shide firmly connected to the rope with overlapping zigzag folds
    for k, tx in enumerate([-0.62, -0.32, 0.0, 0.32, 0.62]):
        x = tx * half_span
        z_top = z_attach - sag * (1.0 - tx * tx) - 0.04
        # Tie tab anchoring shide directly into shimenawa rope
        add_box(f"ShideTie_{k}", (x, -0.02, z_top + 0.02), (0.045, 0.03, 0.09), mat_paper)
        for seg_idx in range(4):
            dx = (0.028 if seg_idx % 2 == 0 else -0.028)
            dz = -0.075 * seg_idx - 0.055
            add_box(
                f"Shide_{k}_{seg_idx}",
                (x + dx, -0.025, z_top + dz),
                (0.09, 0.014, 0.115),
                mat_paper,
                rotation=(0.0, 0.34 if seg_idx % 2 == 0 else -0.34, 0.0),
            )


def build() -> None:
    tpl.reset_scene()

    pillar_half_base = 2.45
    pillar_half_top = 2.22  # subtle inward batter (korobi) for classic Myojin poise
    pillar_height = 5.55

    for side_idx, sign in enumerate((-1.0, 1.0)):
        bx = sign * pillar_half_base
        tx = sign * pillar_half_top

        # Stone pedestal (Kamebara) - 2 stepped octagonal tiers
        add_tapered_cylinder(
            f"StoneBaseLower_{side_idx}",
            Vector((bx, 0.0, 0.0)),
            Vector((bx, 0.0, 0.32)),
            0.58,
            0.52,
            8,
            "MAT_STONE_DARK",
        )
        add_tapered_cylinder(
            f"StoneBaseUpper_{side_idx}",
            Vector((bx, 0.0, 0.32)),
            Vector((bx, 0.0, 0.54)),
            0.46,
            0.39,
            8,
            "MAT_STONE_LIGHT",
        )
        # Black iron lower wrap (Nemaki)
        add_tapered_cylinder(
            f"Nemaki_{side_idx}",
            Vector((bx, 0.0, 0.52)),
            Vector((bx + (tx - bx) * 0.18, 0.0, 1.25)),
            0.34,
            0.315,
            16,
            "MAT_METAL_IRON",
        )
        # Main vermilion pillar (Hashira)
        add_tapered_cylinder(
            f"Hashira_{side_idx}",
            Vector((bx + (tx - bx) * 0.17, 0.0, 1.22)),
            Vector((tx, 0.0, pillar_height)),
            0.305,
            0.255,
            18,
            "MAT_VERMILION",
        )
        # Iron collar ring at pillar top (Daiwa)
        add_tapered_cylinder(
            f"Daiwa_{side_idx}",
            Vector((tx, 0.0, pillar_height - 0.18)),
            Vector((tx, 0.0, pillar_height + 0.04)),
            0.30,
            0.31,
            18,
            "MAT_METAL_IRON",
        )

    # Lower horizontal tie beam (Nuki) protruding past pillars
    nuki_z = 4.45
    add_box("Nuki", (0.0, 0.0, nuki_z), (6.85, 0.24, 0.34), "MAT_VERMILION")
    # Decorative black wedges (Kusabi) locking Nuki to pillars
    for side_idx, sign in enumerate((-1.0, 1.0)):
        px = sign * (pillar_half_base + (pillar_half_top - pillar_half_base) * (nuki_z / pillar_height))
        add_box(f"Kusabi_{side_idx}", (px, 0.0, nuki_z), (0.78, 0.30, 0.12), "MAT_METAL_IRON")

    # Lower curved crossbeam (Shimaki) - vermilion
    shimaki_profile = [
        (-0.22, -0.15),
        (0.22, -0.15),
        (0.26, 0.14),
        (-0.26, 0.14),
    ]
    build_curved_beam(
        name="Shimaki",
        half_length=3.75,
        z_center=pillar_height + 0.16,
        profile_yz=shimaki_profile,
        sori_height=0.52,
        tip_taper=0.10,
        segments=28,
        mat_name="MAT_VERMILION",
    )

    # Upper curved roof cap (Kasagi) - dark slate/tile with pitched top ridge
    kasagi_profile = [
        (-0.32, -0.05),
        (0.32, -0.05),
        (0.38, 0.10),
        (0.0, 0.26),
        (-0.38, 0.10),
    ]
    build_curved_beam(
        name="Kasagi",
        half_length=4.05,
        z_center=pillar_height + 0.34,
        profile_yz=kasagi_profile,
        sori_height=0.62,
        tip_taper=0.14,
        segments=32,
        mat_name="MAT_ROOF_TILE_DARK",
    )

    # Center strut (Gakuzuka) & shrine nameplate tablet
    add_box("Gakuzuka", (0.0, 0.0, 5.02), (0.28, 0.26, 0.85), "MAT_VERMILION")
    add_box("TabletFrame", (0.0, -0.16, 5.00), (0.68, 0.08, 0.96), "MAT_WOOD_DARK")
    add_box("TabletGoldTrim", (0.0, -0.185, 5.00), (0.58, 0.04, 0.86), "MAT_METAL_BRASS")
    add_box("TabletFace", (0.0, -0.20, 5.00), (0.50, 0.03, 0.78), "MAT_WOOD_DARK")

    # Sacred shimenawa rope + shide
    build_shimenawa(
        half_span=2.05,
        z_attach=nuki_z - 0.16,
        sag=0.38,
        mat_rope="MAT_ROPE_STRAW",
        mat_paper="MAT_CLOTH_WHITE",
    )

    # Apply transforms cleanly
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    tpl.validate_and_report(max_tris=12000)

    repo_root = Path(__file__).resolve().parents[2]
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "hakurei_torii.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\hakurei_torii.blend"),
    )


if __name__ == "__main__":
    build()
