import math

import bpy
from mathutils import Vector, Matrix

from production_walking_engine import ProductionWalkingEngine


class HeadingAwareWalkingEngine(ProductionWalkingEngine):

    def __init__(
        self,
        actor,
        speed_factor=0.75,
        ground_height=None
    ):

        super().__init__(
            actor,
            speed_factor=speed_factor,
            ground_height=ground_height
        )

        forward = (
            self.root_rest.to_3x3()
            @ Vector((0.0, -1.0, 0.0))
        )

        if math.hypot(forward.x, forward.y) < 1e-8:
            raise ValueError("Invalid root heading")

        self.heading = math.atan2(
            forward.x,
            -forward.y
        )

        self.heading_rotation = Matrix.Rotation(
            self.heading,
            3,
            "Z"
        )

        self.inverse_heading = (
            self.heading_rotation.inverted()
        )

    def foot_target(self, side, foot, roll):

        position = Vector(foot["position"])

        original = self.ankle_rest[side]

        target = original.copy()

        local_offset = (
            self.inverse_heading
            @ (original.translation - self.center)
        )

        local_position = Vector((
            local_offset.x,
            position.y,
            local_offset.z
        ))

        target.translation = (
            self.center
            + self.heading_rotation @ local_position
        )

        points = self.sole_points[side]

        lowest = min(
            (target @ point).z
            for point in points
        )

        target.translation.z += (
            self.ground_height - lowest
        )

        pitch = Matrix.Rotation(
            roll["pitch_radians"],
            3,
            "X"
        )

        world_pitch = (
            self.heading_rotation
            @ pitch
            @ self.inverse_heading
        ).to_4x4()

        rotated = world_pitch @ target

        rotated.translation = target.translation.copy()

        if roll["pivot"] in ("heel", "toe"):

            minimum_z = min(
                (target @ point).z
                for point in points
            )

            bottom = [
                point for point in points
                if (target @ point).z
                <= minimum_z + 0.015
            ]

            def local_y(point):

                world = target @ point

                return (
                    self.inverse_heading
                    @ (world - self.center)
                ).y

            if roll["pivot"] == "heel":

                pivot = max(bottom, key=local_y)

            else:

                pivot = min(bottom, key=local_y)

            rotated.translation += (
                target @ pivot
                - rotated @ pivot
            )

        lowest = min(
            (rotated @ point).z
            for point in points
        )

        rotated.translation.z += (
            self.ground_height
            + position.z
            - lowest
        )

        return rotated

    def evaluate(self, elapsed):

        data = super().evaluate(elapsed)

        data["root_offset"] = (
            self.heading_rotation
            @ data["root_offset"]
        )

        body = data["body"].copy()

        body["translation"] = tuple(
            self.heading_rotation
            @ Vector(body["translation"])
        )

        data["body"] = body

        data["heading_degrees"] = (
            math.degrees(self.heading) % 360.0
        )

        data["forward"] = tuple(
            self.heading_rotation
            @ Vector((0.0, -1.0, 0.0))
        )

        return data

    def statistics(self):

        return {
            **super().statistics(),
            "heading_degrees":
                math.degrees(self.heading) % 360.0,
            "heading_aware_walking": True,
            "world_space_direction": True,
            "heading_aware_heel_toe": True
        }
