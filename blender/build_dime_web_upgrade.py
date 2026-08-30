"""Build the Blender-authored assets used by the Dime virtual flagship.

Run this from the connected Dime packaging Blender file.  The script only
replaces its own ``DIME_WEB_UPGRADE`` collection, leaves the source scene
untouched, exports web-ready GLBs, and saves a development copy in this repo.
"""

from __future__ import annotations

import math
import os
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector


PROJECT = Path(__file__).resolve().parent.parent
MODEL_DIR = PROJECT / "public" / "models"
BLEND_COPY = PROJECT / "blender" / "dime-web-upgrade.blend"
ROOT_NAME = "DIME_WEB_UPGRADE"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
BLEND_COPY.parent.mkdir(parents=True, exist_ok=True)


def object_mode() -> None:
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")


def remove_collection_recursive(collection: bpy.types.Collection) -> None:
    for child in list(collection.children):
        remove_collection_recursive(child)
    for obj in list(collection.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.collections.remove(collection)


object_mode()
old_root = bpy.data.collections.get(ROOT_NAME)
if old_root:
    remove_collection_recursive(old_root)


def new_collection(name: str, parent: bpy.types.Collection | None = None) -> bpy.types.Collection:
    collection = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(collection)
    return collection


root_collection = new_collection(ROOT_NAME)
glasses_collection = new_collection("WEB_ASSET_SHIELD_GLASSES", root_collection)
battery_collection = new_collection("WEB_ASSET_BATTERY", root_collection)
garment_collection = new_collection("WEB_ASSET_GARMENTS", root_collection)
fixture_collection = new_collection("WEB_ASSET_FIXTURES", root_collection)


def move_to_collection(obj: bpy.types.Object, collection: bpy.types.Collection) -> bpy.types.Object:
    for source in list(obj.users_collection):
        source.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def set_input(node: bpy.types.Node, name: str, value) -> None:
    socket = node.inputs.get(name)
    if socket is not None:
        socket.default_value = value


def material(
    name: str,
    color: tuple[float, float, float, float],
    *,
    roughness: float = 0.5,
    metallic: float = 0.0,
    alpha: float = 1.0,
    transmission: float = 0.0,
    coat: float = 0.0,
    emission: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = color
    mat.use_backface_culling = False
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    set_input(bsdf, "Base Color", color)
    set_input(bsdf, "Metallic", metallic)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Alpha", alpha)
    set_input(bsdf, "Transmission Weight", transmission)
    set_input(bsdf, "Coat Weight", coat)
    set_input(bsdf, "Coat Roughness", 0.08)
    if emission:
        set_input(bsdf, "Emission Color", emission)
        set_input(bsdf, "Emission Strength", emission_strength)
    if alpha < 1:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
        elif hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    return mat


MAT_BLACK = material("WEB_Blackened_Steel", (0.016, 0.019, 0.017, 1), roughness=0.2, metallic=0.82, coat=0.35)
MAT_DARK = material("WEB_Satin_Black", (0.025, 0.028, 0.026, 1), roughness=0.34, metallic=0.28, coat=0.22)
MAT_GUNMETAL = material("WEB_Gunmetal", (0.18, 0.2, 0.19, 1), roughness=0.22, metallic=0.9, coat=0.25)
MAT_BRUSHED = material("WEB_Brushed_Aluminum", (0.48, 0.5, 0.48, 1), roughness=0.23, metallic=0.95)
MAT_STONE = material("WEB_Pale_Stone", (0.64, 0.62, 0.57, 1), roughness=0.5, metallic=0.04, coat=0.16)
MAT_STONE_LIGHT = material("WEB_Stone_Top", (0.83, 0.81, 0.76, 1), roughness=0.26, metallic=0.04, coat=0.4)
MAT_OLIVE = material("WEB_Olive_Lacquer", (0.17, 0.19, 0.14, 1), roughness=0.29, metallic=0.17, coat=0.58)
MAT_ACID = material(
    "WEB_Acid_Lime_Light",
    (0.53, 1.0, 0.018, 1),
    roughness=0.25,
    emission=(0.38, 1.0, 0.008, 1),
    emission_strength=3.2,
)
MAT_GLASS = material("WEB_Display_Glass", (0.67, 0.78, 0.76, 0.22), roughness=0.07, alpha=0.24, transmission=0.72, coat=0.8)
MAT_LENS = material("WEB_LENS_DIME_SHIELD", (0.74, 0.06, 0.08, 0.78), roughness=0.06, metallic=0.35, alpha=0.82, transmission=0.24, coat=1.0)
MAT_RUBBER = material("WEB_Soft_Touch_Rubber", (0.018, 0.021, 0.02, 1), roughness=0.58)
MAT_SCREEN = material("WEB_Black_Glass", (0.003, 0.005, 0.004, 1), roughness=0.06, metallic=0.35, coat=1.0)
MAT_WHITE = material("WEB_Warm_White", (0.91, 0.89, 0.84, 1), roughness=0.58)
MAT_DIME_GOLD = material("WEB_Dime_Gold_Foil", (0.95, 0.58, 0.08, 1), roughness=0.18, metallic=0.98, coat=0.62)
MAT_BATTERY_BLACK = material("WEB_Mini5_Anodized_Black", (0.008, 0.01, 0.009, 1), roughness=0.22, metallic=0.68, coat=0.72)
MAT_PACKAGE_WHITE = material("WEB_Mini5_Package_White", (0.93, 0.95, 0.94, 1), roughness=0.36, metallic=0.02, coat=0.18)
MAT_PACKAGE_GHOST = material("WEB_Mini5_Package_Ghost", (0.75, 0.8, 0.79, 1), roughness=0.5)
MAT_FABRIC_WORK = material("FABRIC_PRIMARY_WORK", (0.11, 0.095, 0.075, 1), roughness=0.83)
MAT_FABRIC_JERSEY = material("FABRIC_PRIMARY_JERSEY", (0.04, 0.055, 0.05, 1), roughness=0.7, coat=0.08)
MAT_FABRIC_TEE = material("FABRIC_PRIMARY_TEE", (0.07, 0.085, 0.08, 1), roughness=0.88)
MAT_FABRIC_HOODIE = material("FABRIC_PRIMARY_HOODIE", (0.075, 0.07, 0.085, 1), roughness=0.92)
MAT_CREAM = material("GARMENT_ACCENT_CREAM", (0.88, 0.84, 0.74, 1), roughness=0.72)
MAT_SEAM = material("GARMENT_SEAMS", (0.025, 0.027, 0.026, 1), roughness=0.75)


def parent_to(obj: bpy.types.Object, parent: bpy.types.Object | None) -> bpy.types.Object:
    if parent:
        obj.parent = parent
    return obj


def empty(name: str, collection: bpy.types.Collection) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    collection.objects.link(obj)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.15
    return obj


def bevelled_box(
    name: str,
    dimensions: tuple[float, float, float],
    location: tuple[float, float, float],
    mat: bpy.types.Material,
    collection: bpy.types.Collection,
    *,
    bevel: float = 0.02,
    segments: int = 3,
    rotation: tuple[float, float, float] = (0, 0, 0),
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(location=location, rotation=rotation)
    obj = move_to_collection(bpy.context.object, collection)
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        modifier = obj.modifiers.new("Edge micro-bevel", "BEVEL")
        modifier.width = bevel
        modifier.segments = segments
        modifier.limit_method = "ANGLE"
    obj.data.materials.append(mat)
    obj.data.set_sharp_from_angle(angle=0.75)
    return parent_to(obj, parent)


def cylinder(
    name: str,
    radius: float,
    depth: float,
    location: tuple[float, float, float],
    mat: bpy.types.Material,
    collection: bpy.types.Collection,
    *,
    vertices: int = 32,
    rotation: tuple[float, float, float] = (0, 0, 0),
    scale: tuple[float, float, float] = (1, 1, 1),
    bevel: float = 0.0,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location, rotation=rotation)
    obj = move_to_collection(bpy.context.object, collection)
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        modifier = obj.modifiers.new("Rim bevel", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return parent_to(obj, parent)


def uv_sphere(
    name: str,
    radius: float,
    location: tuple[float, float, float],
    mat: bpy.types.Material,
    collection: bpy.types.Collection,
    *,
    scale: tuple[float, float, float] = (1, 1, 1),
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=radius, location=location)
    obj = move_to_collection(bpy.context.object, collection)
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return parent_to(obj, parent)


def cylinder_between(
    name: str,
    start: tuple[float, float, float],
    end: tuple[float, float, float],
    radius: float,
    mat: bpy.types.Material,
    collection: bpy.types.Collection,
    *,
    vertices: int = 20,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    a, b = Vector(start), Vector(end)
    direction = b - a
    obj = cylinder(name, radius, direction.length, tuple((a + b) * 0.5), mat, collection, vertices=vertices, parent=parent)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    return obj


def tube_curve(
    name: str,
    points: list[tuple[float, float, float]],
    radius: float,
    mat: bpy.types.Material,
    collection: bpy.types.Collection,
    *,
    parent: bpy.types.Object | None = None,
    bevel_resolution: int = 2,
) -> bpy.types.Object:
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 2
    curve.bevel_depth = radius
    curve.bevel_resolution = bevel_resolution
    curve.resolution_u = 2
    curve.use_fill_caps = True
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for point, coordinate in zip(spline.bezier_points, points):
        point.co = coordinate
        point.handle_left_type = "AUTO"
        point.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, curve)
    collection.objects.link(obj)
    curve.materials.append(mat)
    parent_to(obj, parent)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    obj.select_set(False)
    return obj


def text_mesh(
    name: str,
    body: str,
    location: tuple[float, float, float],
    rotation: tuple[float, float, float],
    size: float,
    depth: float,
    mat: bpy.types.Material,
    collection: bpy.types.Collection,
    *,
    align: str = "CENTER",
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    bpy.ops.object.text_add(location=location, rotation=rotation)
    obj = move_to_collection(bpy.context.object, collection)
    obj.name = name
    obj.data.body = body
    obj.data.align_x = align
    obj.data.align_y = "CENTER"
    obj.data.size = size
    obj.data.resolution_u = 2
    obj.data.extrude = depth
    obj.data.bevel_depth = 0
    obj.data.bevel_resolution = 0
    obj.data.materials.append(mat)
    parent_to(obj, parent)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    obj.select_set(False)
    return obj


def extruded_yz_shape(
    name: str,
    outline: list[tuple[float, float]],
    thickness: float,
    mat: bpy.types.Material,
    collection: bpy.types.Collection,
    *,
    parent: bpy.types.Object | None = None,
    bevel: float = 0.012,
) -> bpy.types.Object:
    half = thickness * 0.5
    vertices = [(half, y, z) for y, z in outline] + [(-half, y, z) for y, z in outline]
    count = len(outline)
    faces: list[tuple[int, ...]] = [tuple(range(count)), tuple(range(count, count * 2))[::-1]]
    for index in range(count):
        next_index = (index + 1) % count
        faces.append((index, next_index, count + next_index, count + index))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    mesh.materials.append(mat)
    if bevel:
        modifier = obj.modifiers.new("Soft sewn edge", "BEVEL")
        modifier.width = bevel
        modifier.segments = 3
    return parent_to(obj, parent)


def make_shield_sunglasses() -> None:
    root = empty("ShieldSunglasses", glasses_collection)
    segments = 30
    half_width = 0.66
    vertices: list[tuple[float, float, float]] = []
    top_points: list[tuple[float, float, float]] = []
    for index in range(segments + 1):
        x = -half_width + (2 * half_width * index / segments)
        ratio = abs(x / half_width)
        # The wearer sits on +Y; bow the lens toward -Y so the visor wraps
        # outward instead of collapsing inward toward the face.
        y = 0.02 - 0.105 * (1 - ratio ** 1.7)
        top = 0.205 - 0.045 * ratio ** 1.65
        bottom = -0.17 + 0.082 * ratio ** 1.9
        vertices.extend([(x, y, bottom), (x, y, top)])
        top_points.append((x, y - 0.006, top + 0.012))
    faces = [(index * 2, index * 2 + 2, index * 2 + 3, index * 2 + 1) for index in range(segments)]
    mesh = bpy.data.meshes.new("Shield_Visor_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    visor = bpy.data.objects.new("LENS_Shield_Visor", mesh)
    glasses_collection.objects.link(visor)
    mesh.materials.append(MAT_LENS)
    solidify = visor.modifiers.new("Optical lens thickness", "SOLIDIFY")
    solidify.thickness = 0.018
    solidify.offset = 0
    bevel = visor.modifiers.new("Polished lens edge", "BEVEL")
    bevel.width = 0.009
    bevel.segments = 3
    parent_to(visor, root)
    tube_curve("FRAME_Sculpted_Brow", top_points, 0.023, MAT_BLACK, glasses_collection, parent=root, bevel_resolution=3)
    for side in (-1, 1):
        hinge_x = side * 0.655
        uv_sphere(f"FRAME_Hinge_{side}", 0.04, (hinge_x, 0.01, 0.11), MAT_GUNMETAL, glasses_collection, scale=(0.7, 0.75, 1), parent=root)
        tube_curve(
            f"FRAME_Temple_{side}",
            [(hinge_x, 0.015, 0.11), (side * 0.69, 0.23, 0.08), (side * 0.65, 0.58, -0.02)],
            0.018,
            MAT_BLACK,
            glasses_collection,
            parent=root,
            bevel_resolution=3,
        )
        tube_curve(
            f"FRAME_Ear_Grip_{side}",
            [(side * 0.65, 0.58, -0.02), (side * 0.62, 0.68, -0.09)],
            0.024,
            MAT_RUBBER,
            glasses_collection,
            parent=root,
            bevel_resolution=3,
        )
        uv_sphere(f"Nose_Pad_{side}", 0.047, (side * 0.095, -0.005, -0.095), MAT_GLASS, glasses_collection, scale=(0.58, 0.3, 0.78), parent=root)
    tube_curve("FRAME_Nose_Bridge", [(-0.13, 0.0, -0.04), (0, -0.03, -0.075), (0.13, 0.0, -0.04)], 0.012, MAT_BLACK, glasses_collection, parent=root)
    text_mesh("FRAME_Dime_Mark", "DIME", (-0.58, -0.018, 0.08), (math.pi / 2, 0, 0), 0.055, 0.004, MAT_ACID, glasses_collection, parent=root)


def make_battery() -> None:
    """Build the black Mini 5th Gen and its dedicated 400mAh carton.

    Proportions are measured from Dime's official black product render: the
    device is a 4.9:1 cylinder and the carton is about 1.53 times taller.
    """
    root = empty("BatteryProduct", battery_collection)
    device_x = -0.15
    device_radius = 0.095
    device_height = 0.78
    device_bottom = 0.025
    body_center = device_bottom + device_height * 0.5

    cylinder("BATTERY_Anodized_Black_Tube", device_radius, device_height, (device_x, 0, body_center), MAT_BATTERY_BLACK, battery_collection, vertices=64, bevel=0.012, parent=root)
    cylinder("BATTERY_Gold_Bottom_Ring", device_radius * 1.018, 0.026, (device_x, 0, device_bottom + 0.013), MAT_DIME_GOLD, battery_collection, vertices=64, bevel=0.004, parent=root)
    cylinder("BATTERY_Gold_Top_Ring", device_radius * 1.018, 0.026, (device_x, 0, device_bottom + device_height - 0.013), MAT_DIME_GOLD, battery_collection, vertices=64, bevel=0.004, parent=root)
    cylinder("BATTERY_510_Recess", 0.053, 0.009, (device_x, 0, device_bottom + device_height + 0.004), MAT_BLACK, battery_collection, vertices=48, bevel=0.002, parent=root)
    cylinder("BATTERY_510_Contact", 0.018, 0.012, (device_x, 0, device_bottom + device_height + 0.009), MAT_DIME_GOLD, battery_collection, vertices=32, bevel=0.002, parent=root)
    bevelled_box("BATTERY_Top_Split", (0.012, 0.19, 0.008), (device_x, 0, device_bottom + device_height + 0.013), MAT_BLACK, battery_collection, bevel=0.003, segments=2, parent=root)

    button_z = device_bottom + device_height * 0.75
    cylinder("BATTERY_Button_Bezel", device_radius * 0.72, 0.028, (device_x, -device_radius - 0.006, button_z), MAT_BLACK, battery_collection, vertices=48, rotation=(math.pi / 2, 0, 0), bevel=0.006, parent=root)
    cylinder("BATTERY_Gold_Button", device_radius * 0.56, 0.031, (device_x, -device_radius - 0.021, button_z), MAT_DIME_GOLD, battery_collection, vertices=48, rotation=(math.pi / 2, 0, 0), bevel=0.006, parent=root)
    bevelled_box("BATTERY_Button_Reflection", (0.007, 0.006, device_radius * 0.96), (device_x, -device_radius - 0.039, button_z), MAT_BLACK, battery_collection, bevel=0.002, segments=2, parent=root)

    text_mesh("BATTERY_Dime_Mark", "DIME", (device_x, -device_radius - 0.012, device_bottom + 0.095), (math.pi / 2, 0, 0), 0.052, 0.0015, MAT_WHITE, battery_collection, parent=root)
    text_mesh("BATTERY_Industries_Mark", "INDUSTRIES", (device_x, -device_radius - 0.013, device_bottom + 0.056), (math.pi / 2, 0, 0), 0.013, 0.001, MAT_WHITE, battery_collection, parent=root)
    bevelled_box("BATTERY_USB_C_Port", (0.068, 0.012, 0.026), (device_x, device_radius + 0.004, device_bottom + 0.105), MAT_SCREEN, battery_collection, bevel=0.01, segments=3, parent=root)
    uv_sphere("BATTERY_Charge_LED", 0.006, (device_x + 0.052, device_radius + 0.011, device_bottom + 0.105), MAT_DIME_GOLD, battery_collection, scale=(1, 0.35, 1), parent=root)

    package_x = 0.22
    package_width = 0.44
    package_depth = 0.36
    package_height = 1.19
    package_bottom = 0.02
    package_center = package_bottom + package_height * 0.5
    front_y = -(package_depth * 0.5 + 0.006)
    side_x = package_x + package_width * 0.5 + 0.006

    bevelled_box("PACKAGE_Mini5_Carton", (package_width, package_depth, package_height), (package_x, 0, package_center), MAT_PACKAGE_WHITE, battery_collection, bevel=0.012, segments=3, parent=root)
    bevelled_box("PACKAGE_Black_Top_Cap", (package_width - 0.012, package_depth - 0.012, 0.012), (package_x, 0, package_bottom + package_height + 0.002), MAT_BLACK, battery_collection, bevel=0.003, segments=2, parent=root)
    for face_name, location, dimensions in (
        ("PACKAGE_Front_Top_Black", (package_x, front_y, package_bottom + 1.105), (package_width - 0.012, 0.008, 0.145)),
        ("PACKAGE_Front_Bottom_Black", (package_x, front_y, package_bottom + 0.09), (package_width - 0.012, 0.008, 0.17)),
        ("PACKAGE_Side_Top_Black", (side_x, 0, package_bottom + 1.105), (0.008, package_depth - 0.012, 0.145)),
        ("PACKAGE_Side_Bottom_Black", (side_x, 0, package_bottom + 0.09), (0.008, package_depth - 0.012, 0.17)),
    ):
        bevelled_box(face_name, dimensions, location, MAT_BLACK, battery_collection, bevel=0.002, segments=2, parent=root)
    bevelled_box("PACKAGE_Front_Gold_Band", (package_width - 0.012, 0.009, 0.038), (package_x, front_y - 0.001, package_bottom + 0.195), MAT_DIME_GOLD, battery_collection, bevel=0.002, segments=2, parent=root)
    bevelled_box("PACKAGE_Side_Gold_Band", (0.009, package_depth - 0.012, 0.038), (side_x + 0.001, 0, package_bottom + 0.195), MAT_DIME_GOLD, battery_collection, bevel=0.002, segments=2, parent=root)

    def front_label(name: str, body: str, x: float, z: float, size: float, mat: bpy.types.Material, depth: float = 0.0012) -> bpy.types.Object:
        return text_mesh(name, body, (x, front_y - 0.006, z), (math.pi / 2, 0, 0), size, depth, mat, battery_collection, parent=root)

    def side_label(name: str, body: str, y: float, z: float, size: float, mat: bpy.types.Material, depth: float = 0.0012) -> bpy.types.Object:
        return text_mesh(name, body, (side_x + 0.006, y, z), (math.pi / 2, 0, math.pi / 2), size, depth, mat, battery_collection, parent=root)

    front_label("PACKAGE_5th_Generation", "5TH GENERATION", package_x, package_bottom + 1.105, 0.042, MAT_WHITE)
    front_label("PACKAGE_Ghost_Dime", "DIME", package_x, package_bottom + 0.93, 0.105, MAT_PACKAGE_GHOST, depth=0.0007)
    front_label("PACKAGE_Ghost_Industries", "INDUSTRIES", package_x, package_bottom + 0.855, 0.025, MAT_PACKAGE_GHOST, depth=0.0007)
    vertical_dime = front_label("PACKAGE_Vertical_Dime", "DIME", package_x - 0.085, package_bottom + 0.58, 0.095, MAT_DIME_GOLD)
    base_rotation = vertical_dime.rotation_euler.to_quaternion()
    vertical_dime.rotation_mode = "QUATERNION"
    vertical_dime.rotation_quaternion = Quaternion((0, 1, 0), -math.pi / 2) @ base_rotation
    front_label("PACKAGE_Vertical_Industries", "I\nN\nD\nU\nS\nT\nR\nI\nE\nS", package_x + 0.085, package_bottom + 0.58, 0.018, MAT_DIME_GOLD)
    front_label("PACKAGE_Bottom_Title", "5TH GEN MINI\nBATTERY", package_x, package_bottom + 0.088, 0.038, MAT_WHITE)

    side_label("PACKAGE_400mAh", "400mAh", 0, package_bottom + 1.105, 0.046, MAT_WHITE)
    side_label("PACKAGE_Heat_Badge_5", "5", 0.07, package_bottom + 0.78, 0.075, MAT_DIME_GOLD)
    side_label("PACKAGE_Heat_Badge_Copy", "NEW HEAT\nSETTINGS", 0.07, package_bottom + 0.69, 0.021, MAT_DIME_GOLD)
    side_label("PACKAGE_Universal_Thread", "UNIVERSAL\n510 THREAD", 0.135, package_bottom + 0.48, 0.027, MAT_BLACK)
    side_label("PACKAGE_Mini_Title", "5TH GEN\nmini", -0.1, package_bottom + 0.42, 0.036, MAT_DIME_GOLD)
    side_label("PACKAGE_Side_Bottom_Title", "5TH GEN MINI\nBATTERY", 0, package_bottom + 0.088, 0.031, MAT_WHITE)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.083, minor_radius=0.006, major_segments=40, minor_segments=8, location=(side_x + 0.004, 0.07, package_bottom + 0.75), rotation=(0, math.pi / 2, 0))
    badge_ring = move_to_collection(bpy.context.object, battery_collection)
    badge_ring.name = "PACKAGE_Heat_Badge_Ring"
    badge_ring.data.materials.append(MAT_DIME_GOLD)
    badge_ring.parent = root

    bevelled_box("PACKAGE_Printed_Battery", (0.01, 0.052, 0.45), (side_x + 0.006, -0.095, package_bottom + 0.56), MAT_DARK, battery_collection, bevel=0.012, segments=3, parent=root)
    bevelled_box("PACKAGE_Printed_Battery_Top", (0.012, 0.054, 0.017), (side_x + 0.012, -0.095, package_bottom + 0.785), MAT_DIME_GOLD, battery_collection, bevel=0.004, segments=2, parent=root)
    bevelled_box("PACKAGE_Printed_Battery_Bottom", (0.012, 0.054, 0.017), (side_x + 0.012, -0.095, package_bottom + 0.335), MAT_DIME_GOLD, battery_collection, bevel=0.004, segments=2, parent=root)
    cylinder("PACKAGE_Printed_Battery_Button", 0.018, 0.012, (side_x + 0.016, -0.12, package_bottom + 0.66), MAT_DIME_GOLD, battery_collection, vertices=24, rotation=(0, math.pi / 2, 0), bevel=0.003, parent=root)


def add_hanger(parent: bpy.types.Object) -> None:
    tube_curve("HANGER_Shoulders", [(0.0, -0.33, 0.42), (0.0, 0, 0.28), (0.0, 0.33, 0.42)], 0.012, MAT_GUNMETAL, garment_collection, parent=parent)
    tube_curve("HANGER_Hook", [(0.0, 0, 0.28), (0.0, 0, 0.51), (0.0, 0.08, 0.61), (0.0, 0.16, 0.55)], 0.012, MAT_GUNMETAL, garment_collection, parent=parent)


def garment_panel(name: str, dims: tuple[float, float, float], location: tuple[float, float, float], mat: bpy.types.Material, parent: bpy.types.Object, bevel: float = 0.009) -> bpy.types.Object:
    return bevelled_box(name, dims, location, mat, garment_collection, bevel=bevel, segments=3, parent=parent)


def add_garment(kind: str, outline: list[tuple[float, float]], fabric: bpy.types.Material) -> bpy.types.Object:
    root = empty(kind, garment_collection)
    extruded_yz_shape(f"{kind}_Body", outline, 0.085, fabric, garment_collection, parent=root, bevel=0.014)
    add_hanger(root)
    return root


def make_garments() -> None:
    work = add_garment(
        "WorkShirt",
        [(-0.3, -0.45), (-0.31, 0.18), (-0.48, 0.13), (-0.54, 0.31), (-0.29, 0.45), (-0.15, 0.42), (-0.1, 0.49), (0.1, 0.49), (0.15, 0.42), (0.29, 0.45), (0.54, 0.31), (0.48, 0.13), (0.31, 0.18), (0.3, -0.45)],
        MAT_FABRIC_WORK,
    )
    garment_panel("WorkShirt_Packet_Left", (0.012, 0.18, 0.15), (0.066, -0.13, 0.04), MAT_SEAM, work, bevel=0.004)
    garment_panel("WorkShirt_Packet_Right", (0.012, 0.18, 0.15), (0.066, 0.13, 0.04), MAT_SEAM, work, bevel=0.004)
    garment_panel("WorkShirt_Placket", (0.012, 0.035, 0.68), (0.068, 0, -0.04), MAT_CREAM, work, bevel=0.003)
    for index in range(5):
        cylinder(f"WorkShirt_Button_{index}", 0.014, 0.012, (0.082, 0, 0.22 - index * 0.13), MAT_BRUSHED, garment_collection, vertices=16, rotation=(0, math.pi / 2, 0), parent=work)
    tube_curve("WorkShirt_Collar", [(0.073, -0.13, 0.42), (0.078, 0, 0.33), (0.073, 0.13, 0.42)], 0.018, MAT_CREAM, garment_collection, parent=work)
    text_mesh("WorkShirt_Dime", "DIME", (0.084, 0.13, 0.09), (0, math.pi / 2, 0), 0.047, 0.002, MAT_ACID, garment_collection, parent=work)

    jersey = add_garment(
        "Jersey",
        [(-0.31, -0.43), (-0.32, 0.2), (-0.5, 0.18), (-0.56, 0.34), (-0.3, 0.46), (-0.13, 0.43), (0, 0.34), (0.13, 0.43), (0.3, 0.46), (0.56, 0.34), (0.5, 0.18), (0.32, 0.2), (0.31, -0.43)],
        MAT_FABRIC_JERSEY,
    )
    tube_curve("Jersey_V_Neck", [(0.073, -0.14, 0.43), (0.08, 0, 0.31), (0.073, 0.14, 0.43)], 0.025, MAT_CREAM, garment_collection, parent=jersey)
    for y in (-0.28, 0.28):
        garment_panel(f"Jersey_Side_Stripe_{y}", (0.012, 0.035, 0.58), (0.067, y, -0.04), MAT_ACID, jersey, bevel=0.003)
    text_mesh("Jersey_Number", "10", (0.084, 0, 0.02), (0, math.pi / 2, 0), 0.18, 0.004, MAT_CREAM, garment_collection, parent=jersey)
    text_mesh("Jersey_Dime", "DIME FC", (0.085, 0, -0.2), (0, math.pi / 2, 0), 0.045, 0.002, MAT_ACID, garment_collection, parent=jersey)

    tee = add_garment(
        "Tee",
        [(-0.32, -0.46), (-0.33, 0.17), (-0.51, 0.15), (-0.58, 0.32), (-0.33, 0.45), (-0.14, 0.42), (-0.1, 0.49), (0.1, 0.49), (0.14, 0.42), (0.33, 0.45), (0.58, 0.32), (0.51, 0.15), (0.33, 0.17), (0.32, -0.46)],
        MAT_FABRIC_TEE,
    )
    tube_curve("Tee_Collar", [(0.073, -0.12, 0.43), (0.08, 0, 0.37), (0.073, 0.12, 0.43)], 0.018, MAT_SEAM, garment_collection, parent=tee)
    garment_panel("Tee_Artwork_Plate", (0.012, 0.31, 0.23), (0.068, 0, 0.04), MAT_CREAM, tee, bevel=0.005)
    text_mesh("Tee_Worldwide", "WORLD\nWIDE", (0.086, 0, 0.04), (0, math.pi / 2, 0), 0.062, 0.003, MAT_DARK, garment_collection, parent=tee)

    hoodie = add_garment(
        "Hoodie",
        [(-0.34, -0.48), (-0.36, 0.17), (-0.49, 0.13), (-0.57, 0.33), (-0.34, 0.45), (-0.17, 0.42), (0.17, 0.42), (0.34, 0.45), (0.57, 0.33), (0.49, 0.13), (0.36, 0.17), (0.34, -0.48)],
        MAT_FABRIC_HOODIE,
    )
    bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.055, major_segments=32, minor_segments=10, location=(0.025, 0, 0.42), rotation=(0, math.pi / 2, 0))
    hood = move_to_collection(bpy.context.object, garment_collection)
    hood.name = "Hoodie_Sculpted_Hood"
    hood.data.materials.append(MAT_FABRIC_HOODIE)
    hood.parent = hoodie
    garment_panel("Hoodie_Kangaroo_Pocket", (0.014, 0.4, 0.16), (0.069, 0, -0.2), MAT_SEAM, hoodie, bevel=0.008)
    for y in (-0.055, 0.055):
        cylinder_between(f"Hoodie_Drawcord_{y}", (0.079, y, 0.36), (0.079, y, 0.1), 0.008, MAT_CREAM, garment_collection, vertices=12, parent=hoodie)
        cylinder(f"Hoodie_Cord_End_{y}", 0.012, 0.035, (0.079, y, 0.085), MAT_BRUSHED, garment_collection, vertices=14, parent=hoodie)
    text_mesh("Hoodie_Mark", "10/10", (0.086, 0, 0.02), (0, math.pi / 2, 0), 0.095, 0.003, MAT_ACID, garment_collection, parent=hoodie)


def fluted_pedestal(name: str, location: tuple[float, float, float], radius: float, height: float, parent: bpy.types.Object) -> None:
    cylinder(f"{name}_Core", radius * 0.92, height, location, MAT_DARK, fixture_collection, vertices=40, bevel=0.025, parent=parent)
    for index in range(12):
        angle = math.tau * index / 12
        x = location[0] + math.cos(angle) * radius
        y = location[1] + math.sin(angle) * radius
        cylinder(f"{name}_Flute_{index}", 0.035, height * 0.9, (x, y, location[2]), MAT_GUNMETAL, fixture_collection, vertices=12, parent=parent)
    cylinder(f"{name}_Foot", radius * 1.08, 0.07, (location[0], location[1], 0.055), MAT_BLACK, fixture_collection, vertices=40, bevel=0.018, parent=parent)


def make_fixtures() -> None:
    table = empty("MerchTable", fixture_collection)
    bevelled_box("TABLE_Main_Slab", (2.94, 5.28, 0.17), (0, 0, 1.09), MAT_DARK, fixture_collection, bevel=0.055, segments=5, parent=table)
    bevelled_box("TABLE_Olive_Inlay", (2.69, 5.02, 0.035), (0, 0, 1.198), MAT_OLIVE, fixture_collection, bevel=0.025, segments=3, parent=table)
    bevelled_box("TABLE_Underframe", (2.58, 4.82, 0.08), (0, 0, 0.95), MAT_BLACK, fixture_collection, bevel=0.025, segments=3, parent=table)
    fluted_pedestal("TABLE_North", (0, 1.34, 0.49), 0.38, 0.86, table)
    fluted_pedestal("TABLE_South", (0, -1.34, 0.49), 0.38, 0.86, table)
    for y in (-2.47, 2.47):
        bevelled_box(f"TABLE_Light_Long_{y}", (2.56, 0.025, 0.025), (0, y, 0.97), MAT_ACID, fixture_collection, bevel=0.007, segments=2, parent=table)
    text_mesh("TABLE_Dime_Mark", "DIME.", (0, -2.65, 0.74), (math.pi / 2, 0, 0), 0.18, 0.007, MAT_ACID, fixture_collection, parent=table)

    rail = empty("ApparelRail", fixture_collection)
    cylinder_between("RAIL_Main", (0, -1.82, 2.64), (0, 1.82, 2.64), 0.034, MAT_BLACK, fixture_collection, vertices=24, parent=rail)
    bevelled_box("RAIL_Top_Shelf", (0.72, 3.92, 0.065), (-0.22, 0, 2.98), MAT_DARK, fixture_collection, bevel=0.022, segments=3, parent=rail)
    bevelled_box("RAIL_Shelf_Inlay", (0.67, 3.82, 0.012), (-0.22, 0, 3.02), MAT_OLIVE, fixture_collection, bevel=0.008, segments=2, parent=rail)
    for side in (-1.7, 1.7):
        cylinder_between(f"RAIL_Wall_Arm_{side}", (-0.47, side, 2.64), (0.04, side, 2.64), 0.026, MAT_BLACK, fixture_collection, vertices=20, parent=rail)
        bevelled_box(f"RAIL_Wall_Plate_{side}", (0.055, 0.25, 0.31), (-0.5, side, 2.64), MAT_GUNMETAL, fixture_collection, bevel=0.018, segments=3, parent=rail)
        for dz in (-0.09, 0.09):
            cylinder(f"RAIL_Bolt_{side}_{dz}", 0.018, 0.02, (-0.535, side + dz, 2.64), MAT_BRUSHED, fixture_collection, vertices=16, rotation=(0, math.pi / 2, 0), parent=rail)
    bevelled_box("RAIL_LED", (0.025, 3.48, 0.025), (0.025, 0, 2.72), MAT_ACID, fixture_collection, bevel=0.006, segments=2, parent=rail)

    pedestal = empty("EyewearPedestal", fixture_collection)
    fluted_pedestal("PEDESTAL", (0, 0, 0.6), 0.64, 1.16, pedestal)
    cylinder("PEDESTAL_Stone_Top", 0.68, 0.095, (0, 0, 1.21), MAT_STONE_LIGHT, fixture_collection, vertices=48, bevel=0.022, parent=pedestal)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.49, minor_radius=0.018, major_segments=48, minor_segments=10, location=(0, 0, 1.267))
    ring = move_to_collection(bpy.context.object, fixture_collection)
    ring.name = "PEDESTAL_Acid_Halo"
    ring.data.materials.append(MAT_ACID)
    ring.parent = pedestal
    bevelled_box("PEDESTAL_Product_Cradle", (0.62, 0.28, 0.045), (0, 0, 1.34), MAT_BLACK, fixture_collection, bevel=0.08, segments=5, parent=pedestal)

    counter = empty("ConcreteCounter", fixture_collection)
    bevelled_box("COUNTER_Stone_Body", (4.36, 1.62, 1.38), (0, 0, 0.7), MAT_STONE, fixture_collection, bevel=0.065, segments=4, parent=counter)
    bevelled_box("COUNTER_Stone_Top", (4.52, 1.76, 0.1), (0, 0, 1.43), MAT_STONE_LIGHT, fixture_collection, bevel=0.025, segments=3, parent=counter)
    bevelled_box("COUNTER_Recess", (1.56, 1.13, 0.62), (-1.05, 0, 1.79), MAT_DARK, fixture_collection, bevel=0.045, segments=4, parent=counter)
    bevelled_box("COUNTER_Glass_Case", (1.64, 1.2, 0.72), (-1.05, 0, 1.82), MAT_GLASS, fixture_collection, bevel=0.035, segments=3, parent=counter)
    for index, x in enumerate((-1.45, -1.05, -0.65)):
        bevelled_box(f"COUNTER_Product_{index}", (0.22, 0.42, 0.18 + index * 0.04), (x, -0.08, 1.61), (MAT_ACID, MAT_WHITE, MAT_DARK)[index], fixture_collection, bevel=0.035, segments=4, parent=counter)
    bevelled_box("COUNTER_Register", (0.66, 0.08, 0.62), (1.35, -0.08, 1.76), MAT_BLACK, fixture_collection, bevel=0.035, segments=3, rotation=(math.radians(-8), 0, 0), parent=counter)
    bevelled_box("COUNTER_Underlight", (4.15, 0.035, 0.07), (0, -0.835, 0.14), MAT_ACID, fixture_collection, bevel=0.012, segments=2, parent=counter)
    text_mesh("COUNTER_Dime_Mark", "DIME.", (0.22, -0.83, 0.72), (math.pi / 2, 0, 0), 0.27, 0.008, MAT_WHITE, fixture_collection, parent=counter)
    for index, (x, z, angle, length) in enumerate(((-1.78, 0.35, -0.18, 0.72), (-0.98, 0.93, 0.28, 0.58), (0.02, 0.48, -0.45, 0.85), (0.91, 0.84, 0.2, 0.63), (1.67, 0.34, -0.24, 0.46))):
        bevelled_box(f"COUNTER_Vein_{index}", (length, 0.01, 0.016), (x, -0.818, z), MAT_WHITE, fixture_collection, bevel=0.006, segments=2, rotation=(0, angle, 0), parent=counter)


make_shield_sunglasses()
make_battery()
make_garments()
make_fixtures()


def consolidate_root_meshes(root: bpy.types.Object) -> None:
    """Bake modifiers and batch direct children by material to cut web draw calls."""
    direct_meshes = [child for child in list(root.children) if child.type == "MESH"]
    for obj in direct_meshes:
        object_mode()
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        for modifier in list(obj.modifiers):
            try:
                bpy.ops.object.modifier_apply(modifier=modifier.name)
            except RuntimeError:
                # The exporter can still evaluate a modifier that cannot be
                # applied in the current context.
                pass
        obj.select_set(False)

    batches: dict[tuple[str, ...], list[bpy.types.Object]] = {}
    for obj in direct_meshes:
        material_key = tuple(mat.name if mat else "" for mat in obj.data.materials)
        batches.setdefault(material_key, []).append(obj)

    for material_key, objects in batches.items():
        if len(objects) < 2:
            continue
        object_mode()
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            obj.select_set(True)
        active = objects[0]
        bpy.context.view_layer.objects.active = active
        bpy.ops.object.join()
        safe_material = (material_key[0] if material_key else "Mesh").replace(" ", "_")
        active.name = f"{root.name}_{safe_material}"
        active.parent = root
        active.select_set(False)


for generated_root in (
    bpy.data.objects["ShieldSunglasses"],
    bpy.data.objects["BatteryProduct"],
    bpy.data.objects["WorkShirt"],
    bpy.data.objects["Jersey"],
    bpy.data.objects["Tee"],
    bpy.data.objects["Hoodie"],
    bpy.data.objects["ConcreteCounter"],
    bpy.data.objects["ApparelRail"],
    bpy.data.objects["EyewearPedestal"],
    bpy.data.objects["MerchTable"],
):
    consolidate_root_meshes(generated_root)


def select_collection_objects(collection: bpy.types.Collection) -> list[bpy.types.Object]:
    object_mode()
    bpy.ops.object.select_all(action="DESELECT")
    objects = list(collection.all_objects)
    for obj in objects:
        obj.hide_set(False)
        obj.hide_render = False
        obj.select_set(True)
    if objects:
        bpy.context.view_layer.objects.active = next((obj for obj in objects if obj.type == "MESH"), objects[0])
    return objects


def export_collection(collection: bpy.types.Collection, filename: str) -> dict[str, int | str]:
    objects = select_collection_objects(collection)
    filepath = MODEL_DIR / filename
    bpy.ops.export_scene.gltf(
        filepath=str(filepath),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_animations=False,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_cameras=False,
        export_lights=False,
    )
    mesh_count = sum(obj.type == "MESH" for obj in objects)
    triangles = sum(sum(len(poly.vertices) - 2 for poly in obj.data.polygons) for obj in objects if obj.type == "MESH")
    return {"file": str(filepath), "bytes": filepath.stat().st_size, "meshes": mesh_count, "source_triangles": triangles}


exports = [
    export_collection(glasses_collection, "dime-shield-sunglasses.glb"),
    export_collection(battery_collection, "dime-battery-product.glb"),
    export_collection(garment_collection, "dime-garment-kit.glb"),
    export_collection(fixture_collection, "dime-store-fixtures.glb"),
]

bpy.ops.object.select_all(action="DESELECT")
for unused_material in list(bpy.data.materials):
    if unused_material.users == 0 and unused_material.name.startswith(("WEB_", "FABRIC_", "GARMENT_")):
        bpy.data.materials.remove(unused_material)
images_packed_for_copy = [image for image in bpy.data.images if image.source == "FILE" and not image.packed_file]
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_COPY), copy=True, compress=True)
for image in images_packed_for_copy:
    if image.packed_file:
        image.unpack(method="USE_ORIGINAL")

result = {
    "status": "built",
    "source_blend": bpy.data.filepath,
    "development_copy": str(BLEND_COPY),
    "exports": exports,
    "missing_package_parts": [],
}
