"""Old wooden rowboat with two oars (lake_rowboat) for Misty Lake — TASK-QUE-006 subtask A.

Spec: handoff-que/CURRENT_TASK.md §三·A.2.
Target envelope: 1.150 (X) x 3.200 (Y) x 0.620 (Z) m, min_z == 0.0, bow faces -Y.
Curved lofted hull (9 stations x 9 section points, 40 mm wall via Solidify), stern transom board,
bow stem post, two thwart benches, two oars laid across the thwarts, bow painter coil.
Tri budget: <= 1200. No LIGHT anchor. Materials: MAT_WOOD_AGED / MAT_WOOD_WARM / MAT_WOOD_DARK / MAT_ROPE_STRAW.

# ORIGINAL: 湖畔旧木舟为 TASK-QUE-006 任务单第 2 条的 C 级原创补全（平底小划艇通用形制；
# 一设雾之湖有湖畔渔舟意象，未点名具体舟只）。
"""

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

_TOOLS_DIR = Path(r"C:\dev\Gensokyo3D\tools\blender")
sys.path.insert(0, str(Path(__file__).resolve().parent))
if _TOOLS_DIR.is_dir():
    sys.path.insert(0, str(_TOOLS_DIR))
import prop_template as tpl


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


def add_rod(name, verts, radius, a, b, mat):
    """Cylinder whose axis runs from a to b."""
    a, b = Vector(a), Vector(b)
    center = (a + b) * 0.5
    depth = (b - a).length
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=center)
    obj = bpy.context.active_object
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = (b - a).normalized().to_track_quat("Z", "Y")
    return _register(obj, name, mat)


def add_oriented_box(name, size, center, direction, mat):
    """Box whose local +Z runs along `direction`, local +X kept as horizontal as possible."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    obj = bpy.context.active_object
    obj.scale = size
    d = Vector(direction).normalized()
    up = Vector((0.0, 0.0, 1.0))
    xax = up.cross(d)
    if xax.length < 1e-6:
        xax = Vector((1.0, 0.0, 0.0))
    xax.normalize()
    yax = d.cross(xax).normalized()
    m = Matrix(((xax.x, yax.x, d.x), (xax.y, yax.y, d.y), (xax.z, yax.z, d.z)))
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = m.to_quaternion()
    return _register(obj, name, mat)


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


# ---------------------------------------------------------------- hull definition
# Stations: (y, half_width_at_gunwale, z_keel, z_gunwale); bow at -Y, stern transom at +Y.
STATIONS = [
    (-1.60, 0.045, 0.300, 0.620),
    (-1.42, 0.175, 0.140, 0.560),
    (-1.15, 0.315, 0.040, 0.510),
    (-0.75, 0.455, 0.000, 0.475),
    (-0.25, 0.548, 0.000, 0.455),
    (0.25, 0.575, 0.000, 0.445),
    (0.75, 0.562, 0.000, 0.445),
    (1.20, 0.520, 0.020, 0.455),
    (1.56, 0.470, 0.090, 0.475),
]
# Section template: 9 points from port gunwale through keel to starboard gunwale.
XF = (-1.0, -0.94, -0.80, -0.56, 0.0, 0.56, 0.80, 0.94, 1.0)
ZF = (1.0, 0.62, 0.26, 0.05, 0.0, 0.05, 0.26, 0.62, 1.0)
HALF_INV = ((0.0, 0.0), (0.56, 0.05), (0.80, 0.26), (0.94, 0.62), (1.0, 1.0))  # (xf, zf) from keel to gunwale
HULL_T = 0.04
STERN_Y = 1.56


def hull_halfwidth(y: float, z: float) -> float:
    """Outer hull half-width at height z for station coordinate y (linear between stations)."""
    for (y0, w0, k0, g0), (y1, w1, k1, g1) in zip(STATIONS, STATIONS[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            w = w0 + (w1 - w0) * t
            zk = k0 + (k1 - k0) * t
            zg = g0 + (g1 - g0) * t
            if z >= zg:
                return w
            zf = max(0.0, (z - zk) / (zg - zk))
            for (xf0, zf0), (xf1, zf1) in zip(HALF_INV, HALF_INV[1:]):
                if zf0 <= zf <= zf1:
                    return w * (xf0 + (xf1 - xf0) * (zf - zf0) / (zf1 - zf0))
            return w
    return STATIONS[-1][1]


def new_mesh_object(name, verts, faces, mat, solidify=None, recalc=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    _register(obj, name, mat)
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
    if solidify is not None:
        mod = obj.modifiers.new("HullSolid", "SOLIDIFY")
        mod.thickness = solidify
        mod.offset = -1.0
        mod.use_rim = True
        mod.use_even_offset = True
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def build() -> None:
    tpl.reset_scene()

    # ---------------- 船壳：9 站位 x 9 截面点放样，Solidify 向内 40 mm 出壁厚 ----------------
    n_st = len(STATIONS)
    n_pt = len(XF)
    verts = []
    for (y, w, zk, zg) in STATIONS:
        for k in range(n_pt):
            verts.append((w * XF[k], y, zk + (zg - zk) * ZF[k]))
    faces = []
    for i in range(n_st - 1):
        for k in range(n_pt - 1):
            a = i * n_pt + k
            b = (i + 1) * n_pt + k
            c = (i + 1) * n_pt + k + 1
            d = i * n_pt + k + 1
            faces.append((a, b, c, d))
    new_mesh_object("Rowboat_Hull", verts, faces, "MAT_WOOD_AGED", solidify=HULL_T)

    # ---------------- 船尾封板（9 边轮廓挤出 5 cm，按尾站截面放大 6%，外翻成尾板） ----------------
    ys_, ws_, ks_, gs_ = STATIONS[-1]
    outline = [(ws_ * XF[k], ys_, ks_ + (gs_ - ks_) * ZF[k]) for k in range(n_pt)]
    cx = sum(p[0] for p in outline) / n_pt
    cz = sum(p[2] for p in outline) / n_pt
    scl = 1.06
    back = [(cx + (p[0] - cx) * scl, 1.600, cz + (p[2] - cz) * scl) for p in outline]
    front = [(p[0], 1.550, p[2]) for p in back]
    tv = back + front
    tf = [tuple(range(n_pt)), tuple(range(n_pt, 2 * n_pt))]
    for k in range(n_pt):
        k2 = (k + 1) % n_pt
        tf.append((k, k2, n_pt + k2, n_pt + k))
    new_mesh_object("Rowboat_Transom", tv, tf, "MAT_WOOD_AGED", recalc=True)

    # ---------------- 船首柱（压住首站接缝，z 0.30-0.62） ----------------
    add_box("Rowboat_StemPost", (0.090, 0.100, 0.320), (0.0, -1.550, 0.460), "MAT_WOOD_WARM")

    # ---------------- 两条坐板（搁在船中段两处，顶面 z=0.35） ----------------
    # 船壳沿 Y 收窄，坐板两端要按「板长范围里最窄处」的船宽定尺寸；每侧再嵌入船壁 2 cm。
    THWART_TOP = 0.350
    THWART_T = 0.045
    THWART_LEN_Y = 0.26
    for i, yc in enumerate((-0.50, 0.65)):
        half = min(
            hull_halfwidth(yc + dy, z)
            for dy in (-THWART_LEN_Y * 0.5, THWART_LEN_Y * 0.5)
            for z in (THWART_TOP - THWART_T, THWART_TOP)
        ) - 0.02
        add_box(
            f"Rowboat_Thwart_{i}", (2.0 * half, THWART_LEN_Y, THWART_T),
            (0.0, yc, THWART_TOP - THWART_T / 2.0), "MAT_WOOD_WARM",
        )
        print(f"[THWART] {i} y={yc:+.2f} width={2.0 * half:.4f}")

    # ---------------- 两支斜放木桨：桨杆（6 边）+ 桨叶（扁盒，随桨轴定向） ----------------
    # 桨 A 平搁在两条坐板上（杆底 0.35+0.026）；桨 B 从桨 A 上方斜跨而过（交叉处净空 5 mm）。
    OA_H, OA_T = Vector((0.34, 1.42, 0.376)), Vector((-0.22, -1.05, 0.376))
    OB_H, OB_T = Vector((-0.36, 1.34, 0.452)), Vector((0.28, -0.92, 0.418))
    for idx, (H, T) in enumerate(((OA_H, OA_T), (OB_H, OB_T))):
        d = T - H
        L = d.length
        dn = d.normalized()
        blade_c = T - dn * 0.26
        shaft_end = T - dn * 0.50
        add_rod(f"Rowboat_OarShaft_{idx}", 6, 0.026, H, shaft_end, "MAT_WOOD_AGED")
        add_oriented_box(f"Rowboat_OarBlade_{idx}", (0.150, 0.024, 0.520), blade_c, d, "MAT_WOOD_WARM")
        print(f"[OAR] {idx} L={L:.4f} handle=({H.x:.2f},{H.y:.2f},{H.z:.3f}) tip=({T.x:.2f},{T.y:.2f},{T.z:.3f})")

    # ---------------- 船首缆绳盘（8 边扁圆盘，落在船首内底上） ----------------
    add_cyl("Rowboat_PainterCoil", 8, 0.105, 0.050, (0.04, -1.02, 0.112), "MAT_ROPE_STRAW")

    apply_rot_scale()
    report_bounds("lake_rowboat")
    tpl.validate_and_report(max_tris=1200)

    repo_root = Path(r"C:\dev\Gensokyo3D")
    tpl.export_glb(
        output_path=repo_root / "public" / "assets" / "models" / "lake_rowboat.glb",
        blend_archive_path=Path(r"g:\我的云端硬盘\Gensokyo3D\assets-src\misty-lake-sdm\lake_rowboat.blend"),
    )


if __name__ == "__main__":
    build()
