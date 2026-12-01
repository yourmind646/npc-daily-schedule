"""
Процедурная генерация стилизованных 3D-моделей (low-poly storybook village)
для курсовой работы «Разработка системы ИИ для управления распорядком дня NPC».

Запуск:
    flatpak run org.blender.Blender --background --python blender/generate_village_assets.py

Экспортирует FBX-модели напрямую в UnityProject/Assets/_Project/Models/
и рендерит превью-лист в blender/preview_assets.png для визуальной проверки.
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
EXPORT_DIR = os.path.join(REPO_ROOT, "UnityProject", "Assets", "_Project", "Models")
PREVIEW_PATH = os.path.join(SCRIPT_DIR, "preview_assets.png")

os.makedirs(EXPORT_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Единая цветовая палитра (согласована с VillagePalette.cs в Unity)
# ---------------------------------------------------------------------------
PALETTE_HEX = {
    "Mat_Plaster":         "#EFE2C9",
    "Mat_PlasterWarm":     "#E3CFB0",
    "Mat_Timber":          "#6E4B32",
    "Mat_TimberDark":      "#472E1E",
    "Mat_Stone":           "#9C9488",
    "Mat_StoneDark":       "#6F6A63",
    "Mat_RoofTerracotta":  "#B84E35",
    "Mat_RoofBlue":        "#3B6480",
    "Mat_RoofOchre":       "#C98A2B",
    "Mat_RoofBrown":       "#7C4D34",
    "Mat_AwningRed":       "#C85A3A",
    "Mat_AwningBlue":      "#3B6E8C",
    "Mat_AwningOchre":     "#D99B2B",
    "Mat_AwningCream":     "#F5EBDC",
    "Mat_WindowGlow":      "#FFB84D",
    "Mat_LanternGlow":     "#FFD073",
    "Mat_Iron":            "#3A3D45",
    "Mat_Water":           "#4A90A4",
    "Mat_FoliageMain":     "#58874E",
    "Mat_FoliageLight":    "#74A35D",
    "Mat_FoliagePine":     "#3D6B48",
    "Mat_GoodsRed":        "#C94438",
    "Mat_GoodsGold":       "#E5A93C",
    "Mat_GoodsGreen":      "#6A994E",
    "Mat_Bread":           "#D49448",
    "Mat_Skin":            "#F0C3A0",
    "Mat_HairBrown":       "#5A3A28",
    "Mat_HairBlonde":      "#D6A44B",
    "Mat_TunicCream":      "#F3E8D4",
    "Mat_MerchantApron":   "#C85A3A",
    "Mat_BakerDress":      "#D99B2B",
    "Mat_BakerApron":      "#FAF4E8",
    "Mat_GuardBlue":       "#3B6E8C",
    "Mat_Steel":           "#9AA5B1",
    "Mat_Boots":           "#3E2A1E",
    "Mat_Gold":            "#E6B33E",
}


def hex_to_linear_rgba(h: str):
    h = h.lstrip("#")
    r, g, b = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]

    def srgb_to_lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), 1.0)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_mat(name: str):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgba = hex_to_linear_rgba(PALETTE_HEX[name])
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        roughness = 0.85
        metallic = 0.0
        if name in ("Mat_Iron", "Mat_Steel", "Mat_Gold"):
            metallic = 0.75
            roughness = 0.35
        elif name in ("Mat_Water",):
            roughness = 0.15
        elif name in ("Mat_WindowGlow", "Mat_LanternGlow"):
            roughness = 0.25
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = rgba
                bsdf.inputs["Emission Strength"].default_value = 1.8
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
    mat.diffuse_color = rgba
    return mat


def assign_mat(obj, mat_name: str):
    mat = get_mat(mat_name)
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat


def make_box(name, size, loc, mat_name, rot=(0, 0, 0), parent=None):
    """Создаёт прямоугольный параллелепипед с заданным размером (sx, sy, sz) и центром loc."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign_mat(obj, mat_name)
    if parent:
        obj.parent = parent
    return obj


def make_cyl(name, radius, depth, loc, mat_name, verts=10, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot
    )
    obj = bpy.context.active_object
    obj.name = name
    assign_mat(obj, mat_name)
    if parent:
        obj.parent = parent
    return obj


def make_cone(name, r1, r2, depth, loc, mat_name, verts=8, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cone_add(
        vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot
    )
    obj = bpy.context.active_object
    obj.name = name
    assign_mat(obj, mat_name)
    if parent:
        obj.parent = parent
    return obj


def make_ico(name, radius, loc, mat_name, subdiv=2, scale=(1, 1, 1), rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_ico_sphere_add(
        subdivisions=subdiv, radius=radius, location=loc, rotation=rot
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign_mat(obj, mat_name)
    if parent:
        obj.parent = parent
    return obj


def make_gable_roof(name, width_x, depth_y, height_z, base_z, mat_name, overhang=0.35, ridge_along_x=True, parent=None):
    """Создаёт двускатную крышу (призму-фронтон + выступающие скаты)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    hx = width_x * 0.5 + overhang
    hy = depth_y * 0.5 + overhang
    thick = 0.14

    if ridge_along_x:
        # Конёк вдоль оси X, скаты вдоль +Y и -Y
        v0 = bm.verts.new((-hx, -hy, base_z))
        v1 = bm.verts.new((hx, -hy, base_z))
        v2 = bm.verts.new((hx, hy, base_z))
        v3 = bm.verts.new((-hx, hy, base_z))
        v4 = bm.verts.new((-hx, 0.0, base_z + height_z))
        v5 = bm.verts.new((hx, 0.0, base_z + height_z))
    else:
        # Конёк вдоль оси Y, скаты вдоль +X и -X
        v0 = bm.verts.new((-hx, -hy, base_z))
        v1 = bm.verts.new((-hx, hy, base_z))
        v2 = bm.verts.new((hx, hy, base_z))
        v3 = bm.verts.new((hx, -hy, base_z))
        v4 = bm.verts.new((0.0, -hy, base_z + height_z))
        v5 = bm.verts.new((0.0, hy, base_z + height_z))

    bm.faces.new((v0, v1, v5, v4))
    bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v3, v0, v4))
    bm.faces.new((v1, v2, v5))
    bm.faces.new((v0, v3, v2, v1))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    assign_mat(obj, mat_name)
    if parent:
        obj.parent = parent
    return obj


def join_objects(objs, final_name):
    """Объединяет список объектов в один чистый меш с pivot в (0,0,0)."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    res = bpy.context.active_object
    res.name = final_name
    # Устанавливаем origin в (0, 0, 0)
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    return res


def export_fbx(objs, filename, bake_transform=True):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    out_path = os.path.join(EXPORT_DIR, filename)
    bpy.ops.export_scene.fbx(
        filepath=out_path,
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z',
        axis_up='Y',
        bake_space_transform=bake_transform,
        object_types={'EMPTY', 'MESH'},
        mesh_smooth_type='FACE',
        add_leaf_bones=False,
    )
    print(f"[Blender] Exported {out_path}")


def add_window(parts, name_prefix, loc, width=0.85, height=0.95, rot_z=0.0, add_flowerbox=False):
    """Стилизованное окно с рамой, переплётом и светящимся стеклом."""
    rot = (0, 0, rot_z)
    # Стекло (чуть утоплено)
    glass = make_box(f"{name_prefix}_Glass", (width, 0.08, height), loc, "Mat_WindowGlow", rot=rot)
    parts.append(glass)
    # Рама (4 бруска + крестовина)
    r_mat = Matrix.Rotation(rot_z, 4, 'Z')
    base = Vector(loc)

    def offset_box(suffix, size, local_off, mat="Mat_TimberDark"):
        world_p = base + (r_mat @ Vector(local_off))
        parts.append(make_box(f"{name_prefix}_{suffix}", size, world_p, mat, rot=rot))

    offset_box("Top", (width + 0.16, 0.14, 0.10), (0, 0.02, height * 0.5 + 0.04))
    offset_box("Bot", (width + 0.22, 0.18, 0.10), (0, 0.04, -height * 0.5 - 0.04))
    offset_box("Left", (0.10, 0.14, height), (-width * 0.5 - 0.04, 0.02, 0))
    offset_box("Right", (0.10, 0.14, height), (width * 0.5 + 0.04, 0.02, 0))
    offset_box("MullionV", (0.06, 0.12, height), (0, 0.03, 0))
    offset_box("MullionH", (width, 0.12, 0.06), (0, 0.03, 0))

    if add_flowerbox:
        offset_box("Box", (width + 0.10, 0.24, 0.20), (0, 0.16, -height * 0.5 - 0.18), "Mat_Timber")
        offset_box("Leaves", (width, 0.18, 0.14), (0, 0.16, -height * 0.5 - 0.04), "Mat_FoliageLight")
        offset_box("Flower1", (0.12, 0.12, 0.10), (-0.22, 0.18, -height * 0.5 + 0.03), "Mat_GoodsRed")
        offset_box("Flower2", (0.12, 0.12, 0.10), (0.18, 0.18, -height * 0.5 + 0.03), "Mat_GoodsGold")


def add_timber_framing(parts, prefix, wx, wy, base_z, height):
    """Фахверковые деревянные балки по углам и поясам здания."""
    t = 0.18
    hx, hy = wx * 0.5, wy * 0.5
    cz = base_z + height * 0.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(make_box(f"{prefix}_Corner_{sx}_{sy}", (t, t, height), (sx * hx, sy * hy, cz), "Mat_TimberDark"))
    # Верхняя и средняя обвязка
    for z in (base_z + height - 0.08, base_z + height * 0.52):
        parts.append(make_box(f"{prefix}_BeltFX_{z:.1f}", (wx + 0.16, 0.12, 0.14), (0, hy, z), "Mat_TimberDark"))
        parts.append(make_box(f"{prefix}_BeltBX_{z:.1f}", (wx + 0.16, 0.12, 0.14), (0, -hy, z), "Mat_TimberDark"))
        parts.append(make_box(f"{prefix}_BeltRY_{z:.1f}", (0.12, wy + 0.16, 0.14), (hx, 0, z), "Mat_TimberDark"))
        parts.append(make_box(f"{prefix}_BeltLY_{z:.1f}", (0.12, wy + 0.16, 0.14), (-hx, 0, z), "Mat_TimberDark"))


def add_striped_awning(parts, prefix, width_x, depth_y, top_z, front_y, col1, col2, stripes=7):
    """Полосатый тканевый козырёк над лавкой / пекарней / прилавком."""
    sw = width_x / stripes
    slope_angle = math.radians(20.0)
    for i in range(stripes):
        x = -width_x * 0.5 + sw * (i + 0.5)
        mat = col1 if i % 2 == 0 else col2
        parts.append(make_box(
            f"{prefix}_Stripe_{i}",
            (sw + 0.01, depth_y, 0.08),
            (x, front_y + depth_y * 0.45, top_z - 0.18),
            mat,
            rot=(-slope_angle, 0, 0),
        ))
        # Фестон спереди
        parts.append(make_box(
            f"{prefix}_Valance_{i}",
            (sw + 0.01, 0.06, 0.22),
            (x, front_y + depth_y * 0.90, top_z - 0.44),
            mat,
        ))
    # Опорные бруски
    for sx in (-1, 1):
        parts.append(make_box(
            f"{prefix}_Pole_{sx}",
            (0.09, 0.09, top_z - 0.35),
            (sx * (width_x * 0.5 - 0.12), front_y + depth_y * 0.85, (top_z - 0.35) * 0.5),
            "Mat_Timber",
        ))


# ---------------------------------------------------------------------------
# 1. Лавка торговца (MerchantShop.fbx) — фасад смотрит по +Y (в Unity -Z -> повернём при расстановке)
# ---------------------------------------------------------------------------
def build_merchant_shop():
    clear_scene()
    parts = []
    # Каменный цоколь
    parts.append(make_box("Foundation", (5.6, 4.6, 0.45), (0, 0, 0.225), "Mat_Stone"))
    # Основной корпус (штукатурка)
    parts.append(make_box("Walls", (5.2, 4.2, 2.75), (0, 0, 0.45 + 1.375), "Mat_Plaster"))
    add_timber_framing(parts, "Shop", 5.2, 4.2, 0.45, 2.75)
    # Двускатная терракотовая крыша
    parts.append(make_gable_roof("Roof", 5.4, 4.4, 2.0, 3.15, "Mat_RoofTerracotta", overhang=0.45, ridge_along_x=True))
    # Коньковая балка
    parts.append(make_box("RidgeBeam", (6.4, 0.20, 0.22), (0, 0, 5.18), "Mat_TimberDark"))
    # Каменная труба
    parts.append(make_box("Chimney", (0.75, 0.75, 1.8), (1.7, -0.8, 4.5), "Mat_StoneDark"))
    parts.append(make_box("ChimneyCap", (0.92, 0.92, 0.16), (1.7, -0.8, 5.42), "Mat_Stone"))
    # Дверь слева на фасаде (+Y)
    parts.append(make_box("DoorFrame", (1.15, 0.18, 2.15), (-1.45, 2.12, 1.50), "Mat_TimberDark"))
    parts.append(make_box("DoorPanel", (0.95, 0.12, 2.00), (-1.45, 2.14, 1.45), "Mat_Timber"))
    parts.append(make_box("DoorHandle", (0.12, 0.12, 0.12), (-1.12, 2.22, 1.35), "Mat_Gold"))
    parts.append(make_box("DoorStep", (1.35, 0.65, 0.24), (-1.45, 2.45, 0.12), "Mat_Stone"))
    # Витринное окно и внешний прилавок справа на фасаде
    add_window(parts, "ShopFrontWin", (0.95, 2.13, 1.90), width=1.8, height=1.1, rot_z=0.0)
    parts.append(make_box("CounterBase", (2.3, 0.75, 0.95), (0.95, 2.65, 0.475), "Mat_Timber"))
    parts.append(make_box("CounterTop", (2.48, 0.90, 0.12), (0.95, 2.65, 0.98), "Mat_TimberDark"))
    # Товары на прилавке (ящики, фрукты, кувшин)
    parts.append(make_box("GoodsCrate", (0.60, 0.45, 0.30), (0.25, 2.65, 1.19), "Mat_Timber"))
    parts.append(make_ico("Apple1", 0.11, (0.14, 2.62, 1.36), "Mat_GoodsRed", subdiv=1))
    parts.append(make_ico("Apple2", 0.11, (0.34, 2.68, 1.36), "Mat_GoodsGreen", subdiv=1))
    parts.append(make_cyl("GoldJar", 0.14, 0.36, (1.45, 2.65, 1.22), "Mat_GoodsGold", verts=8))
    parts.append(make_box("ClothRoll", (0.50, 0.22, 0.22), (0.95, 2.65, 1.15), "Mat_GuardBlue"))
    # Полосатый навес над фасадом
    add_striped_awning(parts, "ShopAwning", 3.1, 1.35, 2.95, 2.12, "Mat_AwningRed", "Mat_AwningCream", stripes=7)
    # Вывеска на кронштейне
    parts.append(make_box("SignArm", (0.10, 0.85, 0.10), (-2.35, 2.55, 2.85), "Mat_Iron"))
    parts.append(make_box("SignBoard", (0.08, 0.72, 0.52), (-2.35, 2.68, 2.48), "Mat_Timber"))
    parts.append(make_cyl("SignCoin", 0.16, 0.12, (-2.35, 2.68, 2.48), "Mat_Gold", verts=10, rot=(0, math.pi * 0.5, 0)))
    # Боковые окна
    add_window(parts, "ShopSideR", (2.63, 0.0, 1.85), width=0.95, height=0.95, rot_z=-math.pi * 0.5, add_flowerbox=True)
    add_window(parts, "ShopSideL", (-2.63, 0.0, 1.85), width=0.95, height=0.95, rot_z=math.pi * 0.5)

    mesh_obj = join_objects(parts, "MerchantShop")
    export_fbx([mesh_obj], "MerchantShop.fbx")


# ---------------------------------------------------------------------------
# 2. Дом торговца (MerchantHouse.fbx)
# ---------------------------------------------------------------------------
def build_merchant_house():
    clear_scene()
    parts = []
    parts.append(make_box("Foundation", (5.2, 4.6, 0.42), (0, 0, 0.21), "Mat_Stone"))
    parts.append(make_box("Walls", (4.8, 4.2, 2.65), (0, 0, 0.42 + 1.325), "Mat_PlasterWarm"))
    add_timber_framing(parts, "House", 4.8, 4.2, 0.42, 2.65)
    parts.append(make_gable_roof("Roof", 5.0, 4.4, 2.25, 3.02, "Mat_RoofBrown", overhang=0.45, ridge_along_x=True))
    parts.append(make_box("RidgeBeam", (6.0, 0.18, 0.20), (0, 0, 5.28), "Mat_TimberDark"))
    # Слуховое окно на крыше (дормер)
    parts.append(make_box("DormerBody", (1.22, 1.35, 0.95), (0, 1.15, 4.02), "Mat_Plaster"))
    parts.append(make_gable_roof("DormerRoof", 1.38, 1.50, 0.62, 4.48, "Mat_RoofBrown", overhang=0.14, ridge_along_x=False))
    add_window(parts, "DormerWin", (0, 1.84, 4.02), width=0.68, height=0.60, rot_z=0.0)
    # Труба
    parts.append(make_box("Chimney", (0.72, 0.72, 1.9), (-1.55, -0.75, 4.6), "Mat_StoneDark"))
    parts.append(make_box("ChimneyCap", (0.88, 0.88, 0.15), (-1.55, -0.75, 5.56), "Mat_Stone"))
    # Крыльцо и дверь
    parts.append(make_box("PorchDeck", (1.6, 1.0, 0.30), (-0.95, 2.55, 0.15), "Mat_Timber"))
    parts.append(make_box("PorchRoof", (1.8, 1.15, 0.12), (-0.95, 2.60, 2.65), "Mat_RoofBrown", rot=(math.radians(-14), 0, 0)))
    for sx in (-1, 1):
        parts.append(make_box(f"PorchPost_{sx}", (0.11, 0.11, 2.35), (-0.95 + sx * 0.72, 2.98, 1.45), "Mat_TimberDark"))
    parts.append(make_box("DoorFrame", (1.1, 0.16, 2.05), (-0.95, 2.12, 1.44), "Mat_TimberDark"))
    parts.append(make_box("DoorPanel", (0.92, 0.11, 1.92), (-0.95, 2.14, 1.39), "Mat_Timber"))
    # Окна с цветочницами
    add_window(parts, "HouseFrontWin", (1.15, 2.13, 1.78), width=1.0, height=0.95, rot_z=0.0, add_flowerbox=True)
    add_window(parts, "HouseSideR", (2.43, 0.0, 1.78), width=0.9, height=0.9, rot_z=-math.pi * 0.5, add_flowerbox=True)
    add_window(parts, "HouseSideL", (-2.43, 0.0, 1.78), width=0.9, height=0.9, rot_z=math.pi * 0.5)

    mesh_obj = join_objects(parts, "MerchantHouse")
    export_fbx([mesh_obj], "MerchantHouse.fbx")


# ---------------------------------------------------------------------------
# 3. Пекарня (BakeryBuilding.fbx)
# ---------------------------------------------------------------------------
def build_bakery():
    clear_scene()
    parts = []
    parts.append(make_box("Foundation", (5.4, 4.4, 0.42), (0, 0, 0.21), "Mat_Stone"))
    parts.append(make_box("Walls", (5.0, 4.0, 2.65), (0, 0, 0.42 + 1.325), "Mat_Plaster"))
    add_timber_framing(parts, "Bakery", 5.0, 4.0, 0.42, 2.65)
    parts.append(make_gable_roof("Roof", 5.2, 4.2, 2.05, 3.02, "Mat_RoofOchre", overhang=0.42, ridge_along_x=True))
    parts.append(make_box("RidgeBeam", (6.1, 0.18, 0.20), (0, 0, 5.08), "Mat_TimberDark"))
    # Боковая каменная печь с куполом и дымоходом
    parts.append(make_cyl("OvenBase", 1.05, 1.5, (-2.7, -0.3, 0.75), "Mat_Stone", verts=10))
    parts.append(make_ico("OvenDome", 1.02, (-2.7, -0.3, 1.48), "Mat_StoneDark", subdiv=2, scale=(1, 1, 0.7)))
    parts.append(make_cyl("OvenChimney", 0.34, 2.6, (-2.85, -0.3, 3.2), "Mat_StoneDark", verts=8))
    # Дверь и окно-витрина с хлебом
    parts.append(make_box("DoorFrame", (1.1, 0.16, 2.05), (1.35, 2.02, 1.44), "Mat_TimberDark"))
    parts.append(make_box("DoorPanel", (0.92, 0.11, 1.92), (1.35, 2.04, 1.39), "Mat_Timber"))
    add_window(parts, "BakeryWin", (-0.80, 2.03, 1.85), width=1.6, height=1.0, rot_z=0.0)
    parts.append(make_box("BreadShelf", (1.9, 0.55, 0.85), (-0.80, 2.38, 0.425), "Mat_Timber"))
    # Буханки хлеба
    for i, bx in enumerate((-1.35, -0.95, -0.55, -0.15)):
        parts.append(make_ico(f"Loaf_{i}", 0.18, (bx, 2.40, 0.93), "Mat_Bread", subdiv=1, scale=(1.3, 0.85, 0.7)))
    add_striped_awning(parts, "BakeryAwning", 2.4, 1.15, 2.85, 2.02, "Mat_AwningOchre", "Mat_AwningCream", stripes=6)
    add_window(parts, "BakerySideR", (2.53, 0.0, 1.80), width=0.9, height=0.9, rot_z=-math.pi * 0.5, add_flowerbox=True)

    mesh_obj = join_objects(parts, "BakeryBuilding")
    export_fbx([mesh_obj], "BakeryBuilding.fbx")


# ---------------------------------------------------------------------------
# 4. Таверна (TavernBuilding.fbx) — 2-этажная с нависающим верхним этажом
# ---------------------------------------------------------------------------
def build_tavern():
    clear_scene()
    parts = []
    # 1 этаж (камень + штукатурка)
    parts.append(make_box("Foundation", (7.0, 5.4, 0.45), (0, 0, 0.225), "Mat_StoneDark"))
    parts.append(make_box("Floor1", (6.4, 4.8, 2.45), (0, 0, 0.45 + 1.225), "Mat_Stone"))
    # 2 этаж (нависает на 0.35 м с каждой стороны — классический фахверк)
    parts.append(make_box("Floor2", (7.1, 5.5, 2.35), (0, 0, 2.90 + 1.175), "Mat_Plaster"))
    add_timber_framing(parts, "TavernF2", 7.1, 5.5, 2.90, 2.35)
    # Крыша
    parts.append(make_gable_roof("Roof", 7.3, 5.7, 2.35, 5.20, "Mat_RoofBlue", overhang=0.50, ridge_along_x=True))
    parts.append(make_box("RidgeBeam", (8.4, 0.22, 0.24), (0, 0, 7.58), "Mat_TimberDark"))
    # Труба
    parts.append(make_box("Chimney", (0.85, 0.85, 2.0), (2.2, -1.1, 6.7), "Mat_StoneDark"))
    parts.append(make_box("ChimneyCap", (1.02, 1.02, 0.16), (2.2, -1.1, 7.72), "Mat_Stone"))
    # Двойная дверь с крыльцом
    parts.append(make_box("PorchBase", (2.4, 1.1, 0.32), (0, 2.85, 0.16), "Mat_Stone"))
    parts.append(make_box("DoorFrame", (1.65, 0.20, 2.15), (0, 2.42, 1.50), "Mat_TimberDark"))
    parts.append(make_box("DoorPanel", (1.42, 0.12, 2.00), (0, 2.44, 1.45), "Mat_Timber"))
    # Окна 1-го и 2-го этажа (тёплый свет вечером!)
    add_window(parts, "TavWin1L", (-1.95, 2.43, 1.70), width=1.15, height=0.95, rot_z=0.0)
    add_window(parts, "TavWin1R", (1.95, 2.43, 1.70), width=1.15, height=0.95, rot_z=0.0)
    add_window(parts, "TavWin2L", (-2.0, 2.78, 4.10), width=1.05, height=0.95, rot_z=0.0, add_flowerbox=True)
    add_window(parts, "TavWin2C", (0.0, 2.78, 4.10), width=1.05, height=0.95, rot_z=0.0, add_flowerbox=True)
    add_window(parts, "TavWin2R", (2.0, 2.78, 4.10), width=1.05, height=0.95, rot_z=0.0, add_flowerbox=True)
    add_window(parts, "TavSideR", (3.58, 0.0, 4.10), width=1.1, height=0.95, rot_z=-math.pi * 0.5)
    add_window(parts, "TavSideL", (-3.58, 0.0, 4.10), width=1.1, height=0.95, rot_z=math.pi * 0.5)
    # Вывеска таверны (кружка)
    parts.append(make_box("SignArm", (0.10, 1.0, 0.10), (1.35, 3.15, 2.85), "Mat_Iron"))
    parts.append(make_box("SignBoard", (0.08, 0.85, 0.62), (1.35, 3.30, 2.42), "Mat_TimberDark"))
    parts.append(make_cyl("MugIcon", 0.16, 0.30, (1.35, 3.30, 2.42), "Mat_Gold", verts=8))

    mesh_obj = join_objects(parts, "TavernBuilding")
    export_fbx([mesh_obj], "TavernBuilding.fbx")


# ---------------------------------------------------------------------------
# 5. Сторожевая башня (GuardTower.fbx)
# ---------------------------------------------------------------------------
def build_guard_tower():
    clear_scene()
    parts = []
    parts.append(make_box("TowerBase", (3.4, 3.4, 3.6), (0, 0, 1.8), "Mat_Stone"))
    parts.append(make_box("TowerTrim", (3.7, 3.7, 0.28), (0, 0, 3.65), "Mat_StoneDark"))
    parts.append(make_box("TowerUpper", (3.85, 3.85, 1.75), (0, 0, 4.65), "Mat_PlasterWarm"))
    add_timber_framing(parts, "Tower", 3.85, 3.85, 3.78, 1.75)
    # Пирамидальная крыша + шпиль
    parts.append(make_cone("Roof", 3.05, 0.08, 2.35, (0, 0, 6.65), "Mat_RoofBlue", verts=4, rot=(0, 0, math.pi * 0.25)))
    parts.append(make_cyl("Spire", 0.06, 0.9, (0, 0, 8.1), "Mat_Iron", verts=6))
    parts.append(make_box("Pennant", (0.65, 0.05, 0.28), (0.34, 0, 8.35), "Mat_AwningRed"))
    # Дверь и окна-бойницы
    parts.append(make_box("Door", (1.05, 0.16, 2.0), (0, 1.72, 1.0), "Mat_TimberDark"))
    add_window(parts, "TowerWinF", (0, 1.95, 4.65), width=0.85, height=0.80, rot_z=0.0)
    add_window(parts, "TowerWinR", (1.95, 0, 4.65), width=0.85, height=0.80, rot_z=-math.pi * 0.5)
    add_window(parts, "TowerWinL", (-1.95, 0, 4.65), width=0.85, height=0.80, rot_z=math.pi * 0.5)

    mesh_obj = join_objects(parts, "GuardTower")
    export_fbx([mesh_obj], "GuardTower.fbx")


# ---------------------------------------------------------------------------
# 6. Рыночные прилавки (MarketStallRed.fbx, MarketStallBlue.fbx)
# ---------------------------------------------------------------------------
def build_market_stall(filename, col1, goods_style="fruits"):
    clear_scene()
    parts = []
    # Стол и стойки
    parts.append(make_box("CounterBody", (3.0, 1.25, 0.90), (0, 0, 0.45), "Mat_Timber"))
    parts.append(make_box("CounterTop", (3.18, 1.42, 0.10), (0, 0, 0.93), "Mat_TimberDark"))
    for sx in (-1, 1):
        parts.append(make_box(f"PostF_{sx}", (0.12, 0.12, 2.55), (sx * 1.45, 0.58, 1.275), "Mat_TimberDark"))
        parts.append(make_box(f"PostB_{sx}", (0.12, 0.12, 2.85), (sx * 1.45, -0.58, 1.425), "Mat_TimberDark"))
    # Полосатый тент
    stripes = 7
    sw = 3.3 / stripes
    for i in range(stripes):
        x = -1.65 + sw * (i + 0.5)
        mat = col1 if i % 2 == 0 else "Mat_AwningCream"
        parts.append(make_box(f"Canopy_{i}", (sw + 0.01, 1.85, 0.09), (x, 0.0, 2.70), mat, rot=(math.radians(-12), 0, 0)))
        parts.append(make_box(f"Fringe_{i}", (sw + 0.01, 0.06, 0.22), (x, 0.90, 2.42), mat))
    # Товары на прилавке
    if goods_style == "fruits":
        for i, gx in enumerate((-0.95, 0.0, 0.95)):
            parts.append(make_box(f"Crate_{i}", (0.72, 0.58, 0.24), (gx, 0.08, 1.10), "Mat_Timber"))
        for gx, mat in ((-1.10, "Mat_GoodsRed"), (-0.82, "Mat_GoodsRed"), (-0.96, "Mat_GoodsRed"),
                        (-0.14, "Mat_GoodsGreen"), (0.14, "Mat_GoodsGreen"), (0.0, "Mat_GoodsGreen"),
                        (0.82, "Mat_GoodsGold"), (1.10, "Mat_GoodsGold"), (0.96, "Mat_GoodsGold")):
            parts.append(make_ico(f"Fruit_{gx:.2f}", 0.12, (gx, 0.08, 1.28), mat, subdiv=1))
    else:
        for i, gx in enumerate((-1.0, -0.35, 0.35, 1.0)):
            parts.append(make_cyl(f"Pot_{i}", 0.18, 0.42 if i % 2 == 0 else 0.30, (gx, 0.05, 1.15), "Mat_AwningRed" if i % 2 == 0 else "Mat_GoodsGold", verts=8))
        parts.append(make_box("BoltCloth", (0.75, 0.26, 0.26), (0.0, -0.28, 1.11), "Mat_GuardBlue"))

    mesh_obj = join_objects(parts, filename.replace(".fbx", ""))
    export_fbx([mesh_obj], filename)


# ---------------------------------------------------------------------------
# 7. Городской колодец (TownWell.fbx)
# ---------------------------------------------------------------------------
def build_town_well():
    clear_scene()
    parts = []
    # Кольцо из каменных блоков (12-гранный полый цилиндр из блоков)
    parts.append(make_cyl("WellBase", 1.25, 0.25, (0, 0, 0.125), "Mat_StoneDark", verts=12))
    num_stones = 12
    for i in range(num_stones):
        ang = i * (2.0 * math.pi / num_stones)
        r = 0.96
        parts.append(make_box(
            f"Stone_{i}", (0.56, 0.34, 0.85),
            (math.cos(ang) * r, math.sin(ang) * r, 0.65),
            "Mat_Stone" if i % 2 == 0 else "Mat_StoneDark",
            rot=(0, 0, ang + math.pi * 0.5),
        ))
    # Вода внутри
    parts.append(make_cyl("Water", 0.86, 0.10, (0, 0, 0.62), "Mat_Water", verts=12))
    # Опоры и крыша колодца
    parts.append(make_box("PostL", (0.14, 0.14, 2.0), (-0.98, 0, 1.85), "Mat_TimberDark"))
    parts.append(make_box("PostR", (0.14, 0.14, 2.0), (0.98, 0, 1.85), "Mat_TimberDark"))
    parts.append(make_cyl("Windlass", 0.09, 2.15, (0, 0, 1.75), "Mat_Timber", verts=8, rot=(0, math.pi * 0.5, 0)))
    parts.append(make_cyl("Bucket", 0.18, 0.28, (0, 0, 1.25), "Mat_TimberDark", verts=8))
    parts.append(make_gable_roof("WellRoof", 2.2, 1.8, 0.95, 2.70, "Mat_RoofTerracotta", overhang=0.25, ridge_along_x=True))

    mesh_obj = join_objects(parts, "TownWell")
    export_fbx([mesh_obj], "TownWell.fbx")


# ---------------------------------------------------------------------------
# 8. Уличный фонарь (StreetLantern.fbx)
# ---------------------------------------------------------------------------
def build_street_lantern():
    clear_scene()
    parts = []
    parts.append(make_cyl("Plinth", 0.24, 0.45, (0, 0, 0.225), "Mat_StoneDark", verts=6))
    parts.append(make_cyl("Pole", 0.08, 3.10, (0, 0, 1.95), "Mat_Iron", verts=8))
    parts.append(make_box("Bracket", (0.08, 0.62, 0.08), (0, 0.28, 3.40), "Mat_Iron"))
    parts.append(make_box("Brace", (0.06, 0.45, 0.06), (0, 0.20, 3.16), "Mat_Iron", rot=(math.radians(40), 0, 0)))
    # Корпус фонаря
    parts.append(make_cone("LanternCap", 0.24, 0.04, 0.22, (0, 0.52, 3.22), "Mat_Iron", verts=6))
    parts.append(make_cyl("LanternGlass", 0.15, 0.34, (0, 0.52, 2.95), "Mat_LanternGlow", verts=6))
    parts.append(make_cone("LanternBot", 0.17, 0.05, 0.12, (0, 0.52, 2.73), "Mat_Iron", verts=6, rot=(math.pi, 0, 0)))

    mesh_obj = join_objects(parts, "StreetLantern")
    export_fbx([mesh_obj], "StreetLantern.fbx")


# ---------------------------------------------------------------------------
# 9. Деревья (StylizedTree.fbx, PineTree.fbx)
# ---------------------------------------------------------------------------
def build_stylized_tree():
    clear_scene()
    parts = []
    parts.append(make_cone("Trunk", 0.34, 0.18, 2.2, (0, 0, 1.1), "Mat_Timber", verts=7))
    parts.append(make_ico("CrownMain", 1.35, (0, 0, 3.15), "Mat_FoliageMain", subdiv=2, scale=(1.1, 1.05, 0.92)))
    parts.append(make_ico("CrownL", 0.95, (-0.75, 0.35, 2.75), "Mat_FoliageLight", subdiv=2, scale=(1.0, 0.95, 0.85)))
    parts.append(make_ico("CrownR", 0.88, (0.72, -0.30, 2.85), "Mat_FoliageLight", subdiv=2, scale=(1.0, 0.95, 0.85)))
    parts.append(make_ico("CrownTop", 0.82, (0.10, 0.15, 3.95), "Mat_FoliageLight", subdiv=2, scale=(1.0, 1.0, 0.80)))

    mesh_obj = join_objects(parts, "StylizedTree")
    export_fbx([mesh_obj], "StylizedTree.fbx")


def build_pine_tree():
    clear_scene()
    parts = []
    parts.append(make_cone("Trunk", 0.26, 0.14, 1.6, (0, 0, 0.8), "Mat_TimberDark", verts=7))
    parts.append(make_cone("Tier1", 1.45, 0.25, 2.0, (0, 0, 2.1), "Mat_FoliagePine", verts=7))
    parts.append(make_cone("Tier2", 1.15, 0.20, 1.85, (0, 0, 3.25), "Mat_FoliageMain", verts=7, rot=(0, 0, 0.45)))
    parts.append(make_cone("Tier3", 0.80, 0.05, 1.65, (0, 0, 4.35), "Mat_FoliageLight", verts=7, rot=(0, 0, 0.90)))

    mesh_obj = join_objects(parts, "PineTree")
    export_fbx([mesh_obj], "PineTree.fbx")


# ---------------------------------------------------------------------------
# 10. Пропсы (WoodenBench.fbx, BarrelCluster.fbx, FenceSection.fbx, StoneArchGate.fbx)
# ---------------------------------------------------------------------------
def build_props():
    # Скамейка
    clear_scene()
    parts = [
        make_box("Seat", (1.65, 0.46, 0.09), (0, 0, 0.48), "Mat_Timber"),
        make_box("Back", (1.65, 0.08, 0.38), (0, -0.22, 0.82), "Mat_Timber"),
        make_box("LegL", (0.12, 0.44, 0.46), (-0.65, 0, 0.23), "Mat_TimberDark"),
        make_box("LegR", (0.12, 0.44, 0.46), (0.65, 0, 0.23), "Mat_TimberDark"),
        make_box("PostL", (0.10, 0.09, 0.55), (-0.65, -0.22, 0.72), "Mat_TimberDark"),
        make_box("PostR", (0.10, 0.09, 0.55), (0.65, -0.22, 0.72), "Mat_TimberDark"),
    ]
    export_fbx([join_objects(parts, "WoodenBench")], "WoodenBench.fbx")

    # Бочки и ящик
    clear_scene()
    parts = [
        make_cyl("Barrel1", 0.34, 0.88, (-0.32, 0.15, 0.44), "Mat_Timber", verts=10),
        make_cyl("Band1A", 0.36, 0.07, (-0.32, 0.15, 0.22), "Mat_Iron", verts=10),
        make_cyl("Band1B", 0.36, 0.07, (-0.32, 0.15, 0.66), "Mat_Iron", verts=10),
        make_cyl("Barrel2", 0.30, 0.76, (0.36, 0.22, 0.38), "Mat_Timber", verts=10),
        make_cyl("Band2A", 0.32, 0.07, (0.36, 0.22, 0.56), "Mat_Iron", verts=10),
        make_box("Crate", (0.68, 0.68, 0.56), (0.08, -0.45, 0.28), "Mat_TimberDark"),
    ]
    export_fbx([join_objects(parts, "BarrelCluster")], "BarrelCluster.fbx")

    # Секция забора (3 м)
    clear_scene()
    parts = [
        make_box("PostL", (0.16, 0.16, 1.05), (-1.42, 0, 0.525), "Mat_TimberDark"),
        make_box("PostC", (0.14, 0.14, 0.98), (0.0, 0, 0.49), "Mat_TimberDark"),
        make_box("PostR", (0.16, 0.16, 1.05), (1.42, 0, 0.525), "Mat_TimberDark"),
        make_box("RailTop", (3.0, 0.08, 0.11), (0, 0, 0.82), "Mat_Timber"),
        make_box("RailBot", (3.0, 0.08, 0.11), (0, 0, 0.38), "Mat_Timber"),
    ]
    export_fbx([join_objects(parts, "FenceSection")], "FenceSection.fbx")

    # Каменная арка-ворота деревни
    clear_scene()
    parts = [
        make_box("PillarL", (0.95, 0.95, 3.6), (-2.35, 0, 1.8), "Mat_Stone"),
        make_box("PillarR", (0.95, 0.95, 3.6), (2.35, 0, 1.8), "Mat_Stone"),
        make_box("CapL", (1.15, 1.15, 0.28), (-2.35, 0, 3.72), "Mat_StoneDark"),
        make_box("CapR", (1.15, 1.15, 0.28), (2.35, 0, 3.72), "Mat_StoneDark"),
        make_box("Beam", (5.6, 0.55, 0.45), (0, 0, 3.85), "Mat_TimberDark"),
        make_gable_roof("GateRoof", 5.8, 1.2, 1.05, 4.05, "Mat_RoofTerracotta", overhang=0.25, ridge_along_x=True),
        make_box("BannerL", (0.55, 0.06, 1.25), (-2.35, 0.52, 2.55), "Mat_GuardBlue"),
        make_box("BannerR", (0.55, 0.06, 1.25), (2.35, 0.52, 2.55), "Mat_GuardBlue"),
    ]
    export_fbx([join_objects(parts, "StoneArchGate")], "StoneArchGate.fbx")


# ---------------------------------------------------------------------------
# 11. Стилизованные персонажи с отдельной иерархией конечностей (для процедурной анимации!)
#     Каждый NPC состоит из Root -> Torso, Head, ArmL, ArmR, LegL, LegR
# ---------------------------------------------------------------------------
def build_npc(filename, role):
    clear_scene()
    root = bpy.data.objects.new(filename.replace(".fbx", ""), None)
    bpy.context.collection.objects.link(root)

    def make_pivot(name, loc, parent):
        e = bpy.data.objects.new(name, None)
        e.location = loc
        e.parent = parent
        bpy.context.collection.objects.link(e)
        return e

    def join_under(parts_list, mesh_name, pivot_world, parent_obj):
        bpy.ops.object.select_all(action='DESELECT')
        for o in parts_list:
            o.select_set(True)
        bpy.context.view_layer.objects.active = parts_list[0]
        bpy.ops.object.join()
        res = bpy.context.active_object
        res.name = mesh_name
        bpy.context.scene.cursor.location = pivot_world
        bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
        res.parent = parent_obj
        res.matrix_parent_inverse = parent_obj.matrix_world.inverted()
        return res

    # Цвета по роли
    if role == "merchant":
        tunic_mat = "Mat_TunicCream"
        accent_mat = "Mat_MerchantApron"
        hair_mat = "Mat_HairBrown"
    elif role == "baker":
        tunic_mat = "Mat_BakerDress"
        accent_mat = "Mat_BakerApron"
        hair_mat = "Mat_HairBlonde"
    else:  # guard
        tunic_mat = "Mat_GuardBlue"
        accent_mat = "Mat_Steel"
        hair_mat = "Mat_HairBrown"

    # Ноги (pivot в тазобедренном суставе z=0.68)
    leg_l = make_pivot("LegL", (-0.14, 0, 0.68), root)
    leg_r = make_pivot("LegR", (0.14, 0, 0.68), root)
    for side, piv, sx in (("L", leg_l, -0.14), ("R", leg_r, 0.14)):
        lp = [
            make_cyl(f"Thigh_{side}", 0.095, 0.44, (sx, 0, 0.46), "Mat_TimberDark", verts=8),
            make_box(f"Boot_{side}", (0.18, 0.28, 0.24), (sx, 0.04, 0.12), "Mat_Boots"),
        ]
        join_under(lp, f"LegMesh_{side}", (sx, 0, 0.68), piv)

    # Торс (pivot в поясе z=0.70)
    torso = make_pivot("Torso", (0, 0, 0.70), root)
    tp = [
        make_cone("Chest", 0.26, 0.22, 0.62, (0, 0, 1.01), tunic_mat, verts=8),
        make_box("Belt", (0.50, 0.34, 0.10), (0, 0, 0.78), "Mat_TimberDark"),
    ]
    if role == "merchant":
        # Фартук торговца (вынесен чуть вперёд, без пересечения с торсом), рюкзак и кошелёк
        tp.append(make_box("Apron", (0.34, 0.08, 0.56), (0, 0.255, 0.86), accent_mat))
        tp.append(make_box("Pack", (0.36, 0.20, 0.42), (0, -0.27, 1.04), "Mat_Timber"))
        tp.append(make_ico("Pouch", 0.09, (0.26, 0.14, 0.72), "Mat_Gold", subdiv=1))
    elif role == "baker":
        # Пышная юбка и аккуратный передник поверх юбки (наклонён по конусу!)
        tp.append(make_cone("Skirt", 0.36, 0.24, 0.52, (0, 0, 0.56), tunic_mat, verts=10))
        tp.append(make_box("ApronTop", (0.30, 0.08, 0.32), (0, 0.255, 0.94), accent_mat))
        tp.append(make_box("ApronSkirt", (0.34, 0.08, 0.46), (0, 0.31, 0.60), accent_mat, rot=(math.radians(-13), 0, 0)))
    else:
        # Кираса и наплечники стражника
        tp.append(make_box("Breastplate", (0.46, 0.36, 0.40), (0, 0.04, 1.08), accent_mat))
        tp.append(make_ico("PauldronL", 0.15, (-0.29, 0, 1.24), accent_mat, subdiv=1))
        tp.append(make_ico("PauldronR", 0.15, (0.29, 0, 1.24), accent_mat, subdiv=1))
    join_under(tp, "TorsoMesh", (0, 0, 0.70), torso)

    # Голова (pivot на шее z=1.34)
    head = make_pivot("Head", (0, 0, 1.34), torso)
    hp = [
        make_ico("HeadSphere", 0.21, (0, 0, 1.54), "Mat_Skin", subdiv=2, scale=(0.95, 0.98, 1.05)),
        make_ico("Nose", 0.045, (0, 0.20, 1.53), "Mat_Skin", subdiv=1),
        make_box("EyeL", (0.045, 0.03, 0.055), (-0.075, 0.18, 1.57), "Mat_Iron"),
        make_box("EyeR", (0.045, 0.03, 0.055), (0.075, 0.18, 1.57), "Mat_Iron"),
    ]
    if role == "merchant":
        # Характерная шляпа торговца с пером + бородка
        hp.append(make_cyl("HatBrim", 0.34, 0.06, (0, 0, 1.72), accent_mat, verts=10))
        hp.append(make_cone("HatCrown", 0.22, 0.15, 0.24, (0, -0.02, 1.85), accent_mat, verts=10))
        hp.append(make_box("Feather", (0.05, 0.18, 0.26), (0.18, -0.06, 1.94), "Mat_Gold", rot=(0.3, 0.4, 0)))
        hp.append(make_ico("Beard", 0.12, (0, 0.14, 1.40), hair_mat, subdiv=1, scale=(1.1, 0.8, 0.9)))
    elif role == "baker":
        # Высокий поварской колпак пекаря + пучок волос
        hp.append(make_cyl("ToqueBand", 0.21, 0.14, (0, 0, 1.76), "Mat_BakerApron", verts=10))
        hp.append(make_ico("ToquePuff", 0.24, (0, -0.02, 1.94), "Mat_BakerApron", subdiv=2, scale=(1.05, 1.05, 0.85)))
        hp.append(make_ico("HairBun", 0.12, (0, -0.20, 1.52), hair_mat, subdiv=1))
    else:
        # Шлем-капеллина стражника с гребнем
        hp.append(make_cone("HelmetBrim", 0.34, 0.22, 0.12, (0, 0, 1.71), "Mat_Steel", verts=10))
        hp.append(make_ico("HelmetDome", 0.23, (0, 0, 1.78), "Mat_Steel", subdiv=2, scale=(1.0, 1.0, 0.82)))
        hp.append(make_box("HelmetCrest", (0.06, 0.34, 0.16), (0, -0.02, 1.96), "Mat_AwningRed"))
    join_under(hp, "HeadMesh", (0, 0, 1.34), head)

    # Руки (pivot в плечах z=1.22)
    arm_l = make_pivot("ArmL", (-0.31, 0, 1.22), torso)
    arm_r = make_pivot("ArmR", (0.31, 0, 1.22), torso)
    for side, piv, sx in (("L", arm_l, -0.31), ("R", arm_r, 0.31)):
        ap = [
            make_ico(f"Shoulder_{side}", 0.09, (sx, 0, 1.22), tunic_mat, subdiv=1),
            make_cyl(f"Sleeve_{side}", 0.08, 0.42, (sx, 0, 1.01), tunic_mat, verts=8),
            make_ico(f"Hand_{side}", 0.075, (sx, 0, 0.77), "Mat_Skin", subdiv=1),
        ]
        # У стражника — копьё/алебарда в правой руке; у пекаря — корзинка с багетом в левой
        if role == "guard" and side == "R":
            ap.append(make_cyl("SpearShaft", 0.032, 2.05, (sx + 0.06, 0.14, 1.08), "Mat_TimberDark", verts=6))
            ap.append(make_cone("SpearHead", 0.09, 0.01, 0.34, (sx + 0.06, 0.14, 2.22), "Mat_Steel", verts=4))
        elif role == "baker" and side == "L":
            ap.append(make_cyl("Basket", 0.15, 0.16, (sx - 0.04, 0.16, 0.74), "Mat_Timber", verts=8))
            ap.append(make_ico("BasketBread", 0.11, (sx - 0.04, 0.16, 0.84), "Mat_Bread", subdiv=1, scale=(1.2, 0.9, 0.8)))
        join_under(ap, f"ArmMesh_{side}", (sx, 0, 1.22), piv)

    # Поворачиваем персонажей лицом к -Y (в Unity это +Z — направление движения NavMeshAgent!)
    root.rotation_euler = (0, 0, math.pi)
    bpy.context.view_layer.update()

    # Выделяем всю иерархию для экспорта (bake_transform=False сохраняет чистые локальные оси суставов!)
    all_objs = []

    def collect(o):
        all_objs.append(o)
        for ch in o.children:
            collect(ch)

    collect(root)
    export_fbx(all_objs, filename, bake_transform=False)


# ---------------------------------------------------------------------------
# Превью-рендер всех моделей на одной площадке для визуальной проверки
# ---------------------------------------------------------------------------
def render_preview():
    clear_scene()
    make_box("Ground", (60, 40, 0.2), (0, 0, -0.1), "Mat_FoliageLight")

    # Поворот на pi показывает фасады зданий лицом к камере (-Y)
    layout = [
        ("MerchantShop.fbx",    (-12,  5, 0), math.pi),
        ("MerchantHouse.fbx",   ( -4,  5, 0), math.pi),
        ("BakeryBuilding.fbx",  (  4,  5, 0), math.pi),
        ("TavernBuilding.fbx",  ( 13,  5, 0), math.pi),
        ("GuardTower.fbx",      (-12, -3.5, 0), math.pi),
        ("MarketStallRed.fbx",  ( -5, -3.5, 0), math.pi),
        ("MarketStallBlue.fbx", (  0, -3.5, 0), math.pi),
        ("TownWell.fbx",        (  5, -3.5, 0), 0.0),
        ("StoneArchGate.fbx",   ( 12, -3.5, 0), 0.0),
        ("StylizedTree.fbx",    ( -9, -9.5, 0), 0.0),
        ("PineTree.fbx",        ( -5, -9.5, 0), 0.0),
        ("StreetLantern.fbx",   ( -2.2, -9.5, 0), math.pi),
        ("WoodenBench.fbx",     (  0.5, -9.5, 0), math.pi),
        ("BarrelCluster.fbx",   (  3.2, -9.5, 0), 0.0),
        ("FenceSection.fbx",    (  6.5, -9.5, 0), 0.0),
        ("NpcMerchant.fbx",     ( -2, -6.8, 0), 0.0),
        ("NpcBaker.fbx",        (  0, -6.8, 0), 0.0),
        ("NpcGuard.fbx",        (  2, -6.8, 0), 0.0),
    ]

    for fname, pos, rot_z in layout:
        fpath = os.path.join(EXPORT_DIR, fname)
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=fpath)
        imported = [o for o in bpy.data.objects if o not in before]
        roots = [o for o in imported if o.parent is None]
        for r in roots:
            r.location = pos
            r.rotation_euler = (r.rotation_euler.x, r.rotation_euler.y, r.rotation_euler.z + rot_z)

    light_data = bpy.data.lights.new(name="Sun", type='SUN')
    light_data.energy = 3.5
    light_data.color = (1.0, 0.94, 0.85)
    light_obj = bpy.data.objects.new(name="Sun", object_data=light_data)
    bpy.context.collection.objects.link(light_obj)
    light_obj.rotation_euler = (math.radians(48), math.radians(15), math.radians(-35))

    world = bpy.data.worlds.new("PreviewWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.45, 0.65, 0.88, 1.0)
        bg.inputs[1].default_value = 0.85

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 38
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (0, -27, 15)
    direction = Vector((0, -1, 1.8)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.display.shading.show_shadows = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.filepath = PREVIEW_PATH
    bpy.ops.render.render(write_still=True)
    print(f"[Blender] Rendered preview to {PREVIEW_PATH}")

    # Крупный план 3 персонажей (проверка силуэтов!)
    cam_obj.location = (0, -12.2, 2.2)
    direction = Vector((0, -6.8, 1.05)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 700
    npc_preview = os.path.join(SCRIPT_DIR, "preview_npcs.png")
    scene.render.filepath = npc_preview
    bpy.ops.render.render(write_still=True)
    print(f"[Blender] Rendered NPC close-up to {npc_preview}")


def main():
    print("[Blender] Generating stylized village assets...")
    build_merchant_shop()
    build_merchant_house()
    build_bakery()
    build_tavern()
    build_guard_tower()
    build_market_stall("MarketStallRed.fbx", "Mat_AwningRed", "fruits")
    build_market_stall("MarketStallBlue.fbx", "Mat_AwningBlue", "pottery")
    build_town_well()
    build_street_lantern()
    build_stylized_tree()
    build_pine_tree()
    build_props()
    build_npc("NpcMerchant.fbx", "merchant")
    build_npc("NpcBaker.fbx", "baker")
    build_npc("NpcGuard.fbx", "guard")
    render_preview()
    print("[Blender] All 17 FBX assets generated successfully!")


if __name__ == "__main__":
    main()
