"""High-detail Irimoya-zukuri Hakurei Shrine Main Hall (Haiden) for Blender 5.3+."""

import math
from pathlib import Path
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


def add_cylinder(
    name: str,
    location: tuple[float, float, float],
    r1: float,
    r2: float,
    depth: float,
    verts: int,
    mat_name: str,
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cone_add(
        vertices=verts,
        radius1=r1,
        radius2=r2,
        depth=depth,
        location=location,
        rotation=rotation,
    )
    obj = bpy.context.active_object
    obj.name = name
    tpl.assign_material(obj, mat_name)
    return obj


def irimoya_surface_z(
    x: float,
    y: float,
    ridge_half_x: float,
    eave_half_x: float,
    eave_half_y: float,
    z_ridge: float,
    z_eave: float,
) -> float:
    """Compute graceful concave Irimoya roof height with corner upturn (sori)."""
    ax = abs(x)
    ay = abs(y)

    # Distance from ridge line (|x| <= ridge_half_x, y = 0)
    dx = max(0.0, ax - ridge_half_x)
    tx = dx / max(eave_half_x - ridge_half_x, 0.01)
    ty = ay / max(eave_half_y, 0.01)

    # Blended distance parameter u in [0, 1+]
    u = max(tx, ty)
    u_clamped = min(u, 1.15)

    # Graceful concave Japanese roof curve (terimukuri): steeper near ridge, flatter at eaves
    drop_ratio = 1.0 - (1.0 - min(u_clamped, 1.0)) ** 1.55
    z = z_ridge - (z_ridge - z_eave) * drop_ratio

    # Upward corner flare (sori) where both |x| and |y| approach the outer corners
    corner_factor = (min(ax / eave_half_x, 1.0) ** 2.6) * (min(ay / eave_half_y, 1.0) ** 2.0)
    z += 0.58 * corner_factor

    # Subtle upward lift along the far X gable eaves
    z += 0.18 * (min(tx, 1.0) ** 3.0)
    return z


def build_irimoya_roof(
    ridge_half_x: float,
    eave_half_x: float,
    eave_half_y: float,
    z_ridge: float,
    z_eave: float,
    thickness: float,
) -> None:
    """Construct thick curved Irimoya main roof, standing tile ribs, ridge beam, and onigawara."""
    nx = 40
    ny = 28

    bm = bmesh.new()
    top_grid: list[list[bmesh.types.BMVert]] = []
    bot_grid: list[list[bmesh.types.BMVert]] = []

    for ix in range(nx + 1):
        x = -eave_half_x + (ix / nx) * (2.0 * eave_half_x)
        t_row = []
        b_row = []
        for iy in range(ny + 1):
            y = -eave_half_y + (iy / ny) * (2.0 * eave_half_y)
            z = irimoya_surface_z(x, y, ridge_half_x, eave_half_x, eave_half_y, z_ridge, z_eave)
            t_row.append(bm.verts.new((x, y, z)))
            b_row.append(bm.verts.new((x, y, z - thickness)))
        top_grid.append(t_row)
        bot_grid.append(b_row)

    # Top and bottom faces
    for ix in range(nx):
        for iy in range(ny):
            bm.faces.new((top_grid[ix][iy], top_grid[ix + 1][iy], top_grid[ix + 1][iy + 1], top_grid[ix][iy + 1]))
            bm.faces.new((bot_grid[ix][iy], bot_grid[ix][iy + 1], bot_grid[ix + 1][iy + 1], bot_grid[ix + 1][iy]))

    # Perimeter fascia faces
    for ix in range(nx):
        bm.faces.new((bot_grid[ix][0], bot_grid[ix + 1][0], top_grid[ix + 1][0], top_grid[ix][0]))
        bm.faces.new((top_grid[ix][ny], top_grid[ix + 1][ny], bot_grid[ix + 1][ny], bot_grid[ix][ny]))
    for iy in range(ny):
        bm.faces.new((top_grid[0][iy], top_grid[0][iy + 1], bot_grid[0][iy + 1], bot_grid[0][iy]))
        bm.faces.new((bot_grid[nx][iy], bot_grid[nx][iy + 1], top_grid[nx][iy + 1], top_grid[nx][iy]))

    create_mesh_object("MainRoofShell", bm, "MAT_ROOF_TILE_DARK")

    # Main ridge beam (Omune) with slight upward curve at ends
    bm_ridge = bmesh.new()
    segs = 20
    r_rings = []
    prof = [(-0.24, -0.05), (0.24, -0.05), (0.20, 0.34), (0.0, 0.44), (-0.20, 0.34)]
    for i in range(segs + 1):
        t = (i / segs) * 2.0 - 1.0
        x = t * (ridge_half_x + 0.35)
        z = z_ridge + 0.14 * (abs(t) ** 2.5)
        ring = [bm_ridge.verts.new((x, py, z + pz)) for (py, pz) in prof]
        r_rings.append(ring)
    for i in range(segs):
        for j in range(len(prof)):
            jn = (j + 1) % len(prof)
            bm_ridge.faces.new((r_rings[i][j], r_rings[i + 1][j], r_rings[i + 1][jn], r_rings[i][jn]))
    bm_ridge.faces.new(list(reversed(r_rings[0])))
    bm_ridge.faces.new(r_rings[-1])
    create_mesh_object("MainRidgeBeam", bm_ridge, "MAT_ROOF_TILE_DARK")

    # Onigawara end ornaments with brass crest
    for side_idx, sign in enumerate((-1.0, 1.0)):
        ox = sign * (ridge_half_x + 0.42)
        oz = z_ridge + 0.38
        add_box(f"Onigawara_{side_idx}", (ox, 0.0, oz), (0.18, 0.56, 0.66), "MAT_ROOF_TILE_DARK")
        add_cylinder(
            f"OnigawaraCrest_{side_idx}",
            (ox + sign * 0.10, 0.0, oz + 0.05),
            0.14,
            0.14,
            0.05,
            12,
            "MAT_METAL_BRASS",
            rotation=(0.0, math.pi * 0.5, 0.0),
        )

    # Diagonal hip ridges (Kudarimune) seated tightly into the curved roof surface
    for cx_sign in (-1.0, 1.0):
        for cy_sign in (-1.0, 1.0):
            bm_hip = bmesh.new()
            h_rings = []
            h_segs = 20
            for i in range(h_segs + 1):
                s = i / h_segs
                x = cx_sign * (ridge_half_x + s * (eave_half_x - ridge_half_x))
                y = cy_sign * (s * eave_half_y)
                z = irimoya_surface_z(x, y, ridge_half_x, eave_half_x, eave_half_y, z_ridge, z_eave)
                p_off = Vector((-cy_sign, cx_sign, 0.0)).normalized()
                ring = [
                    bm_hip.verts.new(Vector((x, y, z)) - p_off * 0.12 + Vector((0, 0, -0.16))),
                    bm_hip.verts.new(Vector((x, y, z)) + p_off * 0.12 + Vector((0, 0, -0.16))),
                    bm_hip.verts.new(Vector((x, y, z)) + p_off * 0.08 + Vector((0, 0, 0.13))),
                    bm_hip.verts.new(Vector((x, y, z)) - p_off * 0.08 + Vector((0, 0, 0.13))),
                ]
                h_rings.append(ring)
            for i in range(h_segs):
                for j in range(4):
                    jn = (j + 1) % 4
                    bm_hip.faces.new((h_rings[i][j], h_rings[i + 1][j], h_rings[i + 1][jn], h_rings[i][jn]))
            bm_hip.faces.new(list(reversed(h_rings[0])))
            bm_hip.faces.new(h_rings[-1])
            create_mesh_object(f"HipRidge_{int(cx_sign)}_{int(cy_sign)}", bm_hip, "MAT_ROOF_TILE_DARK")

    # Exposed eave rafters (Taruki) cleanly tucked beneath front and back eaves
    for y_sign in (-1.0, 1.0):
        rafter_y = y_sign * (eave_half_y - 0.95)
        for ix in range(-11, 12):
            rx = ix * 0.52
            if abs(rx) > eave_half_x - 0.85:
                continue
            z_inner = irimoya_surface_z(rx, y_sign * (eave_half_y - 1.75), ridge_half_x, eave_half_x, eave_half_y, z_ridge, z_eave) - thickness - 0.09
            z_outer = irimoya_surface_z(rx, y_sign * (eave_half_y - 0.15), ridge_half_x, eave_half_x, eave_half_y, z_ridge, z_eave) - thickness - 0.09
            slope = math.atan2(z_outer - z_inner, 1.60)
            add_box(
                f"Rafter_{int(y_sign)}_{ix}",
                (rx, rafter_y, (z_inner + z_outer) * 0.5),
                (0.08, 1.55, 0.08),
                "MAT_WOOD_WARM",
                rotation=(y_sign * slope, 0.0, 0.0),
            )

    # Subtle decorative roof tile ribs running down front/back slopes
    for y_sign in (-1.0, 1.0):
        for ix in range(-9, 10):
            rx = ix * 0.58
            if abs(rx) > ridge_half_x - 0.2:
                continue
            bm_rib = bmesh.new()
            rib_rings = []
            r_segs = 10
            for k in range(r_segs + 1):
                s = k / r_segs
                ry = y_sign * (0.22 + s * (eave_half_y - 0.30))
                rz = irimoya_surface_z(rx, ry, ridge_half_x, eave_half_x, eave_half_y, z_ridge, z_eave)
                rib_rings.append([
                    bm_rib.verts.new((rx - 0.032, ry, rz - 0.04)),
                    bm_rib.verts.new((rx + 0.032, ry, rz - 0.04)),
                    bm_rib.verts.new((rx + 0.024, ry, rz + 0.045)),
                    bm_rib.verts.new((rx - 0.024, ry, rz + 0.045)),
                ])
            for k in range(r_segs):
                for j in range(4):
                    jn = (j + 1) % 4
                    bm_rib.faces.new((rib_rings[k][j], rib_rings[k + 1][j], rib_rings[k + 1][jn], rib_rings[k][jn]))
            create_mesh_object(f"TileRib_{int(y_sign)}_{ix}", bm_rib, "MAT_ROOF_TILE_DARK")


def build_kohai_canopy(front_y: float, z_eave: float) -> None:
    """Build front entrance portico canopy (Kohai) with pillars, curved roof, bell, rope, and lanterns."""
    canopy_half_x = 2.65
    canopy_y0 = front_y + 0.15
    canopy_y1 = front_y - 2.35
    z_top = z_eave + 0.35
    z_front = z_eave - 0.55

    # Curved Kohai roof shell
    bm = bmesh.new()
    nx, ny = 14, 10
    top_g, bot_g = [], []
    for ix in range(nx + 1):
        tx = (ix / nx) * 2.0 - 1.0
        x = tx * canopy_half_x
        t_row, b_row = [], []
        for iy in range(ny + 1):
            s = iy / ny  # 0 at hall, 1 at front eave
            y = canopy_y0 + (canopy_y1 - canopy_y0) * s
            z = z_top - (z_top - z_front) * (s ** 0.78) + 0.18 * (abs(tx) ** 2.4) * (s ** 1.5)
            t_row.append(bm.verts.new((x, y, z)))
            b_row.append(bm.verts.new((x, y, z - 0.18)))
        top_g.append(t_row)
        bot_g.append(b_row)

    for ix in range(nx):
        for iy in range(ny):
            bm.faces.new((top_g[ix][iy], top_g[ix + 1][iy], top_g[ix + 1][iy + 1], top_g[ix][iy + 1]))
            bm.faces.new((bot_g[ix][iy], bot_g[ix][iy + 1], bot_g[ix + 1][iy + 1], bot_g[ix + 1][iy]))
    for ix in range(nx):
        bm.faces.new((bot_g[ix][0], bot_g[ix + 1][0], top_g[ix + 1][0], top_g[ix][0]))
        bm.faces.new((top_g[ix][ny], top_g[ix + 1][ny], bot_g[ix + 1][ny], bot_g[ix][ny]))
    for iy in range(ny):
        bm.faces.new((top_g[0][iy], top_g[0][iy + 1], bot_g[0][iy + 1], bot_g[0][iy]))
        bm.faces.new((bot_g[nx][iy], bot_g[nx][iy + 1], top_g[nx][iy + 1], top_g[nx][iy]))
    create_mesh_object("KohaiRoof", bm, "MAT_ROOF_TILE_DARK")

    # Two front portico pillars resting on stone plinths (seamlessly supporting Kohai roof)
    pillar_y = canopy_y1 + 0.45
    # Compute exact roof underside height at pillar_y so bracket seats tightly into the roof
    s_pillar = (pillar_y - canopy_y0) / (canopy_y1 - canopy_y0)
    z_roof_at_pillar_bot = (z_top - (z_top - z_front) * (s_pillar ** 0.78)) - 0.16
    for idx, sign in enumerate((-1.0, 1.0)):
        px = sign * 1.85
        add_box(f"KohaiStoneBase_{idx}", (px, pillar_y, 0.14), (0.50, 0.50, 0.28), "MAT_STONE_DARK")
        pillar_h = z_roof_at_pillar_bot - 0.26
        add_box(f"KohaiPillar_{idx}", (px, pillar_y, 0.26 + pillar_h * 0.5), (0.28, 0.28, pillar_h), "MAT_WOOD_DARK")
        # Decorative beam bracket (Masugumi) firmly embedded into roof underside
        add_box(f"KohaiBracket_{idx}", (px, pillar_y, z_roof_at_pillar_bot - 0.04), (0.46, 0.46, 0.28), "MAT_WOOD_WARM")
        # Horizontal tie beam connecting front Kohai pillar back into the main hall wall
        tie_len = abs(front_y - pillar_y) + 0.70
        add_box(f"KohaiTieBeam_{idx}", (px, (front_y + pillar_y) * 0.5 + 0.25, z_roof_at_pillar_bot - 0.22), (0.20, tie_len, 0.24), "MAT_WOOD_DARK")

    # Cross tie beam (Koryo)
    koryo_z = z_roof_at_pillar_bot - 0.26
    add_box("KohaiKoryo", (0.0, pillar_y, koryo_z), (4.15, 0.26, 0.34), "MAT_WOOD_WARM")

    # Sacred Shimenawa + Brass Bell (Suzu) + Red/White Pull Rope firmly anchored to Koryo
    bm_rope = bmesh.new()
    segs = 20
    rings = []
    for i in range(segs + 1):
        t = (i / segs) * 2.0 - 1.0
        x = t * 1.78
        z = (koryo_z - 0.16) - 0.24 * (1.0 - t * t)
        r = 0.04 + 0.065 * math.cos(t * math.pi * 0.5)
        ring = []
        for j in range(8):
            ang = (j / 8) * math.tau
            ring.append(bm_rope.verts.new((x, pillar_y - 0.04 + math.cos(ang) * r, z + math.sin(ang) * r)))
        rings.append(ring)
    for i in range(segs):
        for j in range(8):
            jn = (j + 1) % 8
            bm_rope.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
    bm_rope.faces.new(list(reversed(rings[0])))
    bm_rope.faces.new(rings[-1])
    create_mesh_object("KohaiShimenawa", bm_rope, "MAT_ROPE_STRAW")

    # Iron hanging rod + large brass bell (Suzu) anchored directly into Koryo beam
    bell_z = koryo_z - 0.38
    add_cylinder("BellHangerRod", (0.0, pillar_y + 0.12, koryo_z - 0.16), 0.025, 0.025, 0.28, 8, "MAT_METAL_IRON")
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.22, location=(0.0, pillar_y + 0.12, bell_z))
    bell = bpy.context.active_object
    bell.name = "ShrineBell"
    tpl.assign_material(bell, "MAT_METAL_BRASS")

    # Braided pull rope (Suzuo) directly connected to bell bottom
    for k in range(6):
        z_seg = (bell_z - 0.22) - k * 0.14
        mat = "MAT_CLOTH_RED" if k % 2 == 0 else "MAT_CLOTH_WHITE"
        add_cylinder(f"BellRope_{k}", (0.0, pillar_y + 0.12, z_seg), 0.055, 0.055, 0.16, 8, mat)
    add_cylinder("BellRopeTassel", (0.0, pillar_y + 0.12, (bell_z - 0.22) - 6 * 0.14), 0.08, 0.03, 0.16, 8, "MAT_CLOTH_RED")

    # Two hanging porch paper lanterns (Tsuridoro) suspended firmly from Koryo beam
    for idx, sign in enumerate((-1.0, 1.0)):
        lx = sign * 1.42
        ly = pillar_y + 0.10
        lz = koryo_z - 0.62
        chain_len = (koryo_z - 0.05) - (lz + 0.16)
        add_cylinder(f"LanternChain_{idx}", (lx, ly, lz + 0.16 + chain_len * 0.5), 0.018, 0.018, chain_len + 0.08, 6, "MAT_METAL_IRON")
        add_cylinder(f"LanternCapTop_{idx}", (lx, ly, lz + 0.17), 0.22, 0.10, 0.10, 8, "MAT_METAL_IRON")
        add_cylinder(f"LanternPaper_{idx}", (lx, ly, lz - 0.02), 0.16, 0.16, 0.34, 8, "MAT_LANTERN_PAPER")
        add_cylinder(f"LanternCapBot_{idx}", (lx, ly, lz - 0.20), 0.14, 0.18, 0.07, 8, "MAT_METAL_IRON")
        tpl.add_light_anchor(f"LIGHT_PORCH_{idx}", (lx, ly, lz - 0.02))


def build_saisenbako(y_pos: float, z_floor: float) -> None:
    """Build iconic Hakurei Shrine wooden donation box (Saisenbako)."""
    # Main tapered wooden chest
    add_box("SaisenbakoBody", (0.0, y_pos, z_floor + 0.44), (1.75, 0.88, 0.88), "MAT_WOOD_WARM")
    # Dark corner reinforcement frames
    add_box("SaisenbakoBase", (0.0, y_pos, z_floor + 0.06), (1.84, 0.96, 0.12), "MAT_WOOD_DARK")
    add_box("SaisenbakoRim", (0.0, y_pos, z_floor + 0.88), (1.88, 0.98, 0.09), "MAT_WOOD_DARK")
    # Slotted coin grate bars across top
    for i in range(-3, 4):
        add_box(f"SaisenbakoBar_{i}", (0.0, y_pos + i * 0.11, z_floor + 0.93), (1.70, 0.045, 0.05), "MAT_WOOD_AGED")
    # Brass corner brackets on front face
    for sx in (-1.0, 1.0):
        add_box(f"SaisenbakoTrim_{int(sx)}", (sx * 0.82, y_pos - 0.45, z_floor + 0.44), (0.08, 0.03, 0.72), "MAT_METAL_BRASS")


def build() -> None:
    tpl.reset_scene()

    # 1. Stepped stone foundation platform (Kidan)
    add_box("StoneFoundationLower", (0.0, 0.3, 0.22), (11.6, 8.2, 0.44), "MAT_STONE_DARK")
    add_box("StoneFoundationUpper", (0.0, 0.3, 0.56), (10.9, 7.5, 0.24), "MAT_STONE_LIGHT")

    # 2. Elevated wooden veranda (Engawa)
    z_floor = 1.02
    add_box("VerandaDeck", (0.0, 0.15, z_floor - 0.09), (10.6, 7.2, 0.18), "MAT_WOOD_WARM")
    # Veranda support posts (Tsuka)
    for ix in (-4.8, -3.2, -1.6, 0.0, 1.6, 3.2, 4.8):
        for iy in (-3.25, 3.55):
            add_box(f"VerandaPost_{ix}_{iy}", (ix, iy, 0.80), (0.18, 0.18, 0.28), "MAT_WOOD_DARK")

    # 3. Vermilion veranda railings (Koran) with brass Giboshi finials
    rail_z = z_floor + 0.56
    # Front left and right railings (leaving 2.9m center entrance open for stairs)
    for idx, sign in enumerate((-1.0, 1.0)):
        rx_center = sign * 3.35
        add_box(f"FrontRailTop_{idx}", (rx_center, -3.32, rail_z), (3.85, 0.11, 0.10), "MAT_VERMILION")
        add_box(f"FrontRailMid_{idx}", (rx_center, -3.32, rail_z - 0.24), (3.85, 0.08, 0.08), "MAT_VERMILION")
        for px in (sign * 1.48, sign * 3.35, sign * 5.20):
            add_box(f"FrontRailPost_{px}", (px, -3.32, z_floor + 0.32), (0.12, 0.12, 0.64), "MAT_VERMILION")
            add_cylinder(f"Giboshi_F_{px}", (px, -3.32, z_floor + 0.70), 0.075, 0.03, 0.14, 10, "MAT_METAL_BRASS")

        # Left and right side railings
        sx = sign * 5.20
        add_box(f"SideRailTop_{idx}", (sx, 0.15, rail_z), (0.11, 6.95, 0.10), "MAT_VERMILION")
        add_box(f"SideRailMid_{idx}", (sx, 0.15, rail_z - 0.24), (0.08, 6.95, 0.08), "MAT_VERMILION")
        for py in (-1.2, 1.2, 3.58):
            add_box(f"SideRailPost_{idx}_{py}", (sx, py, z_floor + 0.32), (0.12, 0.12, 0.64), "MAT_VERMILION")
            add_cylinder(f"Giboshi_S_{idx}_{py}", (sx, py, z_floor + 0.70), 0.075, 0.03, 0.14, 10, "MAT_METAL_BRASS")

    # 4. Wide wooden front stairs (Kizahashi) grounded flush on z=0 + solid cheek walls
    num_steps = 5
    step_h = z_floor / num_steps
    for i in range(num_steps):
        # Solid step block all the way down to z=0 so no gap appears underneath from side views
        h_total = (i + 1) * step_h
        step_y = -4.95 + i * 0.34
        add_box(f"FrontStep_{i}", (0.0, step_y, h_total * 0.5), (2.75, 0.38, h_total), "MAT_WOOD_AGED")
    for idx, sign in enumerate((-1.0, 1.0)):
        add_box(
            f"StairCheek_{idx}",
            (sign * 1.45, -4.22, z_floor * 0.62),
            (0.14, 2.05, 0.28),
            "MAT_VERMILION",
            rotation=(0.48, 0.0, 0.0),
        )
        add_box(f"StairNewel_{idx}", (sign * 1.45, -5.12, 0.45), (0.16, 0.16, 0.90), "MAT_VERMILION")
        add_cylinder(f"StairGiboshi_{idx}", (sign * 1.45, -5.12, 0.95), 0.08, 0.03, 0.15, 10, "MAT_METAL_BRASS")

    # 5. Main Hall structural walls, dark timber columns, shoji doors & lattice windows
    hall_w = 8.4
    hall_d = 5.2
    hall_y = 0.65
    wall_h = 3.35
    wall_z_center = z_floor + wall_h * 0.5

    # Core plaster wall volume
    add_box("HallCoreWalls", (0.0, hall_y, wall_z_center), (hall_w, hall_d, wall_h), "MAT_PLASTER_WHITE")

    # Dark timber structural columns & horizontal beams (Nageshi)
    col_xs = (-4.2, -2.1, 0.0, 2.1, 4.2)
    col_ys = (hall_y - hall_d * 0.5, hall_y, hall_y + hall_d * 0.5)
    for cx in col_xs:
        for cy in col_ys:
            if abs(cx) < 4.0 and abs(cy - hall_y) < 0.1:
                continue
            add_box(f"HallCol_{cx}_{cy}", (cx, cy, wall_z_center), (0.24, 0.24, wall_h + 0.1), "MAT_WOOD_DARK")

    # Perimeter horizontal beams
    for bz in (z_floor + 0.12, z_floor + 2.45, z_floor + wall_h - 0.12):
        add_box(f"BeamFront_{bz:.2f}", (0.0, hall_y - hall_d * 0.5 - 0.04, bz), (hall_w + 0.28, 0.16, 0.18), "MAT_WOOD_DARK")
        add_box(f"BeamBack_{bz:.2f}", (0.0, hall_y + hall_d * 0.5 + 0.04, bz), (hall_w + 0.28, 0.16, 0.18), "MAT_WOOD_DARK")
        add_box(f"BeamLeft_{bz:.2f}", (-hall_w * 0.5 - 0.04, hall_y, bz), (0.16, hall_d + 0.28, 0.18), "MAT_WOOD_DARK")
        add_box(f"BeamRight_{bz:.2f}", (hall_w * 0.5 + 0.04, hall_y, bz), (0.16, hall_d + 0.28, 0.18), "MAT_WOOD_DARK")

    # Front shoji sliding doors (central 3 bays) with warm glowing paper & wooden lattice
    front_wall_y = hall_y - hall_d * 0.5
    add_box("ShojiGlowPanel", (0.0, front_wall_y - 0.04, z_floor + 1.25), (3.95, 0.06, 2.25), "MAT_LANTERN_PAPER")
    for vx in (-1.95, -1.30, -0.65, 0.0, 0.65, 1.30, 1.95):
        add_box(f"ShojiMuntinV_{vx}", (vx, front_wall_y - 0.08, z_floor + 1.25), (0.055, 0.05, 2.28), "MAT_WOOD_WARM")
    for hz in (0.45, 0.90, 1.35, 1.80, 2.25):
        add_box(f"ShojiMuntinH_{hz}", (0.0, front_wall_y - 0.08, z_floor + hz), (4.00, 0.05, 0.045), "MAT_WOOD_WARM")

    # Side lattice windows (Renji-mado)
    for sign in (-1.0, 1.0):
        wx = sign * (hall_w * 0.5 + 0.05)
        add_box(f"SideWindowFrame_{int(sign)}", (wx, hall_y, z_floor + 1.65), (0.08, 2.2, 1.25), "MAT_WOOD_DARK")
        add_box(f"SideWindowPaper_{int(sign)}", (wx, hall_y, z_floor + 1.65), (0.05, 2.0, 1.08), "MAT_LANTERN_PAPER")
        for k in range(-4, 5):
            add_box(f"SideWindowBar_{int(sign)}_{k}", (wx + sign * 0.03, hall_y + k * 0.22, z_floor + 1.65), (0.04, 0.04, 1.12), "MAT_WOOD_WARM")

    # 6. Under-eave collar beam sealing walls into the roof + Iconic Irimoya-zukuri curved roof
    z_eave = z_floor + wall_h + 0.10
    add_box("UnderEaveCollar", (0.0, hall_y, z_floor + wall_h + 0.18), (hall_w + 0.55, hall_d + 0.55, 0.46), "MAT_WOOD_DARK")
    build_irimoya_roof(
        ridge_half_x=4.15,
        eave_half_x=6.85,
        eave_half_y=4.85,
        z_ridge=z_eave + 3.45,
        z_eave=z_eave,
        thickness=0.26,
    )

    # 7. Front portico canopy (Kohai), bell, shimenawa, and hanging night lanterns
    build_kohai_canopy(front_y=front_wall_y - 0.65, z_eave=z_eave - 0.10)

    # 8. Donation box (Saisenbako) placed right in front of the shoji entrance
    build_saisenbako(y_pos=front_wall_y - 0.95, z_floor=z_floor)

    # Interior warm night glow anchor
    tpl.add_light_anchor("LIGHT_HALL_INTERIOR", (0.0, front_wall_y - 0.35, z_floor + 1.75))

    # Apply transforms cleanly
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    tpl.validate_and_report(max_tris=35000)

    repo_root = Path(__file__).resolve().parents[2]
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "hakurei_shrine_hall.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\hakurei_shrine_hall.blend"),
    )


if __name__ == "__main__":
    build()
