"""Build the Ruby Shield Sunglasses as a dedicated web asset.

The model follows Dime's front and three-quarter product photography: a bowed
glossy ruby-to-amber full rim, a recessed rose-mirror shield, a deep nose
opening, broad molded red temples, compact hinges, corner fasteners, and gold
temple branding. Keeping this asset separate preserves the Aquamarine model
and lets the storefront give each colorway its own optical treatment.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon


PROJECT = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT / "public" / "models" / "dime-ruby-shield-sunglasses.glb"
BLEND_PATH = PROJECT / "blender" / "ruby-shield.blend"
COLLECTION_NAME = "DIME_RUBY_SHIELD"
ROOT_NAME = "RubyShieldSunglasses"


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
for qa_object in [obj for obj in bpy.data.objects if obj.name.startswith("RUBY_QA_")]:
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


MAT_FRAME = material(
    "FRAME_RUBY_GRADIENT",
    (0.47, 0.003, 0.018, 1.0),
    roughness=0.22,
    coat=0.82,
)
MAT_TEMPLE = material(
    "RUBY_Temple_Red",
    (0.45, 0.003, 0.016, 1.0),
    roughness=0.2,
    coat=0.86,
)
MAT_LENS = material(
    "LENS_RUBY_MIRROR",
    (0.81, 0.53, 0.51, 1.0),
    roughness=0.045,
    metallic=0.34,
    transmission=0.08,
    coat=1.0,
    ior=1.50,
)
MAT_HARDWARE = material(
    "RUBY_Dark_Hinge_Hardware",
    (0.035, 0.026, 0.025, 1.0),
    roughness=0.18,
    metallic=0.82,
    coat=0.4,
)
MAT_GOLD = material(
    "RUBY_Dime_Gold_Temple_Mark",
    (0.96, 0.61, 0.10, 1.0),
    roughness=0.2,
    metallic=0.94,
    coat=0.55,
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
    modifier = obj.modifiers.new("Molded edge", "BEVEL")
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
    vertices: int = 28,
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
    bevel.width = min(radius * 0.2, 0.0035)
    bevel.segments = 2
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
    obj.data.space_character = 1.0
    obj.data.resolution_u = 4
    obj.data.extrude = 0.0014
    obj.data.bevel_depth = 0.0005
    obj.data.bevel_resolution = 1
    obj.data.materials.append(mat)
    parent_to(obj, parent)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    obj.select_set(False)
    return obj


def ellipsoid(
    name: str,
    location: tuple[float, float, float],
    scale: tuple[float, float, float],
    rotation: tuple[float, float, float],
    mat: bpy.types.Material,
    *,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.0, location=location, rotation=rotation)
    obj = move_to_collection(bpy.context.object)
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return parent_to(obj, parent)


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
    bevel.width = 0.009
    bevel.segments = 4
    return parent_to(obj, parent)


def ruby_depth(x: float) -> float:
    """Bow the bridge toward the viewer (-Y) and sweep the corners rearward."""
    ratio = min(1.0, abs(x) / 0.71)
    return -0.060 + 0.096 * ratio ** 1.68


def polygon_area(points: list[tuple[float, float]]) -> float:
    return 0.5 * sum(
        x0 * z1 - x1 * z0
        for (x0, z0), (x1, z1) in zip(points, points[1:] + points[:1])
    )


def winding(points: list[tuple[float, float]], *, clockwise: bool) -> list[tuple[float, float]]:
    is_clockwise = polygon_area(points) < 0
    return points if is_clockwise == clockwise else list(reversed(points))


def mirror_outline(right: list[tuple[float, float]]) -> list[tuple[float, float]]:
    return [(-x, z) for x, z in right]


def chaikin(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Round a closed product contour without adding subdivision modifiers."""
    rounded: list[tuple[float, float]] = []
    for (x0, z0), (x1, z1) in zip(points, points[1:] + points[:1]):
        rounded.append((0.75 * x0 + 0.25 * x1, 0.75 * z0 + 0.25 * z1))
        rounded.append((0.25 * x0 + 0.75 * x1, 0.25 * z0 + 0.75 * z1))
    return rounded


def frame_outer_outline() -> list[tuple[float, float]]:
    return winding([
        (-0.710, 0.205), (-0.675, 0.230), (-0.560, 0.242), (-0.350, 0.248),
        (-0.125, 0.250), (0.125, 0.250), (0.350, 0.248), (0.560, 0.242),
        (0.675, 0.230), (0.710, 0.205), (0.707, 0.118), (0.695, 0.010),
        (0.677, -0.118), (0.646, -0.192), (0.590, -0.226), (0.480, -0.239),
        (0.340, -0.242), (0.235, -0.236), (0.190, -0.214), (0.163, -0.174),
        (0.139, -0.112), (0.116, -0.041), (0.093, 0.026), (0.066, 0.082),
        (0.035, 0.113), (0.000, 0.122), (-0.035, 0.113), (-0.066, 0.082),
        (-0.093, 0.026), (-0.116, -0.041), (-0.139, -0.112), (-0.163, -0.174),
        (-0.190, -0.214), (-0.235, -0.236), (-0.340, -0.242), (-0.480, -0.239),
        (-0.590, -0.226), (-0.646, -0.192), (-0.677, -0.118), (-0.695, 0.010),
        (-0.707, 0.118),
    ], clockwise=True)


def right_aperture_outline() -> list[tuple[float, float]]:
    return winding([
        (0.104, 0.176), (0.175, 0.187), (0.330, 0.190), (0.500, 0.187),
        (0.610, 0.177), (0.641, 0.156), (0.641, 0.074), (0.629, -0.040),
        (0.612, -0.120), (0.582, -0.161), (0.525, -0.178), (0.400, -0.184),
        (0.292, -0.181), (0.231, -0.168), (0.205, -0.140), (0.187, -0.088),
        (0.168, -0.025), (0.148, 0.039), (0.128, 0.102),
    ], clockwise=False)


def right_lens_outline() -> list[tuple[float, float]]:
    """Oversize the hidden insert so no dark seam leaks through the aperture."""
    return winding([
        (0.060, 0.216), (0.150, 0.220), (0.340, 0.222), (0.530, 0.218),
        (0.666, 0.204), (0.681, 0.176), (0.682, 0.055), (0.668, -0.075),
        (0.650, -0.150), (0.615, -0.191), (0.550, -0.209), (0.400, -0.215),
        (0.268, -0.211), (0.198, -0.195), (0.170, -0.165), (0.152, -0.105),
        (0.131, -0.032), (0.110, 0.045), (0.088, 0.125),
    ], clockwise=True)


def nearest_index(flat: list[Vector], point: Vector | int) -> int:
    if isinstance(point, int):
        return point
    return min(range(len(flat)), key=lambda index: (flat[index] - point).length_squared)


def curved_ring(
    name: str,
    outer: list[tuple[float, float]],
    holes: list[list[tuple[float, float]]],
    mat: bpy.types.Material,
    *,
    thickness: float,
    bevel_width: float,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    loops = [winding(chaikin(outer), clockwise=True)] + [winding(chaikin(loop), clockwise=False) for loop in holes]
    vector_loops = [[Vector((x, z, 0.0)) for x, z in loop] for loop in loops]
    flat = [point for loop in vector_loops for point in loop]
    triangles = tessellate_polygon(vector_loops)
    vertices = [(point.x, 0.0, point.y) for point in flat]
    faces = [tuple(reversed(tuple(nearest_index(flat, point) for point in triangle))) for triangle in triangles]

    expected_area = abs(polygon_area(loops[0])) - sum(abs(polygon_area(loop)) for loop in loops[1:])
    triangle_area = 0.0
    for triangle in faces:
        a, b, c = (flat[index] for index in triangle)
        triangle_area += abs((b - a).cross(c - a).z) * 0.5
    if expected_area <= 0 or not math.isclose(triangle_area, expected_area, rel_tol=0.04, abs_tol=0.004):
        raise RuntimeError(f"Frame aperture tessellation failed: expected {expected_area:.4f}, got {triangle_area:.4f}")

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.subdivide(number_cuts=1, smoothness=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    for vertex in mesh.vertices:
        vertex.co.y = ruby_depth(vertex.co.x)
    mesh.update()
    obj.select_set(False)
    solidify = obj.modifiers.new("Molded frame depth", "SOLIDIFY")
    solidify.thickness = thickness
    solidify.offset = 0.0
    solidify.use_even_offset = False
    bevel = obj.modifiers.new("Soft molded perimeter", "BEVEL")
    bevel.width = bevel_width
    bevel.segments = 3
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(70)
    return parent_to(obj, parent)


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
    outline = winding(chaikin(outline), clockwise=True)
    flat = [Vector((x, z, 0.0)) for x, z in outline]
    triangles = tessellate_polygon([flat])
    # Tessellate in a flat plane first, then add interior samples before the
    # wrap deformation. Without those samples, a few long triangles can cut
    # across the bowed shield at oblique viewing angles.
    vertices = [(x, 0.0, z) for x, z in outline]
    faces = [tuple(reversed(tuple(nearest_index(flat, point) for point in triangle))) for triangle in triangles]
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.subdivide(number_cuts=2, smoothness=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    for vertex in mesh.vertices:
        vertex.co.y = ruby_depth(vertex.co.x) + depth_offset
    mesh.update()
    obj.select_set(False)
    solidify = obj.modifiers.new("Optical thickness", "SOLIDIFY")
    solidify.thickness = thickness
    solidify.offset = 0.0
    solidify.use_even_offset = True
    bevel = obj.modifiers.new("Polished lens edge", "BEVEL")
    bevel.width = bevel_width
    bevel.segments = 3
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(65)
    return parent_to(obj, parent)


root = empty(ROOT_NAME)
outer = frame_outer_outline()
right_aperture = right_aperture_outline()
left_aperture = mirror_outline(right_aperture)

curved_ring(
    "FRAME_Ruby_Full_Rim",
    outer,
    [left_aperture, right_aperture],
    MAT_FRAME,
    thickness=0.038,
    bevel_width=0.007,
    parent=root,
)
right_lens = right_lens_outline()
for side, lens_outline in ((-1, mirror_outline(right_lens)), (1, right_lens)):
    curved_plate(
        f"LENS_Ruby_Recessed_Insert_{side}",
        lens_outline,
        MAT_LENS,
        depth_offset=0.020,
        thickness=0.009,
        bevel_width=0.0035,
        parent=root,
    )

for side in (-1, 1):
    hinge_x = side * 0.700
    hinge_y = ruby_depth(hinge_x) + 0.035
    bevelled_box(
        f"HINGE_Ruby_Integrated_Block_{side}",
        (0.072, 0.108, 0.100),
        (hinge_x, hinge_y + 0.032, 0.146),
        MAT_TEMPLE,
        bevel=0.013,
        parent=root,
    )
    bevelled_box(
        f"HINGE_Dark_Gasket_{side}",
        (0.007, 0.042, 0.092),
        (side * 0.684, hinge_y - 0.012, 0.139),
        MAT_HARDWARE,
        bevel=0.003,
        parent=root,
    )
    cylinder(
        f"HINGE_Recessed_Pin_{side}",
        0.005,
        0.084,
        (side * 0.708, hinge_y + 0.048, 0.145),
        MAT_HARDWARE,
        vertices=24,
        parent=root,
    )

    arm_outline = [
        (0.064, 0.205), (0.170, 0.198), (0.365, 0.178), (0.525, 0.145),
        (0.626, 0.092), (0.690, 0.024), (0.731, -0.056), (0.735, -0.112),
        (0.713, -0.151), (0.671, -0.158), (0.643, -0.129), (0.622, -0.070),
        (0.586, -0.006), (0.510, 0.058), (0.356, 0.103), (0.168, 0.128),
        (0.064, 0.132),
    ]
    arm = extruded_yz_shape(
        f"TEMPLE_Ruby_Molded_Arm_{side}",
        arm_outline,
        0.060,
        MAT_TEMPLE,
        parent=root,
    )
    arm.location.x = side * 0.704
    arm.rotation_euler[2] = side * math.radians(2.6)

    text_mesh(
        f"BRAND_Gold_Dime_Temple_{side}",
        "DIME",
        (side * 0.739, 0.315, 0.143),
        (math.pi / 2, 0.0, side * math.pi / 2),
        0.058,
        MAT_GOLD,
        parent=root,
    )

    # A small three-leaf emblem near each ear tip mirrors the reference mark.
    for leaf_index, (dy, dz, angle) in enumerate(((0.0, 0.0, 0.0), (-0.012, 0.012, 0.58), (-0.012, -0.012, -0.58))):
        ellipsoid(
            f"BRAND_Gold_Tip_Leaf_{side}_{leaf_index}",
            (side * 0.690, 0.692 + dy, -0.096 + dz),
            (0.0018, 0.013, 0.0055),
            (0.0, angle, 0.0),
            MAT_GOLD,
            parent=root,
        )

    fastener_x = side * 0.583
    cylinder(
        f"HARDWARE_Lower_Corner_Fastener_{side}",
        0.008,
        0.014,
        (fastener_x, ruby_depth(fastener_x) - 0.026, -0.211),
        MAT_HARDWARE,
        rotation=(math.pi / 2, 0, 0),
        vertices=20,
        parent=root,
    )


def apply_modifiers(asset_root: bpy.types.Object) -> None:
    for obj in [child for child in list(asset_root.children) if child.type == "MESH"]:
        object_mode()
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        for modifier in list(obj.modifiers):
            try:
                bpy.ops.object.modifier_apply(modifier=modifier.name)
            except RuntimeError:
                pass
        material_names = {mat.name for mat in obj.data.materials if mat}
        if MAT_FRAME.name in material_names or MAT_LENS.name in material_names:
            for polygon in obj.data.polygons:
                polygon.use_smooth = True
        obj.select_set(False)


def srgb(hex_color: str) -> tuple[float, float, float, float]:
    value = hex_color.lstrip("#")
    channels = [int(value[index:index + 2], 16) / 255.0 for index in (0, 2, 4)]

    def linear(channel: float) -> float:
        return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4

    return linear(channels[0]), linear(channels[1]), linear(channels[2]), 1.0


def mix(a: tuple[float, float, float, float], b: tuple[float, float, float, float], amount: float) -> tuple[float, float, float, float]:
    amount = max(0.0, min(1.0, amount))
    return tuple(a[index] + (b[index] - a[index]) * amount for index in range(4))


def add_point_colors(
    obj: bpy.types.Object,
    name: str,
    color_fn,
) -> None:
    mesh = obj.data
    existing = mesh.color_attributes.get(name)
    if existing:
        mesh.color_attributes.remove(existing)
    attribute = mesh.color_attributes.new(name=name, type="FLOAT_COLOR", domain="POINT")
    for vertex, datum in zip(mesh.vertices, attribute.data):
        datum.color = color_fn(vertex.co)
    index = mesh.color_attributes.find(name)
    mesh.color_attributes.active_color_index = index
    mesh.color_attributes.render_color_index = index


def connect_vertex_color(mat: bpy.types.Material, attribute_name: str) -> None:
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    old = nodes.get(f"{attribute_name}_Node")
    if old:
        nodes.remove(old)
    vertex_color = nodes.new("ShaderNodeVertexColor")
    vertex_color.name = f"{attribute_name}_Node"
    vertex_color.layer_name = attribute_name
    links.new(vertex_color.outputs["Color"], bsdf.inputs["Base Color"])


def add_product_gradients(asset_root: bpy.types.Object) -> None:
    frame_ruby = srgb("#b70824")
    frame_vermilion = srgb("#ea3b17")
    frame_amber = srgb("#f5a800")
    lens_rose = srgb("#e6b8be")
    lens_cyan = srgb("#a8dce8")
    lens_gold = srgb("#f1bd70")

    for obj in [child for child in asset_root.children if child.type == "MESH"]:
        material_names = {mat.name for mat in obj.data.materials if mat}
        if MAT_FRAME.name in material_names:
            def frame_color(co: Vector) -> tuple[float, float, float, float]:
                edge = min(1.0, abs(co.x) / 0.71)
                height = max(0.0, min(1.0, (co.z + 0.25) / 0.50))
                warm = max(0.0, min(1.0, ((edge - 0.18) / 0.82) * (0.60 + 0.40 * (1.0 - height))))
                if warm < 0.67:
                    return mix(frame_ruby, frame_vermilion, warm / 0.67)
                return mix(frame_vermilion, frame_amber, (warm - 0.67) / 0.33)

            add_point_colors(obj, "RubyFrameColor", frame_color)
        if MAT_LENS.name in material_names:
            def lens_color(co: Vector) -> tuple[float, float, float, float]:
                edge = min(1.0, abs(co.x) / 0.66)
                height = max(0.0, min(1.0, (co.z + 0.21) / 0.42))
                cyan_band = max(0.0, min(1.0, (height - 0.68) / 0.32)) * 0.72
                color = mix(lens_rose, lens_cyan, cyan_band)
                gold_edge = max(0.0, min(1.0, (edge - 0.68) / 0.32)) * (0.72 - 0.24 * height)
                return mix(color, lens_gold, gold_edge)

            add_point_colors(obj, "RubyLensColor", lens_color)

    connect_vertex_color(MAT_FRAME, "RubyFrameColor")
    connect_vertex_color(MAT_LENS, "RubyLensColor")


def consolidate_root_meshes(asset_root: bpy.types.Object) -> None:
    """Batch equal materials after modifiers so the GLB stays browser-friendly."""
    apply_modifiers(asset_root)
    direct_meshes = [child for child in list(asset_root.children) if child.type == "MESH"]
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
add_product_gradients(root)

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
