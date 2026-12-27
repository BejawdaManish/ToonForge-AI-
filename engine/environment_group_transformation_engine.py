import math

from collections import defaultdict
from mathutils import Vector

from environment_spatial_mapping_engine import (
    EnvironmentSpatialMappingEngine
)


class EnvironmentGroupTransformationEngine:

    GROUP_KEY = "toonforge_environment_group"

    CATEGORY_KEY = "toonforge_environment_category"

    @classmethod
    def collect_groups(cls, scene):

        groups = defaultdict(list)

        for obj in scene.objects:

            if not obj.name.startswith("Room_"):
                continue

            group = obj.get(cls.GROUP_KEY)

            category = obj.get(cls.CATEGORY_KEY)

            if group and category in (
                "furniture", "decorative"
            ):

                groups[group].append(obj)

        return dict(groups)

    @staticmethod
    def group_bounds(objects, depsgraph):

        spatial = EnvironmentSpatialMappingEngine

        return spatial.merge(
            spatial.object_bounds(obj, depsgraph)
            for obj in objects
        )

    @classmethod
    def translate(cls, objects, offset):

        import bpy

        objects = list(objects)

        if not objects:

            raise ValueError("Empty environment group")

        if len(offset) != 3 or not all(
            math.isfinite(value)
            for value in offset
        ):

            raise ValueError("Invalid translation")

        if abs(offset[2]) > 1e-9:

            raise ValueError(
                "Vertical relocation is not supported"
            )

        group = objects[0].get(cls.GROUP_KEY)

        if not group:

            raise ValueError("Unregistered environment group")

        if len(set(objects)) != len(objects):

            raise ValueError("Duplicate group objects")

        for obj in objects:

            if (
                not obj.name.startswith("Room_")
                or obj.get(cls.GROUP_KEY) != group
                or obj.get(cls.CATEGORY_KEY) not in (
                    "furniture", "decorative"
                )
                or obj.parent is not None
                or len(obj.constraints) > 0
                or obj.animation_data is not None
            ):

                raise ValueError(
                    f"Unsafe group member: {obj.name}"
                )

        registered = cls.collect_groups(
            bpy.context.scene
        ).get(group, [])

        if set(objects) != set(registered):

            raise ValueError("Incomplete environment group")

        originals = {
            obj.name: obj.matrix_world.copy()
            for obj in objects
        }

        translation = Vector(offset)

        max_error = 0.0

        try:

            for obj in objects:

                matrix = originals[obj.name].copy()

                matrix.translation += translation

                obj.matrix_world = matrix

            bpy.context.view_layer.update()

            for obj in objects:

                expected = originals[obj.name].copy()

                expected.translation += translation

                actual = obj.matrix_world

                error = max(
                    abs(actual[i][j] - expected[i][j])
                    for i in range(4)
                    for j in range(4)
                )

                max_error = max(max_error, error)

            if max_error > 1e-5:

                raise RuntimeError(
                    "Group transformation verification failed"
                )

        except Exception:

            for obj in objects:

                obj.matrix_world = originals[obj.name]

            bpy.context.view_layer.update()

            raise

        return {
            "group": group,
            "objects_moved": len(objects),
            "offset": tuple(offset),
            "max_transform_error": max_error,
            "relative_transforms_preserved": True
        }
