"""Weathered granite Stone Torii (Ichi-no-Torii) at the foot of the 60m shrine stairs."""

import math
from pathlib import Path
import sys
import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_template as tpl


def add_cylinder(name: str, p0: Vector, p1: Vector, r0: float, r1: float, verts: int, mat: str) -> bpy.types.Object:
    vec = p1 - p0
    bpy.ops.mesh.primitive_cone_add(
        vertices=verts,
        radius1=r0,
        radius2=r1,
        depth=vec.length,
        location=(p0 + p1) * 0.5,
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = Vector((0, 0, 1)).rotation_difference(vec.normalized()).to_euler()
    tpl.assign_material(obj, mat)
    return obj


def add_box(name: str, loc: tuple[float, float, float], dim: tuple[float, float, float], mat: str) -> None:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = dim
    tpl.assign_material(obj, mat)


def build_curved_stone_cap(name: str, half_len: float, z_center: float, mat: str) -> None:
    bm = bmesh.new()
    segs = 20
    prof = [(-0.24, -0.14), (0.24, -0.14), (0.28, 0.10), (0.0, 0.22), (-0.28, 0.10)]
    rings = []
    for i in range(segs + 1):
        t = (i / segs) * 2.0 - 1.0
        x = t * half_len
        z_lift = 0.28 * (abs(t) ** 2.4)
        rings.append([bm.verts.new((x, py, z_center + z_lift + pz)) for (py, pz) in prof])
    for i in range(segs):
        for j in range(len(prof)):
            jn = (j + 1) % len(prof)
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bm.normal_update()
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    tpl.assign_material(obj, mat)


def build() -> None:
    tpl.reset_scene()

    for idx, sign in enumerate((-1.0, 1.0)):
        bx = sign * 2.15
        tx = sign * 1.98
        # Mossy granite pedestal
        add_cylinder(f"Base_{idx}", Vector((bx, 0, 0.0)), Vector((bx, 0, 0.36)), 0.46, 0.38, 8, "MAT_STONE_MOSS")
        # Slightly battered granite pillar
        add_cylinder(f"Pillar_{idx}", Vector((bx, 0, 0.34)), Vector((tx, 0, 4.45)), 0.25, 0.21, 14, "MAT_STONE_LIGHT")

    # Lower tie beam (Nuki) + center stone strut (Gakuzuka)
    add_box("Nuki", (0.0, 0.0, 3.60), (5.60, 0.22, 0.28), "MAT_STONE_LIGHT")
    add_box("Gakuzuka", (0.0, 0.0, 4.08), (0.24, 0.22, 0.72), "MAT_STONE_DARK")

    # Curved granite Kasagi top beam with mossy ridge
    build_curved_stone_cap("StoneKasagi", half_len=3.25, z_center=4.58, mat="MAT_STONE_DARK")
    build_curved_stone_cap("StoneMossCap", half_len=3.10, z_center=4.72, mat="MAT_STONE_MOSS")

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    tpl.validate_and_report(max_tris=1200)

    repo_root = Path(__file__).resolve().parents[2]
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "stone_torii.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\hakurei-shrine\stone_torii.blend"),
    )


if __name__ == "__main__":
    build()
