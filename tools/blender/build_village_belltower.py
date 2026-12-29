"""Human Village Central Square Landmark: Edo wooden Bell/Watch Tower (Hinomi-yagura)."""

import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_template as tpl


def add_box(
    name: str,
    loc: tuple[float, float, float],
    dim: tuple[float, float, float],
    mat: str,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = dim
    tpl.assign_material(obj, mat)


def add_strut(name: str, p0: Vector, p1: Vector, width: float, mat: str) -> None:
    vec = p1 - p0
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(p0 + p1) * 0.5)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (width, width, vec.length)
    obj.rotation_euler = Vector((0, 0, 1)).rotation_difference(vec.normalized()).to_euler()
    tpl.assign_material(obj, mat)


def build() -> None:
    tpl.reset_scene()

    # 1. Stepped octagonal granite plaza pedestal (grounded at z=0)
    for idx, (z, r1, r2, h, mat) in enumerate([
        (0.20, 2.75, 2.55, 0.40, "MAT_STONE_DARK"),
        (0.58, 2.35, 2.15, 0.36, "MAT_STONE_LIGHT"),
        (0.88, 1.95, 1.85, 0.24, "MAT_STONE_DARK"),
    ]):
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=r1, radius2=r2, depth=h, location=(0, 0, z))
        obj = bpy.context.active_object
        obj.name = f"Pedestal_{idx}"
        tpl.assign_material(obj, mat)

    # 2. Four battered timber corner legs rising from z=1.0 to z=7.4
    base_h = 1.0
    top_h = 7.4
    r_bot = 1.38
    r_top = 0.88
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for i, (sx, sy) in enumerate(corners):
        p0 = Vector((sx * r_bot, sy * r_bot, base_h - 0.05))
        p1 = Vector((sx * r_top, sy * r_top, top_h))
        add_strut(f"TowerLeg_{i}", p0, p1, 0.24, "MAT_WOOD_DARK")

    # Cross-bracing tiers
    tier_zs = [2.4, 4.1, 5.8, 7.2]
    for t_idx, z in enumerate(tier_zs):
        frac = (z - base_h) / (top_h - base_h)
        r = r_bot + (r_top - r_bot) * frac
        add_box(f"GirderN_{t_idx}", (0, r, z), (r * 2.1, 0.16, 0.18), "MAT_WOOD_WARM")
        add_box(f"GirderS_{t_idx}", (0, -r, z), (r * 2.1, 0.16, 0.18), "MAT_WOOD_WARM")
        add_box(f"GirderE_{t_idx}", (r, 0, z), (0.16, r * 2.1, 0.18), "MAT_WOOD_WARM")
        add_box(f"GirderW_{t_idx}", (-r, 0, z), (0.16, r * 2.1, 0.18), "MAT_WOOD_WARM")

        if t_idx < len(tier_zs) - 1:
            z_next = tier_zs[t_idx + 1]
            r_next = r_bot + (r_top - r_bot) * ((z_next - base_h) / (top_h - base_h))
            # Diagonal X-braces on front and back faces
            for sy in (-1, 1):
                add_strut(f"BraceA_{t_idx}_{sy}", Vector((-r, sy * r, z)), Vector((r_next, sy * r_next, z_next)), 0.10, "MAT_WOOD_AGED")
                add_strut(f"BraceB_{t_idx}_{sy}", Vector((r, sy * r, z)), Vector((-r_next, sy * r_next, z_next)), 0.10, "MAT_WOOD_AGED")

    # 3. Elevated watch balcony deck & vermilion railing at z=7.4
    add_box("BalconyDeck", (0, 0, 7.42), (2.65, 2.65, 0.18), "MAT_WOOD_WARM")
    for sign in (-1, 1):
        add_box(f"RailX_{sign}", (0, sign * 1.24, 7.98), (2.58, 0.09, 0.09), "MAT_VERMILION")
        add_box(f"RailY_{sign}", (sign * 1.24, 0, 7.98), (0.09, 2.58, 0.09), "MAT_VERMILION")
    for sx, sy in corners:
        add_box(f"BelfryPost_{sx}_{sy}", (sx * 1.15, sy * 1.15, 8.35), (0.16, 0.16, 1.85), "MAT_WOOD_DARK")

    # Hanging bronze village bell & warm watch-tower beacon lantern
    bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.36, radius2=0.20, depth=0.62, location=(0, 0, 8.48))
    bell = bpy.context.active_object
    bell.name = "VillageBell"
    tpl.assign_material(bell, "MAT_METAL_BRASS")

    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.26, radius2=0.26, depth=0.45, location=(0, 0, 7.82))
    beacon = bpy.context.active_object
    beacon.name = "TowerLantern"
    tpl.assign_material(beacon, "MAT_LANTERN_PAPER")
    tpl.add_light_anchor("LIGHT_BELLTOWER", (0.0, 0.0, 7.82))

    # 4. Sweeping pyramidal tiled roof + copper finial spire
    bpy.ops.mesh.primitive_cone_add(
        vertices=4,
        radius1=2.65,
        radius2=0.18,
        depth=1.45,
        location=(0, 0, 9.85),
        rotation=(0, 0, math.pi * 0.25),
    )
    roof = bpy.context.active_object
    roof.name = "TowerRoof"
    tpl.assign_material(roof, "MAT_ROOF_TILE_DARK")

    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.18, radius2=0.03, depth=0.85, location=(0, 0, 10.95))
    spire = bpy.context.active_object
    spire.name = "TowerSpire"
    tpl.assign_material(spire, "MAT_ROOF_COPPER_AGED")

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    tpl.validate_and_report(max_tris=2200)

    repo_root = Path(__file__).resolve().parents[2]
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "village_belltower.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\human-village\village_belltower.blend"),
    )


if __name__ == "__main__":
    build()
