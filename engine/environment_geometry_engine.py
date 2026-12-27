import bpy
import math


class EnvironmentGeometryEngine:

    def __init__(self, prefix="Room_"):

        self.prefix = prefix
        self.materials = {}
        self.objects = []
        self.active_group = None
        self.active_category = None

    def begin_group(self, name, category="furniture"):

        if self.active_group is not None:
            raise RuntimeError("Environment group already active")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Invalid environment group name")

        if category not in ("furniture", "decorative", "structural"):
            raise ValueError("Invalid environment group category")

        self.active_group = name
        self.active_category = category

    def end_group(self):

        if self.active_group is None:
            raise RuntimeError("No active environment group")

        self.active_group = None
        self.active_category = None

    def material(self, name, color, roughness=0.75,
                 metallic=0.0):

        key = (
            name, tuple(color), roughness, metallic
        )

        if key in self.materials:
            return self.materials[key]

        material = bpy.data.materials.new(
            self.prefix + name
        )

        material.use_nodes = True
        material.diffuse_color = (*color, 1.0)

        shader = material.node_tree.nodes.get(
            "Principled BSDF"
        )

        shader.inputs["Base Color"].default_value = (
            *color, 1.0
        )

        shader.inputs["Roughness"].default_value = roughness
        shader.inputs["Metallic"].default_value = metallic

        self.materials[key] = material

        return material

    def register(self, obj, name, material):

        obj.name = self.prefix + name

        if material is not None:
            obj.data.materials.append(material)

        if self.active_group is not None:

            obj["toonforge_environment_group"] = self.active_group
            obj["toonforge_environment_category"] = self.active_category

        self.objects.append(obj)

        return obj

    def bevel(self, obj, width, segments=3):

        if width > 0:

            modifier = obj.modifiers.new(
                "Rounded edges", "BEVEL"
            )

            modifier.width = width
            modifier.segments = segments
            modifier.use_clamp_overlap = True

            obj.modifiers.new(
                "Weighted normals", "WEIGHTED_NORMAL"
            )

        return obj

    def box(self, name, location, size, material,
            bevel=0.04, rotation=(0, 0, 0)):

        if any(value <= 0 for value in size):
            raise ValueError("Invalid box dimensions")

        bpy.ops.mesh.primitive_cube_add(
            size=1,
            location=location
        )

        obj = bpy.context.object
        obj.dimensions = size

        bpy.ops.object.transform_apply(
            location=False,
            rotation=False,
            scale=True
        )

        obj.rotation_euler = rotation

        self.register(obj, name, material)

        return self.bevel(obj, bevel)

    def sphere(self, name, location, scale, material):

        if any(value <= 0 for value in scale):
            raise ValueError("Invalid sphere dimensions")

        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=24,
            ring_count=16,
            location=location
        )

        obj = bpy.context.object
        obj.scale = scale

        for polygon in obj.data.polygons:
            polygon.use_smooth = True

        return self.register(obj, name, material)

    def cylinder(self, name, location, radius, depth,
                 material, rotation=(0, 0, 0),
                 bevel=0.02):

        if radius <= 0 or depth <= 0:
            raise ValueError("Invalid cylinder dimensions")

        bpy.ops.mesh.primitive_cylinder_add(
            vertices=32,
            radius=radius,
            depth=depth,
            location=location,
            rotation=rotation
        )

        obj = bpy.context.object

        for polygon in obj.data.polygons:
            polygon.use_smooth = len(polygon.vertices) == 4

        self.register(obj, name, material)

        return self.bevel(obj, bevel)

    def text(self, name, content, location, material,
             size=0.25, rotation=(math.pi / 2, 0, 0)):

        bpy.ops.object.text_add(
            location=location,
            rotation=rotation
        )

        obj = bpy.context.object
        obj.data.body = content
        obj.data.size = size
        obj.data.align_x = "CENTER"
        obj.data.align_y = "CENTER"
        obj.data.extrude = 0.001

        return self.register(obj, name, material)

    def summary(self):

        return {
            "objects": len(self.objects),
            "materials": len(self.materials),
            "meshes": sum(
                obj.type == "MESH"
                for obj in self.objects
            ),
            "text_objects": sum(
                obj.type == "FONT"
                for obj in self.objects
            )
        }
