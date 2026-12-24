import bpy
import math

from mathutils import Vector


class GroundDetectionEngine:

    def __init__(
        self,
        ground_objects=None,
        ground_height=None
    ):

        self.ground_objects = tuple(
            ground_objects or ()
        )

        self.ground_height = ground_height

        if ground_height is not None:

            if not math.isfinite(ground_height):
                raise ValueError("Invalid ground height")

        for obj in self.ground_objects:

            if obj.type != "MESH":
                raise TypeError(
                    f"Invalid ground mesh: {obj.name}"
                )

        if (
            not self.ground_objects
            and ground_height is None
        ):
            raise ValueError(
                "Ground surface must be specified"
            )

    def detect(
        self,
        position,
        maximum_distance=10.0,
        upward_clearance=1.0
    ):

        position = Vector(position)

        if len(position) != 3:
            raise ValueError("Invalid position")

        if not all(
            math.isfinite(v) for v in position
        ):
            raise ValueError("Non-finite position")

        if (
            not math.isfinite(maximum_distance)
            or maximum_distance <= 0
        ):
            raise ValueError("Invalid detection distance")

        if (
            not math.isfinite(upward_clearance)
            or upward_clearance < 0
        ):
            raise ValueError("Invalid clearance")

        origin = position + Vector((
            0.0, 0.0, upward_clearance
        ))

        direction = Vector((0.0, 0.0, -1.0))

        depsgraph = (
            bpy.context.evaluated_depsgraph_get()
        )

        candidates = []

        for obj in self.ground_objects:

            evaluated = obj.evaluated_get(depsgraph)

            world = evaluated.matrix_world
            inverse = world.inverted()

            local_origin = inverse @ origin

            local_direction = (
                inverse.to_3x3() @ direction
            )

            scale = local_direction.length

            local_direction.normalize()

            hit, location, normal, index = (
                evaluated.ray_cast(
                    local_origin,
                    local_direction,
                    distance=maximum_distance * scale
                )
            )

            if not hit:
                continue

            world_location = world @ location

            world_normal = (
                inverse.to_3x3().transposed()
                @ normal
            ).normalized()

            if world_normal.z <= 0.1:
                continue

            distance = (
                origin - world_location
            ).length

            if distance > maximum_distance:
                continue

            candidates.append({
                "surface": obj.name,
                "location": tuple(world_location),
                "normal": tuple(world_normal),
                "ground_height": float(
                    world_location.z
                ),
                "distance": distance,
                "source": "mesh"
            })

        if (
            not candidates
            and self.ground_height is not None
        ):

            distance = (
                origin.z - self.ground_height
            )

            if 0 <= distance <= maximum_distance:

                candidates.append({
                    "surface": "Reference_Plane",
                    "location": (
                        position.x,
                        position.y,
                        self.ground_height
                    ),
                    "normal": (0.0, 0.0, 1.0),
                    "ground_height":
                        self.ground_height,
                    "distance": distance,
                    "source": "reference_plane"
                })

        if not candidates:

            return {
                "detected": False,
                "ground_height": None,
                "clearance": None,
                "penetration": None
            }

        result = min(
            candidates,
            key=lambda item: item["distance"]
        )

        clearance = (
            position.z - result["ground_height"]
        )

        return {
            **result,
            "detected": True,
            "clearance": clearance,
            "penetration": max(0.0, -clearance)
        }

    def statistics(self):

        return {
            "ground_meshes": len(
                self.ground_objects
            ),
            "reference_plane":
                self.ground_height is not None,
            "world_space_detection": True,
            "surface_normal_detection": True,
            "penetration_detection": True,
            "automatic_foot_correction": False
        }
