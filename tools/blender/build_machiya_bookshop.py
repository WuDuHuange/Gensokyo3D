"""Two-storey bookshop / grand machiya with projecting wooden balcony (machiya_bookshop) — TASK-QUE-005 module B.

Ground floor: broad warm-glow shoji display windows with fine wooden lattice,
central shop door with red noren, blank wooden shop signboard, tiled hisashi eave
with 3D ribs and a hanging paper lantern (LIGHT_MACHIYA).
Upper floor: projecting wooden balcony (degoshi) with dense vertical-slat railing
and glowing shoji windows behind it; big ribbed gable roof with ridge-end tiles.

Front faces -Y, min_z == 0.0, footprint width 6.40 m. Tri budget: <= 3200.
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
TRI_BUDGET = 3200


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
    add_box("Book_Plinth", (6.4, 5.4, 0.26), (0.0, 0.0, 0.13), "MAT_STONE_DARK")          # y -2.70..2.70
    add_box("Book_Step", (1.8, 0.46, 0.14), (0.0, -2.93, 0.07), "MAT_STONE_LIGHT")       # y -3.16..-2.70

    # ---------------- ground-floor timber body + columns ----------------
    add_box("Book_GroundBody", (6.0, 5.0, 2.80), (0.0, 0.0, 1.66), "MAT_WOOD_AGED")      # z 0.26..3.06
    for i, px in enumerate((-2.92, -0.84, 0.84, 2.92)):
        add_box(f"Book_FrontCol_{i}", (0.16, 0.18, 2.80), (px, -2.53, 1.66), "MAT_WOOD_DARK")
    for i, px in enumerate((-2.92, 2.92)):
        add_box(f"Book_BackCol_{i}", (0.16, 0.18, 2.80), (px, 2.53, 1.66), "MAT_WOOD_DARK")

    # ---------------- big warm-glow shoji display windows x2 ----------------
    for i, wx in enumerate((-1.88, 1.88)):
        add_box(f"Book_ShopPane_{i}", (1.86, 0.06, 1.72), (wx, -2.52, 1.60), "MAT_LANTERN_PAPER")
        for k, dx in enumerate((-0.62, -0.31, 0.0, 0.31, 0.62)):
            add_box(f"Book_ShopBarV_{i}_{k}", (0.055, 0.05, 1.74), (wx + dx, -2.56, 1.60), "MAT_WOOD_DARK")
        for k, dz in enumerate((-0.58, 0.0, 0.58)):
            add_box(f"Book_ShopBarH_{i}_{k}", (1.88, 0.05, 0.055), (wx, -2.56, 1.60 + dz), "MAT_WOOD_DARK")
        add_box(f"Book_ShopSill_{i}", (2.00, 0.14, 0.10), (wx, -2.57, 0.69), "MAT_WOOD_DARK")
        add_box(f"Book_ShopLintel_{i}", (1.96, 0.10, 0.12), (wx, -2.55, 2.54), "MAT_WOOD_DARK")

    # ---------------- central shop door + red noren ----------------
    add_box("Book_DoorPane", (1.48, 0.06, 2.10), (0.0, -2.52, 1.36), "MAT_LANTERN_PAPER")
    add_box("Book_DoorMullion", (0.07, 0.07, 2.12), (0.0, -2.57, 1.36), "MAT_WOOD_DARK")
    for k, dz in enumerate((0.62, 1.36, 2.10)):
        add_box(f"Book_DoorBarH_{k}", (1.50, 0.06, 0.07), (0.0, -2.57, dz), "MAT_WOOD_WARM")
    add_box("Book_Threshold", (1.62, 0.16, 0.08), (0.0, -2.56, 0.30), "MAT_WOOD_DARK")
    add_box("Book_NorenRod", (1.66, 0.06, 0.06), (0.0, -2.66, 2.46), "MAT_WOOD_WARM")
    for i, nx in enumerate((-0.53, 0.0, 0.53)):
        add_box(f"Book_Noren_{i}", (0.50, 0.03, 0.62), (nx, -2.66, 2.12), "MAT_CLOTH_RED")

    # ---------------- floor belt beam + upper plaster storey ----------------
    add_box("Book_BeltBeam", (6.16, 5.12, 0.22), (0.0, 0.0, 3.14), "MAT_WOOD_DARK")      # z 3.03..3.25
    ridge_z, eave_z, eave_y = 6.50, 5.00, 3.30
    tan_p = (ridge_z - eave_z) / eave_y
    wall_top = ridge_z - tan_p * 2.45       # roof underside at upper wall face (y = ±2.45)
    upper_h = wall_top - 3.25
    print(f"[WALL] wall_top={wall_top:.4f} upper_h={upper_h:.4f} pitch={math.degrees(math.atan(tan_p)):.3f}deg")
    add_box("Book_UpperBody", (5.96, 4.90, upper_h), (0.0, 0.0, 3.25 + upper_h * 0.5), "MAT_PLASTER_WHITE")

    # ---------------- projecting balcony + dense vertical-slat railing ----------------
    add_box("Book_BalconyDeck", (5.72, 0.66, 0.10), (0.0, -2.78, 3.26), "MAT_WOOD_AGED")   # y -3.11..-2.45
    for i, bx in enumerate((-2.5, -1.25, 0.0, 1.25, 2.5)):
        add_box(f"Book_BalconyBracket_{i}", (0.10, 0.60, 0.14), (bx, -2.72, 3.14), "MAT_WOOD_DARK")
    add_box("Book_RailBottom", (5.68, 0.08, 0.07), (0.0, -3.07, 3.36), "MAT_WOOD_DARK")
    add_box("Book_RailTop", (5.68, 0.10, 0.08), (0.0, -3.07, 4.07), "MAT_WOOD_DARK")
    for i, sx in enumerate((-2.80, 2.80)):
        add_box(f"Book_RailPost_{i}", (0.11, 0.11, 0.80), (sx, -3.07, 3.71), "MAT_WOOD_DARK")
    for k in range(37):
        sx = -2.70 + k * 0.15
        add_box(f"Book_RailSlat_{k:02d}", (0.045, 0.045, 0.635), (sx, -3.07, 3.7125), "MAT_WOOD_DARK")
    # side returns of the balcony railing
    for i, sx in enumerate((-2.80, 2.80)):
        add_box(f"Book_SideRailTop_{i}", (0.08, 0.58, 0.08), (sx, -2.75, 4.07), "MAT_WOOD_DARK")
        add_box(f"Book_SideRailBot_{i}", (0.07, 0.58, 0.07), (sx, -2.75, 3.36), "MAT_WOOD_DARK")
        for k, sy in enumerate((-2.62, -2.76, -2.90)):
            add_box(f"Book_SideSlat_{i}_{k}", (0.045, 0.045, 0.635), (sx, sy, 3.7125), "MAT_WOOD_DARK")

    # ---------------- upper-floor shoji windows behind the railing ----------------
    for i, wx in enumerate((-1.55, 1.55)):
        add_box(f"Book_UpWinFrame_{i}", (1.66, 0.12, 1.14), (wx, -2.46, 4.30), "MAT_WOOD_DARK")
        add_box(f"Book_UpWinPane_{i}", (1.46, 0.05, 0.94), (wx, -2.50, 4.30), "MAT_LANTERN_PAPER")
        for k, dx in enumerate((-0.36, -0.12, 0.12, 0.36)):
            add_box(f"Book_UpWinBarV_{i}_{k}", (0.05, 0.04, 0.96), (wx + dx, -2.535, 4.30), "MAT_WOOD_WARM")
        for k, dz in enumerate((-0.24, 0.24)):
            add_box(f"Book_UpWinBarH_{i}_{k}", (1.48, 0.04, 0.05), (wx, -2.535, 4.30 + dz), "MAT_WOOD_WARM")

    # ---------------- main ribbed roof + ridge ----------------
    ridge_top = add_slope("BookRoofFront", 6.56, 0.0, ridge_z, -eave_y, eave_z, 0.18, rib_h=0.05, rib_spacing=0.28)
    add_slope("BookRoofBack", 6.56, 0.0, ridge_z, eave_y, eave_z, 0.18, rib_h=0.05, rib_spacing=0.28)
    cap_h = 0.36
    cap_z = ridge_top + cap_h * 0.5 - 0.07
    add_box("Book_RidgeCap", (6.64, 0.42, cap_h), (0.0, 0.0, cap_z), "MAT_ROOF_TILE_DARK")
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"Book_RidgeEnd_{i}", (0.20, 0.50, 0.50), (3.28 * sx, 0.0, cap_z), "MAT_ROOF_TILE_DARK")
    print(f"[RIDGE] ridge_top_ribs={ridge_top:.3f} cap_top={cap_z + cap_h * 0.5:.3f} end_top={cap_z + 0.25:.3f}")

    for i, sx in enumerate((-1.0, 1.0)):
        add_gable(f"Book_Gable_{i}", 2.98 * sx, 0.16, -2.45, 2.45, wall_top, 0.0, ridge_z - 0.02, "MAT_PLASTER_WHITE")

    # ---------------- lower hisashi eave over the shopfront ----------------
    his_pitch = math.atan2(0.28, 0.68)
    add_slope("BookHisashi", 6.56, -2.50, 3.02, -3.18, 2.74, 0.10, rib_h=0.045, rib_spacing=0.30)
    cp, sp = math.cos(his_pitch), math.sin(his_pitch)
    for i, bx in enumerate((-2.30, -0.80, 0.80, 2.30)):
        s = 0.34
        cy = -2.50 - cp * s + sp * 0.10
        cz = 3.02 - sp * s - cp * 0.10
        add_box(f"Book_HisashiBracket_{i}", (0.10, 0.54, 0.10), (bx, cy, cz), "MAT_WOOD_DARK", rot=(his_pitch, 0.0, 0.0))

    # ---------------- blank wooden shop signboard hanging under the hisashi ----------------
    add_box("Book_SignBoard", (1.40, 0.06, 0.36), (0.0, -2.66, 2.74), "MAT_WOOD_WARM")
    for i, dz in enumerate((-0.205, 0.205)):
        add_box(f"Book_SignTrim_{i}", (1.46, 0.07, 0.05), (0.0, -2.66, 2.74 + dz), "MAT_WOOD_DARK")

    # ---------------- hanging paper lantern + LIGHT_MACHIYA anchor ----------------
    lx, ly = 2.15, -2.90
    under_z = 3.02 - (0.28 / 0.68) * abs(ly + 2.50)
    cord_len = 0.32
    cord_bottom = under_z + 0.02 - cord_len
    add_box("Book_LanternCord", (0.035, 0.035, cord_len), (lx, ly, under_z + 0.02 - cord_len * 0.5), "MAT_METAL_IRON")
    cap_top_c = cord_bottom - 0.025
    add_cyl("Book_LanternTop", 8, 0.11, 0.06, (lx, ly, cap_top_c), "MAT_METAL_IRON")
    body_top = cap_top_c - 0.02
    body_c = body_top - 0.20
    add_cyl("Book_LanternBody", 10, 0.17, 0.40, (lx, ly, body_c), "MAT_LANTERN_PAPER")
    add_cyl("Book_LanternBot", 8, 0.11, 0.055, (lx, ly, body_top - 0.40 - 0.025), "MAT_METAL_IRON")
    tpl.add_light_anchor("LIGHT_MACHIYA", (lx, ly, body_c))
    print(f"[LIGHT] LIGHT_MACHIYA @ ({lx:.3f}, {ly:.3f}, {body_c:.3f}) eave_under={under_z:.3f}")

    apply_rot_scale()
    report_bounds("machiya_bookshop")
    tpl.validate_and_report(max_tris=TRI_BUDGET)
    print("[FOOTPRINT] plinth 6.400 x 5.400; roof eave X 6.560; ridge-end tiles X 6.760")

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "machiya_bookshop.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\human-village\machiya_bookshop.blend"),
    )


if __name__ == "__main__":
    build()
