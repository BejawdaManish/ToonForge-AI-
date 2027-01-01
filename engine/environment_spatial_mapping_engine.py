import math

from mathutils import Vector


class EnvironmentSpatialMappingEngine:

    GEOMETRY_TYPES = {"MESH", "CURVE", "FONT", "SURFACE"}

    @staticmethod
    def validate_bounds(bounds):

        lower = bounds["min"]
        upper = bounds["max"]

        if len(lower) != 3 or len(upper) != 3:

            raise ValueError("Invalid spatial dimensions")

        if not all(
            math.isfinite(v)
            for v in (*lower, *upper)
        ):

            raise ValueError("Non-finite spatial bounds")

        if any(
            lower[i] > upper[i]
            for i in range(3)
        ):

            raise ValueError("Invalid spatial bounds")

        return bounds

    @classmethod
    def from_points(cls, points):

        points = list(points)

        if not points:

            raise ValueError("No spatial points supplied")

        lower = tuple(
            min(point[i] for point in points)
            for i in range(3)
        )

        upper = tuple(
            max(point[i] for point in points)
            for i in range(3)
        )

        bounds = {
            "min": lower,
            "max": upper,
            "center": tuple(
                (lower[i] + upper[i]) / 2
                for i in range(3)
            ),
            "size": tuple(
                upper[i] - lower[i]
                for i in range(3)
            )
        }

        return cls.validate_bounds(bounds)

    @classmethod
    def object_bounds(cls, obj, depsgraph):

        if obj.type not in cls.GEOMETRY_TYPES:

            raise ValueError(
                f"Unsupported geometry: {obj.type}"
            )

        evaluated = obj.evaluated_get(depsgraph)

        # Curve bounding boxes can overestimate the
        # actual evaluated geometry.
        if obj.type == "CURVE":

            mesh = evaluated.to_mesh()

            try:

                if mesh is None or not mesh.vertices:

                    raise ValueError(
                        f"No evaluated curve geometry: {obj.name}"
                    )

                points = [
                    evaluated.matrix_world @ vertex.co
                    for vertex in mesh.vertices
                ]

                return cls.from_points(points)

            finally:

                evaluated.to_mesh_clear()

        corners = [
            evaluated.matrix_world @ Vector(corner)
            for corner in evaluated.bound_box
        ]

        return cls.from_points(corners)

    @classmethod
    def merge(cls, bounds_list):

        points = []

        for bounds in bounds_list:

            cls.validate_bounds(bounds)

            points.extend((
                bounds["min"],
                bounds["max"]
            ))

        return cls.from_points(points)

    @classmethod
    def collection_bounds(cls, collection, depsgraph):

        bounds = [
            cls.object_bounds(obj, depsgraph)
            for obj in collection.all_objects
            if obj.type in cls.GEOMETRY_TYPES
            and not obj.hide_render
        ]

        return cls.merge(bounds)

    @classmethod
    def expand(cls, bounds, margin):

        cls.validate_bounds(bounds)

        if not math.isfinite(margin) or margin < 0:

            raise ValueError("Invalid spatial margin")

        return cls.from_points((
            tuple(v - margin for v in bounds["min"]),
            tuple(v + margin for v in bounds["max"])
        ))

    @classmethod
    def overlaps(cls, first, second, margin=0.0):

        cls.validate_bounds(first)
        cls.validate_bounds(second)

        if not math.isfinite(margin) or margin < 0:

            raise ValueError("Invalid collision margin")

        return all(
            first["min"][i] <= second["max"][i] + margin
            and second["min"][i] <= first["max"][i] + margin
            for i in range(3)
        )

    @classmethod
    def distance(cls, first, second):

        cls.validate_bounds(first)
        cls.validate_bounds(second)

        gaps = [
            max(
                0.0,
                first["min"][i] - second["max"][i],
                second["min"][i] - first["max"][i]
            )
            for i in range(3)
        ]

        return math.sqrt(
            sum(gap ** 2 for gap in gaps)
        )

    @classmethod
    def scene_map(cls, scene, depsgraph):

        result = {}

        for obj in scene.objects:

            if obj.type not in cls.GEOMETRY_TYPES:

                continue

            if obj.hide_render:

                continue

            result[obj.name] = {
                "type": obj.type,
                "environment_object": obj.name.startswith(
                    "Room_"
                ),
                "bounds": cls.object_bounds(
                    obj, depsgraph
                )
            }

        return result
