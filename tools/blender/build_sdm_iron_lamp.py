"""Victorian wrought-iron street lamp (sdm_iron_lamp) for Scarlet Devil Mansion — TASK-QUE-006 subtask A.

Spec: handoff-que/CURRENT_TASK.md §三·A.3.
Height 3.400 m (finial spire tip), octagonal stepped stone base + slender black iron shaft +
curved shepherd's-crook arm + glass lantern hanging at the hook. Tri budget: <= 900.
One LIGHT anchor: LIGHT_SDM_LAMP @ lantern glass centre. Materials: MAT_STONE_DARK / MAT_STONE_LIGHT /
MAT_METAL_IRON / MAT_LANTERN_PAPER.
Laid out with the pole at local (0, 0); after building, the whole assembly is bbox-centred in X/Y
(the arm projects 0.87 m toward -Y, so the pole ends up at y = +0.260).

# ORIGINAL: 红魔馆前庭维多利亚黑铁路灯为 TASK-QUE-006 任务单第 3 条的 C 级原创补全（欧式庭院路灯通用形制）。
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

C22 = math.cos(math.pi / 8.0)  # across-flats -> vertex radius factor for an octagon


def _register(obj, name, mat):
    obj.name = name
    obj.data.name = name
    tpl.assign_material(obj, mat)
    return obj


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


def add_rod(name, radius, a, b, mat, sides=6):
    a, b = Vector(a), Vector(b)
    center = (a + b) * 0.5
    depth = (b - a).length
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius, depth=depth, location=center)
    obj = bpy.context.active_object
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = (b - a).normalized().to_track_quat("Z", "Y")
    return _register(obj, name, mat)


def oct_cyl(name, af, z0, z1, mat, cy=0.0):
    """Octagonal prism, flats facing +-X/+-Y, across-flats = af, spanning z0..z1."""
    r = (af * 0.5) / C22
    return add_cyl(name, 8, r, z1 - z0, (0.0, cy, (z0 + z1) * 0.5), mat, rot=(0.0, 0.0, math.pi / 8.0))


def oct_cone(name, af_bot, af_top, z0, z1, mat, cy=0.0):
    r1 = (af_bot * 0.5) / C22 if af_bot > 0.0 else 0.0
    r2 = (af_top * 0.5) / C22 if af_top > 0.0 else 0.0
    return add_cone(
        name, 8, r1, r2, z1 - z0, (0.0, cy, (z0 + z1) * 0.5), mat, rot=(0.0, 0.0, math.pi / 8.0)
    )


def world_bounds():
    bpy.context.view_layer.update()
    xs, ys, zs, mats = [], [], [], set()
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        mats.add(obj.data.materials[0].name)
        mw = obj.matrix_world
        for corner in obj.bound_box:
            w = mw @ Vector(corner)
            xs.append(w.x)
            ys.append(w.y)
            zs.append(w.z)
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs), mats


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
    minx, maxx, miny, maxy, minz, maxz, mats = world_bounds()
    print(
        f"[BBOX] {label}: X[{minx:.3f},{maxx:.3f}] Y[{miny:.3f},{maxy:.3f}] Z[{minz:.3f},{maxz:.3f}] "
        f"-> L={maxx - minx:.3f} W={maxy - miny:.3f} H={maxz - minz:.3f}"
    )
    print(f"[MATS] {label}: {', '.join(sorted(mats))}")


def build() -> None:
    tpl.reset_scene()

    # ---------------- 八角石基座：四级收分（z 0 -> 0.58） ----------------
    oct_cyl("Lamp_BaseStep1", 0.66, 0.00, 0.14, "MAT_STONE_DARK")
    oct_cyl("Lamp_BaseStep2", 0.54, 0.14, 0.28, "MAT_STONE_LIGHT")
    oct_cyl("Lamp_BaseStep3", 0.42, 0.28, 0.44, "MAT_STONE_DARK")
    oct_cyl("Lamp_BaseStep4", 0.32, 0.44, 0.58, "MAT_STONE_LIGHT")

    # ---------------- 黑铁灯柱：柱脚套 + 微收分柱身 + 两道箍环 ----------------
    oct_cyl("Lamp_IronFoot", 0.20, 0.58, 0.70, "MAT_METAL_IRON")
    oct_cone("Lamp_Shaft", 0.13, 0.09, 0.70, 2.78, "MAT_METAL_IRON")
    oct_cyl("Lamp_RingLow", 0.16, 1.52, 1.59, "MAT_METAL_IRON")
    oct_cyl("Lamp_RingTop", 0.15, 2.51, 2.59, "MAT_METAL_IRON")

    # ---------------- 柱顶宝瓶 + 束环 + 尖顶（顶 3.400） ----------------
    oct_cone("Lamp_UrnLow", 0.12, 0.24, 2.78, 2.92, "MAT_METAL_IRON")
    oct_cone("Lamp_UrnTop", 0.24, 0.12, 2.92, 3.02, "MAT_METAL_IRON")
    oct_cyl("Lamp_UrnCollar", 0.16, 3.02, 3.07, "MAT_METAL_IRON")
    oct_cone("Lamp_Spire", 0.10, 0.0, 3.07, 3.40, "MAT_METAL_IRON")

    # ---------------- 弯臂：自 2.545 起向 -Y 上拱再下钩，5 段 6 边铁杆在折点各外延 12 mm 补角 ----------------
    ARM = [
        (0.0, -0.060, 2.545),
        (0.0, -0.200, 2.750),
        (0.0, -0.380, 2.885),
        (0.0, -0.560, 2.905),
        (0.0, -0.685, 2.820),
        (0.0, -0.700, 2.730),
    ]
    for i in range(len(ARM) - 1):
        a, b = Vector(ARM[i]), Vector(ARM[i + 1])
        dn = (b - a).normalized()
        add_rod(f"Lamp_Arm_{i}", 0.027, a - dn * 0.012, b + dn * 0.012, "MAT_METAL_IRON")

    # ---------------- 挂灯笼：钩帽 + 伞顶 + 上沿环 + 玻璃灯身 + 下沿环 + 垂饰 + 8 根斜向铁肋 ----------------
    LY = -0.700
    oct_cone("Lamp_HookCap", 0.10, 0.03, 2.650, 2.730, "MAT_METAL_IRON", cy=LY)
    oct_cone("Lamp_Roof", 0.34, 0.10, 2.550, 2.650, "MAT_METAL_IRON", cy=LY)
    oct_cyl("Lamp_RimTop", 0.30, 2.515, 2.550, "MAT_METAL_IRON", cy=LY)
    oct_cone("Lamp_Glass", 0.20, 0.26, 2.215, 2.515, "MAT_LANTERN_PAPER", cy=LY)
    oct_cyl("Lamp_RimBottom", 0.24, 2.175, 2.215, "MAT_METAL_IRON", cy=LY)
    oct_cone("Lamp_Drop", 0.02, 0.10, 2.075, 2.175, "MAT_METAL_IRON", cy=LY)

    # 铁肋：底端贴玻璃下口八角顶点（af 0.20），顶端贴玻璃上口八角顶点（af 0.26）
    r_bot = (0.20 * 0.5) / C22
    r_top = (0.26 * 0.5) / C22
    for k in range(8):
        ang = math.pi / 8.0 + k * (math.pi / 4.0)
        bx, by = r_bot * math.cos(ang), LY + r_bot * math.sin(ang)
        tx, ty = r_top * math.cos(ang), LY + r_top * math.sin(ang)
        add_rod(
            f"Lamp_Cage_{k}", 0.014, (bx, by, 2.215), (tx, ty, 2.515), "MAT_METAL_IRON", sides=4
        )

    # ---------------- 按包围盒 X/Y 居中（min_z 已为 0） ----------------
    minx, maxx, miny, maxy, minz, _, _ = world_bounds()
    delta = Vector((-(minx + maxx) * 0.5, -(miny + maxy) * 0.5, -minz))
    for obj in bpy.context.scene.objects:
        obj.location = obj.location + delta
    apply_rot_scale()

    LANTERN_C = Vector((0.0, LY, 2.365))
    ax, ay, az = LANTERN_C.x + delta.x, LANTERN_C.y + delta.y, LANTERN_C.z + delta.z
    tpl.add_light_anchor("LIGHT_SDM_LAMP", (ax, ay, az))
    print(f"[LIGHT] LIGHT_SDM_LAMP @ ({ax:.4f}, {ay:.4f}, {az:.4f})")
    print(f"[RECENTRE] dx={delta.x:+.5f} dy={delta.y:+.5f} dz={delta.z:+.5f}")

    report_bounds("sdm_iron_lamp")
    tpl.validate_and_report(max_tris=900)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "sdm_iron_lamp.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\misty-lake-sdm\sdm_iron_lamp.blend"),
    )


if __name__ == "__main__":
    build()
