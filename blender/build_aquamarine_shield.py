"""Build the Aquamarine Shield Sunglasses as a dedicated web asset.

The geometry follows Dime's front and three-quarter product photography: a
single bowed shield with a deep nose notch, crystal-clear molded temples,
compact hinges, lower-corner fasteners, and gold temple branding.  Keeping the
asset separate preserves the existing Ruby Shield model and lets the web scene
apply the Aquamarine-specific optical gradient independently.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon


PROJECT = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT / "public" / "models" / "dime-aquamarine-shield-sunglasses.glb"
BLEND_PATH = PROJECT / "blender" / "aquamarine-shield.blend"
COLLECTION_NAME = "DIME_AQUAMARINE_SHIELD"
ROOT_NAME = "AquamarineShieldSunglasses"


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
old_collection = bpy.data.collections.get(COLLECTION_NAME)
if old_collection:
    remove_collection_recursive(old_collection)
for qa_object in [obj for obj in bpy.data.objects if obj.name.startswith("AQUA_QA_")]:
    bpy.data.objects.remove(qa_object, do_unlink=True)

collection = bpy.data.collections.new(COLLECTION_NAME)
bpy.context.scene.collection.children.link(collection)


def move_to_collection(obj: bpy.types.Object) -> bpy.types.Object:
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
    roughness: float,
    metallic: float = 0.0,
    alpha: float = 1.0,
    transmission: float = 0.0,
    coat: float = 0.0,
    ior: float = 1.5,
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
    set_input(bsdf, "Coat Roughness", 0.035)
    set_input(bsdf, "IOR", ior)
    if alpha < 1.0:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
        elif hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    return mat


MAT_CLEAR = material(
    "AQUA_Clear_Acrylic_Glass",
    (0.88, 0.96, 1.0, 0.34),
    roughness=0.04,
    alpha=0.34,
    transmission=0.92,
    coat=1.0,
    ior=1.49,
)
MAT_CLEAR_EDGE = material(
    "AQUA_Polished_Clear_Edge_Glass",
    (0.68, 0.9, 1.0, 0.44),
    roughness=0.025,
    alpha=0.44,
    transmission=0.86,
    coat=1.0,
    ior=1.49,
)
MAT_LENS = material(
    "LENS_AQUAMARINE_GRADIENT",
    (0.72, 0.88, 0.98, 0.74),
    roughness=0.03,
    alpha=0.74,
    transmission=0.82,
    coat=1.0,
    ior=1.49,
)
MAT_GUNMETAL = material(
    "AQUA_Recessed_Gunmetal_Hardware",
    (0.055, 0.065, 0.07, 1.0),
    roughness=0.2,
    metallic=0.92,
    coat=0.35,
)
MAT_HINGE = material(
    "AQUA_Brushed_Hinge_Pin",
    (0.48, 0.52, 0.54, 1.0),
    roughness=0.2,
    metallic=0.96,
    coat=0.25,
)
MAT_GOLD = material(
    "AQUA_Dime_Gold_Temple_Mark",
    (0.92, 0.58, 0.09, 1.0),
    roughness=0.24,
    metallic=1.0,
    coat=0.45,
)


def parent_to(obj: bpy.types.Object, parent: bpy.types.Object | None) -> bpy.types.Object:
    if parent:
        obj.parent = parent
    return obj


def empty(name: str) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    collection.objects.link(obj)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.12
    return obj


def bevelled_box(
    name: str,
    dimensions: tuple[float, float, float],
    location: tuple[float, float, float],
    mat: bpy.types.Material,
    *,
    bevel: float,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(location=location)
    obj = move_to_collection(bpy.context.object)
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    modifier = obj.modifiers.new("Polished edge", "BEVEL")
    modifier.width = bevel
    modifier.segments = 4
    modifier.limit_method = "ANGLE"
    obj.data.materials.append(mat)
    return parent_to(obj, parent)


def cylinder(
    name: str,
    radius: float,
    depth: float,
    location: tuple[float, float, float],
    mat: bpy.types.Material,
    *,
    rotation: tuple[float, float, float] = (0, 0, 0),
    vertices: int = 32,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices,
        radius=radius,
        depth=depth,
        location=location,
        rotation=rotation,
    )
    obj = move_to_collection(bpy.context.object)
    obj.name = name
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    bevel = obj.modifiers.new("Hardware edge", "BEVEL")
    bevel.width = min(radius * 0.22, 0.004)
    bevel.segments = 2
    return parent_to(obj, parent)


def uv_sphere(
    name: str,
    radius: float,
    location: tuple[float, float, float],
    scale: tuple[float, float, float],
    mat: bpy.types.Material,
    *,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=radius, location=location)
    obj = move_to_collection(bpy.context.object)
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return parent_to(obj, parent)


def text_mesh(
    name: str,
    body: str,
    location: tuple[float, float, float],
    rotation: tuple[float, float, float],
    size: float,
    mat: bpy.types.Material,
    *,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    bpy.ops.object.text_add(location=location, rotation=rotation)
    obj = move_to_collection(bpy.context.object)
    obj.name = name
    obj.data.body = body
    obj.data.align_x = "CENTER"
    obj.data.align_y = "CENTER"
    obj.data.size = size
    obj.data.resolution_u = 3
    obj.data.extrude = 0.0015
    obj.data.bevel_depth = 0.0005
    obj.data.bevel_resolution = 1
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
    *,
    parent: bpy.types.Object,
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
    bevel = obj.modifiers.new("Molded temple edge", "BEVEL")
    bevel.width = 0.008
    bevel.segments = 4
    return parent_to(obj, parent)


def shield_depth(x: float) -> float:
    """Bow the center toward the viewer (-Y) and sweep the corners rearward."""
    ratio = min(1.0, abs(x) / 0.68)
    return -0.056 + 0.086 * ratio ** 1.72


def mirrored_shield_outline(*, inset: bool) -> list[tuple[float, float]]:
    if inset:
        right_half = [
            (0.0, 0.202),
            (0.10, 0.202), (0.22, 0.200), (0.34, 0.198), (0.46, 0.195), (0.58, 0.190),
            (0.622, 0.173), (0.646, 0.144), (0.644, 0.068), (0.630, -0.105),
            (0.615, -0.158), (0.585, -0.194),
            (0.520, -0.208), (0.410, -0.212), (0.305, -0.212), (0.200, -0.205),
            (0.178, -0.184), (0.164, -0.145), (0.150, -0.095), (0.132, -0.036),
            (0.110, 0.016), (0.082, 0.067), (0.050, 0.105), (0.0, 0.124),
        ]
    else:
        right_half = [
            (0.0, 0.235),
            (0.10, 0.235), (0.22, 0.233), (0.35, 0.231), (0.48, 0.228), (0.60, 0.223),
            (0.648, 0.207), (0.678, 0.176), (0.676, 0.090), (0.662, -0.125),
            (0.642, -0.188), (0.608, -0.221),
            (0.548, -0.235), (0.430, -0.239), (0.315, -0.238), (0.185, -0.231),
            (0.160, -0.207), (0.145, -0.166), (0.132, -0.112), (0.118, -0.048),
            (0.096, 0.013), (0.070, 0.065), (0.038, 0.102), (0.0, 0.112),
        ]
    return right_half + [(-x, z) for x, z in reversed(right_half[1:-1])]


def curved_plate(
    name: str,
    outline: list[tuple[float, float]],
    mat: bpy.types.Material,
    *,
    depth_offset: float,
    thickness: float,
    bevel_width: float,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    flat = [Vector((x, z, 0.0)) for x, z in outline]
    triangles = tessellate_polygon([flat])

    def nearest_index(point: Vector | int) -> int:
        if isinstance(point, int):
            return point
        return min(range(len(flat)), key=lambda index: (flat[index] - point).length_squared)

    vertices = [(x, shield_depth(x) + depth_offset, z) for x, z in outline]
    # The outline is clockwise in X/Z. Reverse each triangle so the polished
    # front face points toward -Y, away from the wearer.
    faces = [tuple(reversed(tuple(nearest_index(point) for point in triangle))) for triangle in triangles]
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    solidify = obj.modifiers.new("Optical thickness", "SOLIDIFY")
    solidify.thickness = thickness
    solidify.offset = 0.0
    solidify.use_even_offset = True
    bevel = obj.modifiers.new("Polished perimeter", "BEVEL")
    bevel.width = bevel_width
    bevel.segments = 3
    bevel.limit_method = "ANGLE"
    return parent_to(obj, parent)


def perimeter_inset(
    name: str,
    outline: list[tuple[float, float]],
    *,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 2
    curve.bevel_depth = 0.0065
    curve.bevel_resolution = 3
    curve.use_fill_caps = True
    spline = curve.splines.new("POLY")
    spline.points.add(len(outline) - 1)
    for point, (x, z) in zip(spline.points, outline):
        point.co = (x, shield_depth(x) - 0.016, z, 1.0)
    spline.use_cyclic_u = True
    obj = bpy.data.objects.new(name, curve)
    collection.objects.link(obj)
    curve.materials.append(MAT_CLEAR_EDGE)
    parent_to(obj, parent)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    obj.select_set(False)
    return obj


root = empty(ROOT_NAME)
outer_outline = mirrored_shield_outline(inset=False)
lens_outline = mirrored_shield_outline(inset=True)

curved_plate(
    "FRAME_One_Piece_Clear_Shield",
    outer_outline,
    MAT_CLEAR,
    depth_offset=0.0,
    thickness=0.032,
    bevel_width=0.007,
    parent=root,
)
curved_plate(
    "LENS_Aquamarine_Gradient_Insert",
    lens_outline,
    MAT_LENS,
    depth_offset=0.020,
    thickness=0.009,
    bevel_width=0.004,
    parent=root,
)
perimeter_inset("FRAME_Polished_Inset_Line", lens_outline, parent=root)

for side in (-1, 1):
    hinge_x = side * 0.681
    bevelled_box(
        f"HINGE_Clear_Block_{side}",
        (0.078, 0.125, 0.092),
        (hinge_x, 0.074, 0.157),
        MAT_CLEAR,
        bevel=0.014,
        parent=root,
    )
    bevelled_box(
        f"HINGE_Dark_Spacer_{side}",
        (0.010, 0.038, 0.100),
        (side * 0.672, 0.020, 0.126),
        MAT_GUNMETAL,
        bevel=0.004,
        parent=root,
    )
    cylinder(
        f"HINGE_Clear_Knuckle_{side}",
        0.017,
        0.086,
        (side * 0.699, 0.078, 0.157),
        MAT_CLEAR_EDGE,
        vertices=32,
        parent=root,
    )
    cylinder(
        f"HINGE_Metal_Pin_{side}",
        0.006,
        0.100,
        (side * 0.699, 0.078, 0.157),
        MAT_HINGE,
        vertices=24,
        parent=root,
    )

    arm_outline = [
        (0.055, 0.202), (0.170, 0.194), (0.430, 0.158), (0.610, 0.102),
        (0.716, 0.016), (0.745, -0.060), (0.724, -0.112), (0.675, -0.126),
        (0.633, -0.094), (0.596, -0.030), (0.438, 0.070), (0.165, 0.112),
        (0.055, 0.118),
    ]
    arm = extruded_yz_shape(
        f"TEMPLE_Clear_Molded_Arm_{side}",
        arm_outline,
        0.060,
        MAT_CLEAR,
        parent=root,
    )
    arm.location.x = side * 0.690
    arm.rotation_euler[2] = side * math.radians(2.3)

    text_mesh(
        f"BRAND_Gold_Dime_Temple_{side}",
        "DIME",
        (side * 0.724, 0.286, 0.145),
        (math.pi / 2, 0.0, side * math.pi / 2),
        0.051,
        MAT_GOLD,
        parent=root,
    )

    # The dark recessed screw heads are prominent in the lower front corners.
    fastener_x = side * 0.555
    cylinder(
        f"HARDWARE_Lower_Corner_Fastener_{side}",
        0.011,
        0.016,
        (fastener_x, shield_depth(fastener_x) - 0.030, -0.198),
        MAT_GUNMETAL,
        rotation=(math.pi / 2, 0, 0),
        vertices=24,
        parent=root,
    )


def consolidate_root_meshes(asset_root: bpy.types.Object) -> None:
    """Apply modifiers and batch equal materials to keep the GLB inexpensive."""
    direct_meshes = [child for child in list(asset_root.children) if child.type == "MESH"]
    for obj in direct_meshes:
        object_mode()
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        for modifier in list(obj.modifiers):
            try:
                bpy.ops.object.modifier_apply(modifier=modifier.name)
            except RuntimeError:
                pass
        obj.select_set(False)

    batches: dict[tuple[str, ...], list[bpy.types.Object]] = {}
    for obj in direct_meshes:
        key = tuple(mat.name if mat else "" for mat in obj.data.materials)
        batches.setdefault(key, []).append(obj)

    for key, objects in batches.items():
        if len(objects) < 2:
            continue
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = objects[0]
        bpy.ops.object.join()
        safe_name = (key[0] if key else "Mesh").replace(" ", "_")
        objects[0].name = f"{ROOT_NAME}_{safe_name}"
        objects[0].parent = asset_root
        objects[0].select_set(False)


consolidate_root_meshes(root)

MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
BLEND_PATH.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action="DESELECT")
export_objects = list(collection.all_objects)
for obj in export_objects:
    obj.hide_set(False)
    obj.hide_render = False
    obj.select_set(True)
bpy.context.view_layer.objects.active = next((obj for obj in export_objects if obj.type == "MESH"), root)
bpy.ops.export_scene.gltf(
    filepath=str(MODEL_PATH),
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

bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH), compress=True)

triangles = sum(
    sum(max(0, len(polygon.vertices) - 2) for polygon in obj.data.polygons)
    for obj in export_objects
    if obj.type == "MESH"
)
print(json.dumps({
    "status": "built",
    "glb": str(MODEL_PATH),
    "blend": str(BLEND_PATH),
    "bytes": MODEL_PATH.stat().st_size,
    "objects": len(export_objects),
    "source_triangles": triangles,
}))
