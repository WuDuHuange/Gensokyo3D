"""White-walled kura-style sake storehouse / shop (machiya_kura) for Human Village — TASK-QUE-005 module B.

Thick white plaster walls (MAT_PLASTER_WHITE), dark namako-kabe waist skirt
(MAT_STONE_DARK), heavy dark tile roof with 3D tile ribs, small black iron-framed
windows, wide ground-floor wooden lattice door with white noren (MAT_CLOTH_WHITE),
a tiled lower eave over the shopfront and one hanging paper lantern carrying the
LIGHT_MACHIYA night anchor.

Front faces -Y, min_z == 0.0, footprint width 6.40 m (roof eave overhang X 6.56,
ridge-end tiles to 6.76). Tri budget: <= 2800.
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
TRI_BUDGET = 2800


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
    """One roof slope: ridge/eave points are on the UNDERSIDE plane. Returns ridge-top z incl. ribs."""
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
    """Triangular gable prism with outer face at x = xo (sign gives side)."""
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

    # ---------------- foundation, step, walls ----------------
    add_box("Kura_Plinth", (6.4, 5.4, 0.32), (0.0, 0.0, 0.16), "MAT_STONE_DARK")          # y -2.70..2.70
    add_box("Kura_Step", (1.7, 0.46, 0.16), (0.0, -2.93, 0.08), "MAT_STONE_LIGHT")       # y -3.16..-2.70

    # Roof planes: ridge underside z = 6.30, eave underside z = 4.98 at |y| = 3.05
    ridge_z, eave_z, eave_y = 6.30, 4.98, 3.05
    tan_p = (ridge_z - eave_z) / eave_y
    wall_top = ridge_z - tan_p * 2.4  # roof underside at front/back wall face (y = ±2.4)
    body_h = wall_top - 0.32
    print(f"[WALL] wall_top={wall_top:.4f} body_h={body_h:.4f}")

    add_box("Kura_Body", (6.0, 4.8, body_h), (0.0, 0.0, 0.32 + body_h * 0.5), "MAT_PLASTER_WHITE")
    # namako-kabe waist skirt (dark) wrapping the base
    add_box("Kura_Skirt", (6.2, 5.0, 1.20), (0.0, 0.0, 0.92), "MAT_STONE_DARK")
    # white plaster joint strips on the skirt (front / back / sides)
    for i, x in enumerate((-2.7, -1.8, -0.9, 0.0, 0.9, 1.8, 2.7)):
        add_box(f"Kura_JointF_{i}", (0.06, 0.03, 1.20), (x, -2.515, 0.92), "MAT_PLASTER_WHITE")
        add_box(f"Kura_JointB_{i}", (0.06, 0.03, 1.20), (x, 2.515, 0.92), "MAT_PLASTER_WHITE")
    for i, y in enumerate((-1.5, -0.5, 0.5, 1.5)):
        add_box(f"Kura_JointL_{i}", (0.03, 0.06, 1.20), (-3.115, y, 0.92), "MAT_PLASTER_WHITE")
        add_box(f"Kura_JointR_{i}", (0.03, 0.06, 1.20), (3.115, y, 0.92), "MAT_PLASTER_WHITE")
    add_box("Kura_TrimF", (6.20, 0.04, 0.08), (0.0, -2.515, 1.48), "MAT_PLASTER_WHITE")
    add_box("Kura_TrimB", (6.20, 0.04, 0.08), (0.0, 2.515, 1.48), "MAT_PLASTER_WHITE")
    add_box("Kura_TrimL", (0.04, 5.00, 0.08), (-3.115, 0.0, 1.48), "MAT_PLASTER_WHITE")
    add_box("Kura_TrimR", (0.04, 5.00, 0.08), (3.115, 0.0, 1.48), "MAT_PLASTER_WHITE")

    # dark timber corner posts + eave belt beam
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        add_box(f"Kura_CornerPost_{i}", (0.22, 0.22, body_h), (2.89 * sx, 2.29 * sy, 0.32 + body_h * 0.5), "MAT_WOOD_DARK")
    add_box("Kura_EaveBeam", (6.24, 5.04, 0.20), (0.0, 0.0, wall_top - 0.10), "MAT_WOOD_DARK")

    # ---------------- main roof ----------------
    ridge_top = add_slope("KuraRoofFront", 6.56, 0.0, ridge_z, -eave_y, eave_z, 0.22, rib_h=0.055)
    add_slope("KuraRoofBack", 6.56, 0.0, ridge_z, eave_y, eave_z, 0.22, rib_h=0.055)
    cap_z = ridge_top + 0.36 * 0.5 - 0.07
    add_box("Kura_RidgeCap", (6.64, 0.42, 0.36), (0.0, 0.0, cap_z), "MAT_ROOF_TILE_DARK")
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"Kura_RidgeEnd_{i}", (0.20, 0.52, 0.52), (3.28 * sx, 0.0, cap_z), "MAT_ROOF_TILE_DARK")

    # gable walls (white plaster) + small dark gable vents
    for i, sx in enumerate((-1.0, 1.0)):
        add_gable(f"Kura_Gable_{i}", 3.0 * sx, 0.16, -2.4, 2.4, wall_top, 0.0, ridge_z - 0.02, "MAT_PLASTER_WHITE")
        add_box(f"Kura_GableVent_{i}", (0.06, 0.46, 0.46), (3.0 * sx, 0.0, 5.80), "MAT_WOOD_DARK")

    # ---------------- upper iron-framed windows x2 (front) ----------------
    for i, wx in enumerate((-1.55, 1.55)):
        add_box(f"Kura_UpWinFrame_{i}", (0.96, 0.12, 0.88), (wx, -2.43, 4.15), "MAT_METAL_IRON")
        add_box(f"Kura_UpWinPane_{i}", (0.74, 0.05, 0.66), (wx, -2.47, 4.15), "MAT_LANTERN_PAPER")
        for k, dx in enumerate((-0.24, 0.0, 0.24)):
            add_box(f"Kura_UpWinBarV_{i}_{k}", (0.045, 0.035, 0.68), (wx + dx, -2.505, 4.15), "MAT_METAL_IRON")
        for k, dz in enumerate((-0.20, 0.20)):
            add_box(f"Kura_UpWinBarH_{i}_{k}", (0.76, 0.035, 0.045), (wx, -2.505, 4.15 + dz), "MAT_METAL_IRON")

    # ---------------- ground-floor flanking lattice windows x2 ----------------
    for i, wx in enumerate((-2.04, 2.04)):
        add_box(f"Kura_SideWinFrame_{i}", (1.10, 0.10, 1.05), (wx, -2.44, 2.15), "MAT_WOOD_DARK")
        add_box(f"Kura_SideWinPane_{i}", (0.92, 0.05, 0.87), (wx, -2.465, 2.15), "MAT_LANTERN_PAPER")
        for k, dx in enumerate((-0.28, 0.0, 0.28)):
            add_box(f"Kura_SideWinBarV_{i}_{k}", (0.05, 0.04, 0.89), (wx + dx, -2.50, 2.15), "MAT_WOOD_DARK")
        for k, dz in enumerate((-0.26, 0.26)):
            add_box(f"Kura_SideWinBarH_{i}_{k}", (0.94, 0.04, 0.05), (wx, -2.50, 2.15 + dz), "MAT_WOOD_DARK")

    # ---------------- wide wooden lattice door + frame + white noren ----------------
    add_box("Kura_DoorBack", (2.50, 0.10, 2.35), (0.0, -2.42, 1.495), "MAT_WOOD_DARK")
    for k, dx in enumerate((-1.05, -0.75, -0.45, -0.15, 0.15, 0.45, 0.75, 1.05)):
        add_box(f"Kura_DoorBarV_{k}", (0.07, 0.06, 2.25), (dx, -2.50, 1.495), "MAT_WOOD_WARM")
    for k, dz in enumerate((0.72, 1.495, 2.27)):
        add_box(f"Kura_DoorBarH_{k}", (2.50, 0.05, 0.07), (0.0, -2.49, dz), "MAT_WOOD_WARM")
    add_box("Kura_DoorLintel", (2.90, 0.16, 0.16), (0.0, -2.47, 2.75), "MAT_WOOD_DARK")
    for i, sx in enumerate((-1.0, 1.0)):
        add_box(f"Kura_DoorJamb_{i}", (0.14, 0.14, 2.40), (1.36 * sx, -2.47, 1.52), "MAT_WOOD_DARK")

    add_box("Kura_NorenRod", (2.94, 0.06, 0.06), (0.0, -2.60, 2.63), "MAT_WOOD_WARM")
    for i, nx in enumerate((-0.96, 0.0, 0.96)):
        add_box(f"Kura_Noren_{i}", (0.92, 0.03, 0.68), (nx, -2.60, 2.26), "MAT_CLOTH_WHITE")
    add_box("Kura_NorenSeal", (0.16, 0.02, 0.16), (0.96, -2.62, 2.26), "MAT_CLOTH_RED")

    # ---------------- lower tiled eave (hisashi) over the shopfront ----------------
    his_pitch = math.atan2(0.28, 0.70)
    add_slope("KuraHisashi", 6.56, -2.40, 3.12, -3.10, 2.84, 0.10, rib_h=0.045, rib_spacing=0.34)
    # sloped support brackets under the hisashi
    cp, sp = math.cos(his_pitch), math.sin(his_pitch)
    for i, bx in enumerate((-2.25, -0.85, 0.85, 2.25)):
        s = 0.37
        cy = -2.40 - cp * s + sp * 0.095
        cz = 3.12 - sp * s - cp * 0.095
        add_box(f"Kura_HisashiBracket_{i}", (0.10, 0.56, 0.10), (bx, cy, cz), "MAT_WOOD_DARK", rot=(his_pitch, 0.0, 0.0))

    # ---------------- hanging paper lantern + LIGHT_MACHIYA anchor ----------------
    lx, ly = 1.85, -2.78
    under_z = 3.12 - (0.28 / 0.70) * abs(ly + 2.40)
    add_box("Kura_LanternCord", (0.035, 0.035, 0.30), (lx, ly, under_z - 0.15), "MAT_METAL_IRON")
    add_cyl("Kura_LanternTop", 8, 0.11, 0.06, (lx, ly, under_z - 0.33), "MAT_METAL_IRON")
    add_cyl("Kura_LanternBody", 10, 0.17, 0.40, (lx, ly, under_z - 0.56), "MAT_LANTERN_PAPER")
    add_cyl("Kura_LanternBot", 8, 0.11, 0.055, (lx, ly, under_z - 0.7875), "MAT_METAL_IRON")
    tpl.add_light_anchor("LIGHT_MACHIYA", (lx, ly, under_z - 0.56))
    print(f"[LIGHT] LIGHT_MACHIYA @ ({lx:.3f}, {ly:.3f}, {under_z - 0.56:.3f})")

    apply_rot_scale()
    report_bounds("machiya_kura")
    tpl.validate_and_report(max_tris=TRI_BUDGET)
    print("[FOOTPRINT] plinth 6.400 x 5.400; roof eave X 6.560; ridge-end tiles X 6.760")

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "machiya_kura.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\human-village\machiya_kura.blend"),
    )


if __name__ == "__main__":
    build()
