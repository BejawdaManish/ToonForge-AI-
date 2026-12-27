import bpy
import math

from mathutils import Vector

from environment_spatial_mapping_engine import (
    EnvironmentSpatialMappingEngine
)


class AdaptiveChairGeometryEngine:

    PROFILE_VERSION = 1
    TOLERANCE = .0001

    COMPONENTS = {
        "Room_ChairSeat",
        "Room_ChairBack",
        "Room_ChairLeg"
    }

    @classmethod
    def collect(cls, scene, seat_name):

        seat = scene.objects.get(seat_name)

        if seat is None:
            raise ValueError("Seat not found")

        if seat.name.split(".")[0] != "Room_ChairSeat":
            raise ValueError("Unsupported seat")

        group = seat.get(
            "toonforge_environment_group"
        )

        if not group:
            raise RuntimeError("Missing furniture group")

        objects = [
            obj for obj in scene.objects
            if obj.get(
                "toonforge_environment_group"
            ) == group
            and obj.name.split(".")[0]
            in cls.COMPONENTS
        ]

        counts = {
            name: sum(
                obj.name.split(".")[0] == name
                for obj in objects
            )
            for name in cls.COMPONENTS
        }

        if counts != {
            "Room_ChairSeat": 1,
            "Room_ChairBack": 1,
            "Room_ChairLeg": 4
        }:

            raise RuntimeError(
                "Incomplete chair geometry"
            )

        for obj in objects:

            if (
                obj.type != "MESH"
                or obj.parent
                or obj.constraints
                or obj.animation_data
            ):

                raise RuntimeError(
                    f"Unsupported chair object: {obj.name}"
                )

            if any(
                abs(value) > cls.TOLERANCE
                for value in obj.matrix_world.to_euler()
            ):

                raise RuntimeError(
                    "Rotated chairs not supported"
                )

        return seat, objects

    @staticmethod
    def bounds(obj):

        return EnvironmentSpatialMappingEngine.object_bounds(
            obj,
            bpy.context.evaluated_depsgraph_get()
        )

    @classmethod
    def adapt(cls, scene, seat_name, contact):

        seat, objects = cls.collect(
            scene, seat_name
        )

        bpy.context.view_layer.update()

        before = cls.bounds(seat)

        width = before["size"][0]
        depth = before["size"][1]

        old_top = before["max"][2]

        ground = contact["ground_height"]
        new_top = contact["world_seat_height"]

        required_width = contact[
            "required_seat_width"
        ]

        required_depth = contact[
            "required_seat_depth"
        ]

        values = (
            width, depth, old_top,
            ground, new_top,
            required_width, required_depth
        )

        if not all(
            math.isfinite(value)
            for value in values
        ):

            raise ValueError("Invalid chair dimensions")

        if min(
            width, depth,
            required_width, required_depth,
            old_top - ground,
            new_top - ground
        ) <= 0:

            raise ValueError("Invalid chair dimensions")

        sx = max(
            1.0, required_width / width
        )

        sy = max(
            1.0, required_depth / depth
        )

        sz = (
            (new_top - ground)
            / (old_top - ground)
        )

        center = Vector(before["center"])

        original = {
            obj.name: obj.matrix_world.copy()
            for obj in objects
        }

        try:

            for obj in objects:

                matrix = obj.matrix_world.copy()

                position = matrix.translation.copy()

                position.x = (
                    center.x
                    + (position.x - center.x) * sx
                )

                position.y = (
                    center.y
                    + (position.y - center.y) * sy
                )

                position.z = (
                    ground
                    + (position.z - ground) * sz
                )

                for row in range(3):

                    matrix[0][row] *= sx
                    matrix[1][row] *= sy
                    matrix[2][row] *= sz

                matrix.translation = position

                obj.matrix_world = matrix

            bpy.context.view_layer.update()

            after = cls.bounds(seat)

            height_error = abs(
                after["max"][2] - new_top
            )

            if height_error > cls.TOLERANCE:

                raise RuntimeError(
                    "Seat height adaptation failed"
                )

            if (
                after["size"][0]
                < required_width - cls.TOLERANCE
                or after["size"][1]
                < required_depth - cls.TOLERANCE
            ):

                raise RuntimeError(
                    "Seat dimension adaptation failed"
                )

            return {
                "profile_version": cls.PROFILE_VERSION,
                "seat": seat_name,
                "actor": contact["actor"],
                "components_updated": len(objects),
                "component_names": [
                    obj.name for obj in objects
                ],
                "original_width": width,
                "original_depth": depth,
                "adapted_width": after["size"][0],
                "adapted_depth": after["size"][1],
                "original_seat_height": old_top,
                "adapted_seat_height": after["max"][2],
                "width_scale": sx,
                "depth_scale": sy,
                "vertical_scale": sz,
                "height_error": height_error,
                "failed": 0
            }

        except Exception:

            for obj in objects:

                obj.matrix_world = original[obj.name]

            bpy.context.view_layer.update()

            raise
