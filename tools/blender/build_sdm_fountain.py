"""Three-tier carved stone fountain (sdm_fountain) for Scarlet Devil Mansion forecourt — TASK-QUE-006 subtask A.

Spec: handoff-que/CURRENT_TASK.md §三·A.5.
Envelope: 4.600 (X) x 4.600 (Y) x 2.900 (Z) m, min_z == 0.0, front faces -Y.
Octagonal shallow light-grey basin (true ring rim, copper-aged pool plate), central carved pedestal
with three nested bowls + baluster finial, copper-aged water plates on all three bowls.
Tri budget: <= 2200. No LIGHT anchor. Materials: MAT_STONE_LIGHT / MAT_STONE_DARK / MAT_ROOF_COPPER_AGED.

Octagons are built "across flats" (af = flat-to-flat distance) with the flats facing +-X/+-Y, so the
basin rim's bbox is exactly 4.600 x 4.600.

# ORIGINAL: 红魔馆前庭三层石雕喷泉为 TASK-QUE-006 任务单第 5 条的 C 级原创补全（欧式庄园庭院喷泉通用形制）。
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

_TOOLS_DIR = Path(r"C:\dev\Gensokyo3D\tools\blender")
sys.path.insert(0, str(Path(__file__).resolve().parent))
if _TOOLS_DIR.is_dir():
    sys.path.insert(0, str(_TOOLS_DIR))
import prop_template as tpl

C22 = math.cos(math.pi / 8.0)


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


def add_cone(name, verts, r1, r2, depth, center, mat, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cone_add(
        vertices=verts, radius1=r1, radius2=r2, depth=depth, location=center, rotation=rot
    )
    return _register(bpy.context.active_object, name, mat)


def oct_cyl(name, af, z0, z1, mat):
    """Octagonal prism, across-flats = af, flats facing +-X/+-Y, z0..z1."""
    r = (af * 0.5) / C22
    return add_cyl(name, 8, r, z1 - z0, (0.0, 0.0, (z0 + z1) * 0.5), mat, rot=(0.0, 0.0, math.pi / 8.0))


def oct_cone(name, af_bot, af_top, z0, z1, mat):
    r1 = (af_bot * 0.5) / C22 if af_bot > 0.0 else 0.0
    r2 = (af_top * 0.5) / C22 if af_top > 0.0 else 0.0
    return add_cone(
        name, 8, r1, r2, z1 - z0, (0.0, 0.0, (z0 + z1) * 0.5), mat, rot=(0.0, 0.0, math.pi / 8.0)
    )


def oct_ring(name, af_outer, rad_t, z0, z1, mat):
    """Octagonal ring rim made of 8 boxes whose outer corners sit on the octagon vertices."""
    R = af_outer * 0.5
    L = 2.0 * R * math.tan(math.pi / 8.0)  # flat edge length of the outer octagon
    rc = R - rad_t * 0.5
    h = z1 - z0
    for k in range(8):
        ang = k * math.pi / 4.0
        add_box(
            f"{name}_{k}", (rad_t, L, h),
            (rc * math.cos(ang), rc * math.sin(ang), (z0 + z1) * 0.5),
            mat, rot=(0.0, 0.0, ang),
        )


def radial_studs(name, count, af_face, rad_t, tang, zc, h, mat):
    """`count` raised blocks on every face of an octagonal prism (af_face = prism across-flats)."""
    R = af_face * 0.5
    for k in range(count):
        ang = k * (2.0 * math.pi / count)
        add_box(
            f"{name}_{k}", (rad_t, tang, h),
            (R * math.cos(ang), R * math.sin(ang), zc), mat, rot=(0.0, 0.0, ang),
        )


def apply_rot_scale() -> None:
    bpy.ops.object.select_all(action="DESELECT")
    active = None
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            obj.select_set(True)
            if active is None:
                active = obj
    bpy.context.view_layer.objects.active = active
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)


def report_bounds(label: str) -> None:
    bpy.context.view_layer.update()
    xs, ys, zs = [], [], []
    mats = set()
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        mats.add(obj.data.materials[0].name)
        mw = obj.matrix_world
        for v in obj.data.vertices:
            w = mw @ v.co
            xs.append(w.x)
            ys.append(w.y)
            zs.append(w.z)
    print(
        f"[BBOX] {label}: X[{min(xs):.3f},{max(xs):.3f}] Y[{min(ys):.3f},{max(ys):.3f}] "
        f"Z[{min(zs):.3f},{max(zs):.3f}] -> L={max(xs) - min(xs):.3f} "
        f"W={max(ys) - min(ys):.3f} H={max(zs) - min(zs):.3f}"
    )
    print(f"[MATS] {label}: {', '.join(sorted(mats))}")


def build() -> None:
    tpl.reset_scene()

    # ---------------- 八角水池：石台 + 池壁鼓座 + 压顶石圈 + 铜绿水面 ----------------
    oct_cyl("Ftn_Plinth", 4.30, 0.00, 0.16, "MAT_STONE_DARK")
    oct_cyl("Ftn_BasinDrum", 4.60, 0.16, 0.64, "MAT_STONE_LIGHT")
    oct_ring("Ftn_BasinRim", 4.60, 0.30, 0.64, 0.80, "MAT_STONE_LIGHT")
    oct_cyl("Ftn_PoolWater", 4.08, 0.64, 0.715, "MAT_ROOF_COPPER_AGED")

    # ---------------- 中央基座：石墩 + 墩腰线 + 柱身 + 8 面雕花凸块 ----------------
    oct_cyl("Ftn_Foot", 1.50, 0.60, 0.86, "MAT_STONE_DARK")
    oct_cyl("Ftn_FootBead", 1.34, 0.86, 0.92, "MAT_STONE_LIGHT")
    oct_cyl("Ftn_Shaft", 1.06, 0.92, 1.16, "MAT_STONE_LIGHT")
    radial_studs("Ftn_ShaftCarving", 8, 1.06, 0.070, 0.240, 1.040, 0.200, "MAT_STONE_DARK")

    # ---------------- 第一层（最大）石盆：盆底壳 + 盆沿石圈 + 水面 + 盆底 8 只托木 ----------------
    for k in range(8):
        ang = k * math.pi / 4.0
        add_box(
            f"Ftn_Corbel_{k}", (0.200, 0.100, 0.120),
            (0.560 * math.cos(ang), 0.560 * math.sin(ang), 1.200),
            "MAT_STONE_DARK", rot=(0.0, 0.0, ang),
        )
    oct_cone("Ftn_Bowl1Shell", 0.90, 2.18, 1.16, 1.42, "MAT_STONE_LIGHT")
    oct_ring("Ftn_Bowl1Rim", 2.30, 0.22, 1.42, 1.50, "MAT_STONE_LIGHT")
    oct_cyl("Ftn_Bowl1Water", 1.90, 1.42, 1.475, "MAT_ROOF_COPPER_AGED")

    # ---------------- 第二层石盆：束柱 + 节环 + 盆底壳 + 盆沿石圈 + 水面 ----------------
    oct_cyl("Ftn_Stem2", 0.46, 1.50, 1.78, "MAT_STONE_DARK")
    oct_cyl("Ftn_Knob2", 0.62, 1.60, 1.72, "MAT_STONE_LIGHT")
    oct_cone("Ftn_Bowl2Shell", 0.46, 1.24, 1.78, 1.98, "MAT_STONE_LIGHT")
    oct_ring("Ftn_Bowl2Rim", 1.32, 0.16, 1.98, 2.04, "MAT_STONE_LIGHT")
    oct_cyl("Ftn_Bowl2Water", 1.04, 1.98, 2.020, "MAT_ROOF_COPPER_AGED")

    # ---------------- 第三层石盆：束柱 + 节环 + 盆底壳 + 盆沿（实心厚沿）+ 水面 ----------------
    oct_cyl("Ftn_Stem3", 0.36, 2.04, 2.24, "MAT_STONE_DARK")
    oct_cyl("Ftn_Knob3", 0.46, 2.10, 2.18, "MAT_STONE_LIGHT")
    oct_cone("Ftn_Bowl3Shell", 0.36, 0.86, 2.24, 2.39, "MAT_STONE_LIGHT")
    oct_cyl("Ftn_Bowl3Rim", 0.94, 2.39, 2.450, "MAT_STONE_LIGHT")
    oct_cyl("Ftn_Bowl3Water", 0.78, 2.39, 2.442, "MAT_ROOF_COPPER_AGED")

    # ---------------- 顶饰：束腰 + 宝瓶 + 颈环 + 尖顶（顶 2.900） ----------------
    oct_cyl("Ftn_FinialCollar", 0.38, 2.45, 2.52, "MAT_STONE_DARK")
    oct_cone("Ftn_FinialBulbLow", 0.20, 0.36, 2.52, 2.64, "MAT_STONE_LIGHT")
    oct_cone("Ftn_FinialBulbTop", 0.36, 0.18, 2.64, 2.74, "MAT_STONE_LIGHT")
    oct_cyl("Ftn_FinialNeck", 0.16, 2.74, 2.780, "MAT_STONE_DARK")
    oct_cone("Ftn_Spire", 0.12, 0.0, 2.78, 2.90, "MAT_STONE_DARK")

    apply_rot_scale()
    print("[FTN] basin_af=4.600 rim_top=0.800 pool_top=0.715 bowls=3 top=2.900")
    report_bounds("sdm_fountain")
    tpl.validate_and_report(max_tris=2200)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "sdm_fountain.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\misty-lake-sdm\sdm_fountain.blend"),
    )


if __name__ == "__main__":
    build()
