"""Single-storey eave-veranda teahouse / sweet shop (machiya_teahouse) — TASK-QUE-005 module B.

Low, friendly one-storey building (~4.6 m total height): wide front engawa deck
with a long wooden bench and red cushions, plain-wood shoji lattice doors, bamboo
blinds (sudare) on the side bays + red noren over the centre bay, warm-wood lower
facade with white plaster walls, a deep tiled eave carried on four veranda posts,
3D roof tile ribs, and one hanging paper lantern carrying LIGHT_MACHIYA.

Front faces -Y, min_z == 0.0, footprint width 6.40 m. Tri budget: <= 2400.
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

FOOT_W = 6.4
TRI_BUDGET = 2400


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


def add_cyl(name, verts, radius, depth, center, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=center)
    return _register(bpy.context.active_object, name, mat)


def add_slope(
    prefix,
    width_x,
    ridge_y,
    ridge_z,
    eave_y,
    eave_z,
    thick,
    rib_w=0.09,
    rib_h=0.05,
    rib_spacing=0.30,
    rib_margin=0.16,
    rib_embed=0.012,
    rib_inset=0.08,
    mat="MAT_ROOF_TILE_DARK",
):
    run = abs(eave_y - ridge_y)
    rise = ridge_z - eave_z
    p = math.atan2(rise, run)
    cp, sp = math.cos(p), math.sin(p)
    L = math.hypot(run, rise)
    sy = -1.0 if eave_y < ridge_y else 1.0
    rot = (p if sy < 0 else -p, 0.0, 0.0)
    s0, s1 = -0.03, L + 0.06
    length = s1 - s0
    s_mid = 0.5 * (s0 + s1)
    n = Vector((0.0, sy * sp, cp))
    base = Vector((0.0, ridge_y + sy * cp * s_mid, ridge_z - sp * s_mid)) + n * (thick * 0.5)
    add_box(f"{prefix}_Slab", (width_x, length, thick), base, mat, rot)
    usable = width_x - 2.0 * rib_margin
    count = max(2, int(round(usable / rib_spacing)) + 1)
    actual = usable / (count - 1)
    rib_len = length - rib_inset
    rib_center = base + n * (thick * 0.5 + rib_h * 0.5 - rib_embed)
    for k in range(count):
        x = -usable * 0.5 + k * actual
        add_box(f"{prefix}_Rib_{k:02d}", (rib_w, rib_len, rib_h), (x, rib_center.y, rib_center.z), mat, rot)
    ridge_top = ridge_z - sp * s0 + cp * (thick + rib_h)
    print(f"[ROOF] {prefix}: pitch={math.degrees(p):.3f}deg run={run:.3f} rise={rise:.3f} ribs/slope={count} ridge_top={ridge_top:.3f}")
    return ridge_top


def add_gable(name, xo, thick, y0, y1, z_base, ridge_y, z_apex, mat):
    sign = 1.0 if xo > 0 else -1.0
    xi = xo - sign * thick
    bm = bmesh.new()
    vo = [bm.verts.new((xo, y0, z_base)), bm.verts.new((xo, y1, z_base)), bm.verts.new((xo, ridge_y, z_apex))]
    vi = [bm.verts.new((xi, y0, z_base)), bm.verts.new((xi, y1, z_base)), bm.verts.new((xi, ridge_y, z_apex))]
    bm.faces.new(vo)
    bm.faces.new(list(reversed(vi)))
    bm.faces.new((vo[0], vo[1], vi[1], vi[0]))
    bm.faces.new((vo[1], vo[2], vi[2], vi[1]))
    bm.faces.new((vo[2], vo[0], vi[0], vi[2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    tpl.assign_material(obj, mat)
    return obj


def apply_rot_scale():
    bpy.ops.object.select_all(action="DESELECT")
    active = None
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            obj.select_set(True)
            if active is None:
                active = obj
    bpy.context.view_layer.objects.active = active
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)


def report_bounds(label):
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


def build():
    tpl.reset_scene()

    # ---------------- plinth (6.40 wide) + step ----------------
    add_box("Tea_Plinth", (6.4, 5.45, 0.22), (0.0, -0.375, 0.11), "MAT_STONE_DARK")       # y -3.10..2.35
    add_box("Tea_Step", (1.5, 0.38, 0.12), (0.0, -3.29, 0.06), "MAT_STONE_LIGHT")        # y -3.48..-3.10

    # Roof: symmetric gable, ridge underside 4.28, eave underside 2.62 at |y| = 3.35
    ridge_z, eave_z, eave_y = 4.28, 2.62, 3.35
    tan_p = (ridge_z - eave_z) / eave_y
    wall_top = ridge_z - tan_p * 1.95   # underside where it meets body wall (y = ±1.95)
    body_h = wall_top - 0.22
    print(f"[WALL] wall_top={wall_top:.4f} body_h={body_h:.4f} pitch={math.degrees(math.atan(tan_p)):.3f}deg")

    add_box("Tea_Body", (5.9, 3.9, body_h), (0.0, 0.0, 0.22 + body_h * 0.5), "MAT_PLASTER_WHITE")
    # warm wood lower facade cladding (front face y = -2.01)
    add_box("Tea_FrontCladding", (5.94, 0.06, 1.10), (0.0, -1.98, 0.77), "MAT_WOOD_WARM")

    # front timber posts + top beam (front faces: posts -2.12, beam -2.14)
    for i, px in enumerate((-2.925, -0.98, 0.98, 2.925)):
        add_box(f"Tea_FrontPost_{i}", (0.15, 0.20, body_h), (px, -2.02, 0.22 + body_h * 0.5), "MAT_WOOD_DARK")
    add_box("Tea_FrontBeam", (6.06, 0.22, 0.20), (0.0, -2.03, wall_top - 0.10), "MAT_WOOD_DARK")

    # ---------------- three bays of plain-wood shoji lattice doors ----------------
    bay_specs = [(-1.9525, 1.795), (0.0, 1.81), (1.9525, 1.795)]
    door_zc, door_h = 1.545, 2.05
    for bi, (bx, bw) in enumerate(bay_specs):
        pw = bw - 0.10
        add_box(f"Tea_ShojiPane_{bi}", (pw, 0.05, door_h), (bx, -2.035, door_zc), "MAT_LANTERN_PAPER")
        for k, dx in enumerate((-0.42, 0.0, 0.42)):
            add_box(f"Tea_ShojiBarV_{bi}_{k}", (0.05, 0.045, door_h + 0.02), (bx + dx, -2.085, door_zc), "MAT_WOOD_WARM")
        for k, dz in enumerate((-0.66, 0.66)):
            add_box(f"Tea_ShojiBarH_{bi}_{k}", (pw + 0.02, 0.045, 0.05), (bx, -2.085, door_zc + dz), "MAT_WOOD_WARM")
        for k, dz in enumerate((-0.99, 0.99)):
            add_box(f"Tea_ShojiRail_{bi}_{k}", (bw, 0.07, 0.07), (bx, -2.07, door_zc + dz), "MAT_WOOD_WARM")

    # ---------------- engawa deck (5 planks) + skirt + support ----------------
    y0, y1, n_boards, gap, bt = -3.05, -1.95, 5, 0.012, 0.09
    bw_board = ((y1 - y0) - gap * (n_boards - 1)) / n_boards
    for k in range(n_boards):
        yc = y0 + bw_board * 0.5 + k * (bw_board + gap)
        add_box(f"Tea_DeckBoard_{k}", (6.0, bw_board, bt), (0.0, yc, 0.42 - bt * 0.5), "MAT_WOOD_AGED")
    add_box("Tea_DeckSkirt", (6.0, 0.08, 0.12), (0.0, -3.08, 0.33), "MAT_WOOD_AGED")

    # ---------------- long wooden bench + two red cushions ----------------
    add_box("Tea_BenchSeat", (3.8, 0.44, 0.07), (0.0, -2.32, 0.825), "MAT_WOOD_WARM")
    for i, (lx, ly) in enumerate(((-1.65, -2.32), (-0.55, -2.32), (0.55, -2.32), (1.65, -2.32))):
        add_box(f"Tea_BenchLeg_{i}", (0.10, 0.36, 0.37), (lx, ly, 0.605), "MAT_WOOD_DARK")
    for i, cx in enumerate((-0.95, 0.95)):
        add_box(f"Tea_Cushion_{i}", (0.46, 0.40, 0.045), (cx, -2.32, 0.8825), "MAT_CLOTH_RED")

    # ---------------- main roof (2 slopes + 3D ribs + ridge cap) ----------------
    ridge_top = add_slope("TeaRoofFront", 6.56, 0.0, ridge_z, -eave_y, eave_z, 0.12, rib_h=0.05)
    add_slope("TeaRoofBack", 6.56, 0.0, ridge_z, eave_y, eave_z, 0.12, rib_h=0.05)
    cap_h = 0.28
    cap_z = 4.60 - cap_h * 0.5
    add_box("Tea_RidgeCap", (6.64, 0.40, cap_h), (0.0, 0.0, cap_z), "MAT_ROOF_TILE_DARK")
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"Tea_RidgeEnd_{i}", (0.20, 0.46, cap_h), (3.28 * sx, 0.0, cap_z), "MAT_ROOF_TILE_DARK")
    print(f"[RIDGE] ridge_top_ribs={ridge_top:.3f} cap_top={4.60:.3f}")

    # gable walls
    for i, sx in enumerate((-1.0, 1.0)):
        add_gable(f"Tea_Gable_{i}", 2.95 * sx, 0.14, -1.95, 1.95, wall_top, 0.0, ridge_z - 0.02, "MAT_PLASTER_WHITE")

    # ---------------- veranda roof posts (deck -> eave underside) ----------------
    eave_post_y = -2.98
    under_post = ridge_z - tan_p * abs(eave_post_y)
    post_h = under_post - 0.42
    for i, px in enumerate((-2.85, -0.98, 0.98, 2.85)):
        add_box(f"Tea_VerandaPost_{i}", (0.12, 0.12, post_h), (px, eave_post_y, 0.42 + post_h * 0.5), "MAT_WOOD_DARK")
    print(f"[POST] veranda posts top={under_post:.3f} height={post_h:.3f}")

    # ---------------- exposed rafters under the front eave ----------------
    p_roof = math.atan(tan_p)
    cp, sp = math.cos(p_roof), math.sin(p_roof)
    L_roof = math.hypot(eave_y, ridge_z - eave_z)
    s_a, s_b = 2.15, L_roof + 0.02
    s_mid = 0.5 * (s_a + s_b)
    r_mid_y = -cp * s_mid
    r_mid_z = ridge_z - sp * s_mid
    off = 0.06 + 0.04 - 0.01  # slab half thickness + rafter half height - 1 cm embed
    r_cy = r_mid_y + sp * off
    r_cz = r_mid_z - cp * off
    for k in range(11):
        rx = -2.9 + k * 0.58
        add_box(f"Tea_Rafter_{k}", (0.07, s_b - s_a, 0.08), (rx, r_cy, r_cz), "MAT_WOOD_DARK", rot=(p_roof, 0.0, 0.0))

    # ---------------- hanging pole (spanned between veranda posts) + bamboo blinds (side bays) + red noren (centre) ----------------
    pole_y, pole_z = -2.90, 2.58
    add_box("Tea_HangPole", (6.0, 0.05, 0.05), (0.0, pole_y, pole_z), "MAT_WOOD_AGED")
    for bi, bx in enumerate((-1.9525, 1.9525)):
        for k in range(5):
            sz = 2.50 - k * 0.11
            add_box(f"Tea_Blind_{bi}_{k}", (1.70, 0.02, 0.055), (bx, pole_y, sz), "MAT_ROPE_STRAW")
    for i, nx in enumerate((-0.58, 0.0, 0.58)):
        add_box(f"Tea_Noren_{i}", (0.56, 0.025, 0.50), (nx, pole_y, pole_z - 0.025 - 0.25), "MAT_CLOTH_RED")

    # ---------------- hanging paper lantern + LIGHT_MACHIYA anchor ----------------
    lx, ly = -2.55, -2.80
    under_z = ridge_z - tan_p * abs(ly)
    cord_len = 0.32
    cord_bottom = under_z + 0.02 - cord_len
    add_box("Tea_LanternCord", (0.035, 0.035, cord_len), (lx, ly, under_z + 0.02 - cord_len * 0.5), "MAT_METAL_IRON")
    cap_top_c = cord_bottom - 0.025
    add_cyl("Tea_LanternTop", 8, 0.11, 0.06, (lx, ly, cap_top_c), "MAT_METAL_IRON")
    body_top = cap_top_c - 0.02
    body_c = body_top - 0.19
    add_cyl("Tea_LanternBody", 10, 0.16, 0.38, (lx, ly, body_c), "MAT_LANTERN_PAPER")
    add_cyl("Tea_LanternBot", 8, 0.11, 0.055, (lx, ly, body_top - 0.38 - 0.025), "MAT_METAL_IRON")
    tpl.add_light_anchor("LIGHT_MACHIYA", (lx, ly, body_c))
    print(f"[LIGHT] LIGHT_MACHIYA @ ({lx:.3f}, {ly:.3f}, {body_c:.3f}) eave_under={under_z:.3f}")

    apply_rot_scale()
    report_bounds("machiya_teahouse")
    tpl.validate_and_report(max_tris=TRI_BUDGET)
    print("[FOOTPRINT] plinth 6.400 x 5.450; roof eave X 6.560; ridge-end tiles X 6.760")

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "machiya_teahouse.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\human-village\machiya_teahouse.blend"),
    )


if __name__ == "__main__":
    build()
