"""Scarlet Devil Mansion Grand Wrought-Iron Entrance Gate with brick piers & night lanterns."""

from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_template as tpl


def add_box(name: str, loc: tuple[float, float, float], dim: tuple[float, float, float], mat: str) -> None:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = dim
    tpl.assign_material(obj, mat)


def add_cyl(name: str, loc: tuple[float, float, float], r1: float, r2: float, depth: float, verts: int, mat: str) -> None:
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    tpl.assign_material(obj, mat)


def build() -> None:
    tpl.reset_scene()

    # Two massive red-brick & granite entrance piers flanking a 6.4m driveway
    for idx, sign in enumerate((-1.0, 1.0)):
        px = sign * 3.85
        add_box(f"PierBase_{idx}", (px, 0.0, 0.35), (1.45, 1.45, 0.70), "MAT_STONE_DARK")
        add_box(f"PierShaft_{idx}", (px, 0.0, 2.35), (1.20, 1.20, 3.35), "MAT_CLOTH_RED")
        add_box(f"PierCap_{idx}", (px, 0.0, 4.18), (1.50, 1.50, 0.32), "MAT_STONE_LIGHT")

        # Pier-top wrought-iron Victorian lantern with night anchor
        add_cyl(f"LanternStem_{idx}", (px, 0.0, 4.56), 0.14, 0.10, 0.45, 8, "MAT_METAL_IRON")
        add_cyl(f"LanternGlass_{idx}", (px, 0.0, 5.02), 0.24, 0.30, 0.52, 6, "MAT_LANTERN_PAPER")
        add_cyl(f"LanternRoof_{idx}", (px, 0.0, 5.42), 0.36, 0.06, 0.30, 6, "MAT_METAL_IRON")
        tpl.add_light_anchor(f"LIGHT_SDM_GATE_{idx}", (px, 0.0, 5.02))

        # Flanking short transition brick-and-iron wing walls
        wx = sign * 6.45
        add_box(f"WingBase_{idx}", (wx, 0.0, 0.55), (4.0, 0.58, 1.10), "MAT_STONE_DARK")
        add_box(f"WingBrick_{idx}", (wx, 0.0, 1.40), (4.0, 0.50, 0.62), "MAT_CLOTH_RED")
        add_box(f"WingTopRail_{idx}", (wx, 0.0, 2.95), (4.0, 0.10, 0.10), "MAT_METAL_IRON")
        for k in range(10):
            bx = sign * (4.7 + k * 0.38)
            add_box(f"WingBar_{idx}_{k}", (bx, 0.0, 2.38), (0.05, 0.05, 1.38), "MAT_METAL_IRON")
            add_cyl(f"WingSpear_{idx}_{k}", (bx, 0.0, 3.16), 0.045, 0.01, 0.20, 4, "MAT_METAL_BRASS")

    # Ornate wrought-iron archway spanning over the open gates
    add_box("GateArchTop", (0.0, 0.0, 4.35), (6.5, 0.16, 0.16), "MAT_METAL_IRON")
    add_box("GateArchSub", (0.0, 0.0, 3.95), (6.5, 0.12, 0.12), "MAT_METAL_IRON")
    for k in range(-6, 7):
        add_box(f"ArchScroll_{k}", (k * 0.48, 0.0, 4.15), (0.08, 0.08, 0.38), "MAT_METAL_IRON")
    add_cyl("ArchCrest", (0.0, 0.0, 4.78), 0.42, 0.08, 0.72, 6, "MAT_METAL_BRASS")

    # Slightly ajar wrought-iron double gate leaves welcoming visitors into the courtyard
    for idx, sign in enumerate((-1.0, 1.0)):
        hinge_x = sign * 3.15
        for k in range(7):
            bx = hinge_x - sign * (0.25 + k * 0.32)
            by = 0.22 + k * 0.24  # angled open inward (+Y)
            bar_h = 3.25 - k * 0.08
            add_box(f"GateLeafBar_{idx}_{k}", (bx, by, bar_h * 0.5 + 0.15), (0.055, 0.055, bar_h), "MAT_METAL_IRON")
            add_cyl(f"GateLeafTip_{idx}_{k}", (bx, by, bar_h + 0.24), 0.045, 0.01, 0.20, 4, "MAT_METAL_BRASS")

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    tpl.validate_and_report(max_tris=2500)

    repo_root = Path(__file__).resolve().parents[2]
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "sdm_gate.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\misty-lake-sdm\sdm_gate.blend"),
    )


if __name__ == "__main__":
    build()
