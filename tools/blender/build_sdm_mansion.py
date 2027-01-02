"""High-detail Victorian-Gothic Scarlet Devil Mansion (Main Keep + Clock Tower) for Blender 5.3+."""

import math
from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_template as tpl


def add_box(
    name: str,
    loc: tuple[float, float, float],
    dim: tuple[float, float, float],
    mat: str,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = dim
    tpl.assign_material(obj, mat)
    return obj


def add_cyl(
    name: str,
    loc: tuple[float, float, float],
    r1: float,
    r2: float,
    depth: float,
    verts: int,
    mat: str,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cone_add(
        vertices=verts,
        radius1=r1,
        radius2=r2,
        depth=depth,
        location=loc,
        rotation=rot,
    )
    obj = bpy.context.active_object
    obj.name = name
    tpl.assign_material(obj, mat)
    return obj


def add_gothic_window(prefix: str, x: float, y: float, z: float, w: float, h: float, face_y_sign: float) -> None:
    """Tall Victorian-Gothic arched window with stone trim and warm glowing glass."""
    add_box(f"{prefix}_Frame", (x, y, z), (w + 0.24, 0.22, h + 0.24), "MAT_STONE_LIGHT")
    add_box(f"{prefix}_Glass", (x, y + face_y_sign * 0.04, z), (w, 0.16, h), "MAT_LANTERN_PAPER")
    add_box(f"{prefix}_MullionV", (x, y + face_y_sign * 0.11, z), (0.08, 0.06, h), "MAT_METAL_IRON")
    add_box(f"{prefix}_MullionH", (x, y + face_y_sign * 0.11, z + h * 0.12), (w, 0.06, 0.08), "MAT_METAL_IRON")
    add_box(f"{prefix}_Sill", (x, y + face_y_sign * 0.12, z - h * 0.52), (w + 0.36, 0.32, 0.16), "MAT_STONE_DARK")


def build() -> None:
    tpl.reset_scene()

    # 1. Grand granite plinth & terraced entrance stairs (grounded cleanly at z = 0)
    add_box("MansionPlinth", (0.0, 0.0, 0.60), (34.0, 17.5, 1.20), "MAT_STONE_DARK")
    add_box("PlinthTrim", (0.0, 0.0, 1.26), (34.4, 17.9, 0.16), "MAT_STONE_LIGHT")

    # Wide grand stone steps on front (-Y) entrance
    for i in range(6):
        h = (i + 1) * 0.22
        add_box(f"FrontStep_{i}", (0.0, -10.8 + i * 0.42, h * 0.5), (7.6, 0.48, h), "MAT_STONE_LIGHT")

    # 2. Central Scarlet Brick Hall + Left & Right Symmetrical Wings (z = 1.32 -> 12.12)
    wall_h = 10.8
    wall_z = 1.32 + wall_h * 0.5
    add_box("CentralKeep", (0.0, 0.0, wall_z), (14.5, 14.2, wall_h), "MAT_CLOTH_RED")
    add_box("WestWing", (-11.8, 0.6, wall_z - 0.8), (10.5, 11.4, wall_h - 1.6), "MAT_CLOTH_RED")
    add_box("EastWing", (11.8, 0.6, wall_z - 0.8), (10.5, 11.4, wall_h - 1.6), "MAT_CLOTH_RED")

    # Horizontal stone stringcourses dividing the 3 stories
    for sz in (4.85, 8.45, 12.05):
        add_box(f"CentralBelt_{sz:.1f}", (0.0, 0.0, sz), (14.9, 14.6, 0.28), "MAT_STONE_LIGHT")
    for sz in (4.85, 8.45, 10.45):
        add_box(f"WingBeltL_{sz:.1f}", (-11.8, 0.6, sz), (10.9, 11.8, 0.24), "MAT_STONE_LIGHT")
        add_box(f"WingBeltR_{sz:.1f}", (11.8, 0.6, sz), (10.9, 11.8, 0.24), "MAT_STONE_LIGHT")

    # 3. Four Corner Turret Towers with Steep Slate Conical Spires
    turret_coords = [(-16.6, -4.8), (16.6, -4.8), (-16.6, 6.0), (16.6, 6.0)]
    for idx, (tx, ty) in enumerate(turret_coords):
        add_cyl(f"TurretBase_{idx}", (tx, ty, 0.65), 2.55, 2.45, 1.30, 12, "MAT_STONE_DARK")
        add_cyl(f"TurretBody_{idx}", (tx, ty, 7.60), 2.25, 2.15, 12.6, 12, "MAT_CLOTH_RED")
        add_cyl(f"TurretCorbel_{idx}", (tx, ty, 13.85), 2.25, 2.55, 0.65, 12, "MAT_STONE_LIGHT")
        add_cyl(f"TurretSpire_{idx}", (tx, ty, 17.55), 2.75, 0.08, 6.80, 12, "MAT_ROOF_TILE_DARK")
        add_cyl(f"TurretFinial_{idx}", (tx, ty, 21.35), 0.14, 0.02, 1.25, 8, "MAT_METAL_BRASS")

    # 4. Steep Mansard / Gable Slate Roofs over Central Keep and Wings
    add_cyl("CentralRoof", (0.0, 0.0, 15.1), 10.6, 3.2, 6.0, 4, "MAT_ROOF_TILE_DARK", rot=(0, 0, math.pi * 0.25))
    for idx, sign in enumerate((-1.0, 1.0)):
        add_box(f"WingRoofL_{idx}", (sign * 11.8, -2.0, 12.4), (10.8, 6.5, 0.35), "MAT_ROOF_TILE_DARK", rot=(0.56, 0, 0))
        add_box(f"WingRoofR_{idx}", (sign * 11.8, 3.2, 12.4), (10.8, 6.5, 0.35), "MAT_ROOF_TILE_DARK", rot=(-0.56, 0, 0))
        add_box(f"WingRidge_{idx}", (sign * 11.8, 0.6, 14.05), (10.9, 0.45, 0.45), "MAT_STONE_LIGHT")

    # 5. Iconic Tall Central Gothic Clock Tower rising to z = 29.5m!
    add_box("ClockTowerShaft", (0.0, -1.2, 18.8), (5.6, 5.6, 12.8), "MAT_CLOTH_RED")
    add_box("ClockTowerTrimMid", (0.0, -1.2, 20.5), (6.0, 6.0, 0.36), "MAT_STONE_LIGHT")
    add_box("ClockTowerTrimTop", (0.0, -1.2, 25.1), (6.2, 6.2, 0.44), "MAT_STONE_LIGHT")

    # Glowing Golden Clock Faces on front (-Y), left (-X), and right (+X)
    clock_z = 22.8
    for cname, cloc, crot in [
        ("Front", (0.0, -4.08, clock_z), (math.pi * 0.5, 0.0, 0.0)),
        ("Left", (-2.88, -1.2, clock_z), (0.0, math.pi * 0.5, 0.0)),
        ("Right", (2.88, -1.2, clock_z), (0.0, math.pi * 0.5, 0.0)),
    ]:
        add_cyl(f"ClockRim_{cname}", cloc, 1.85, 1.85, 0.16, 20, "MAT_METAL_BRASS", rot=crot)
        add_cyl(f"ClockDial_{cname}", cloc, 1.62, 1.62, 0.22, 20, "MAT_LANTERN_PAPER", rot=crot)
    tpl.add_light_anchor("LIGHT_SDM_CLOCK", (0.0, -4.8, clock_z))

    # Tall Gothic Clock Tower Spire
    add_cyl("ClockSpire", (0.0, -1.2, 28.6), 4.15, 0.10, 6.8, 4, "MAT_ROOF_TILE_DARK", rot=(0, 0, math.pi * 0.25))
    add_cyl("ClockSpireNeedle", (0.0, -1.2, 32.8), 0.16, 0.02, 2.2, 8, "MAT_METAL_BRASS")

    # 6. Grand Portico Entrance & Balcony on front (-Y) facade
    add_box("PorticoDeck", (0.0, -8.2, 5.15), (7.4, 3.2, 0.45), "MAT_STONE_LIGHT")
    add_box("PorticoRail", (0.0, -9.65, 5.85), (7.2, 0.22, 1.05), "MAT_METAL_IRON")
    for idx, px in enumerate((-3.2, -1.35, 1.35, 3.2)):
        add_cyl(f"PorticoCol_{idx}", (px, -9.35, 3.15), 0.30, 0.26, 3.85, 12, "MAT_STONE_LIGHT")
    # Tall scarlet/iron double doors
    add_box("MainDoorFrame", (0.0, -7.12, 3.35), (3.4, 0.28, 4.1), "MAT_STONE_DARK")
    add_box("MainDoorWood", (0.0, -7.16, 3.30), (2.9, 0.20, 3.8), "MAT_WOOD_DARK")
    tpl.add_light_anchor("LIGHT_SDM_PORCH", (0.0, -8.8, 4.35))

    # 7. Symmetrical Gothic Windows across all wings & stories
    for wx in (-4.4, 4.4):
        add_gothic_window(f"WinCenter1_{wx}", wx, -7.12, 3.15, 1.35, 2.35, -1.0)
        add_gothic_window(f"WinCenter2_{wx}", wx, -7.12, 6.75, 1.35, 2.35, -1.0)
        add_gothic_window(f"WinCenter3_{wx}", wx, -7.12, 10.25, 1.35, 2.15, -1.0)
    add_gothic_window("WinBalcony", 0.0, -7.12, 6.95, 1.95, 2.75, -1.0)
    add_gothic_window("WinCenterTop", 0.0, -7.12, 10.25, 1.65, 2.15, -1.0)

    for sign in (-1.0, 1.0):
        for offset in (9.4, 13.0):
            wx = sign * offset
            add_gothic_window(f"WinWing1_{wx:.1f}", wx, -5.12, 3.15, 1.25, 2.25, -1.0)
            add_gothic_window(f"WinWing2_{wx:.1f}", wx, -5.12, 6.75, 1.25, 2.25, -1.0)

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    tpl.validate_and_report(max_tris=12000)

    repo_root = Path(__file__).resolve().parents[2]
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "sdm_mansion.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\misty-lake-sdm\sdm_mansion.blend"),
    )


if __name__ == "__main__":
    build()
