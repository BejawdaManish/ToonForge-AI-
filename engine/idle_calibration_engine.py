import bpy
import math

from mathutils import Vector
from body_language_engine import BodyLanguageEngine


class IdleCalibrationEngine:

    def __init__(self, rig, actor):

        self.rig = rig
        self.actor = actor
        self.root = rig["root"]

    def measure(self):

        bpy.context.view_layer.update()

        inverse = self.root.matrix_world.inverted()

        groups = {
            "body": [],
            "torso": [],
            "left_arm": [],
            "right_arm": []
        }

        for name, obj in self.actor["objects"].items():

            if obj.type not in {"MESH", "CURVE"}:
                continue

            points = [
                inverse @ obj.matrix_world @ Vector(corner)
                for corner in obj.bound_box
            ]

            groups["body"].extend(points)

            region = BodyLanguageEngine.classify(name)

            if region == "torso":

                groups["torso"].extend(points)

            elif region == "arms":

                if name.startswith("Left_"):

                    groups["left_arm"].extend(points)

                elif name.startswith("Right_"):

                    groups["right_arm"].extend(points)

        # Measure shoulder positions directly from
        # the existing shoulder controllers.

        shoulders = list(self.rig["arms"].values())

        assert len(shoulders) == 2

        shoulder_positions = [
            inverse @ obj.matrix_world.translation
            for obj in shoulders
        ]

        shoulder_width = (
            shoulder_positions[0]
            - shoulder_positions[1]
        ).length

        def dimensions(points):

            if not points:

                raise RuntimeError("Missing geometry")

            if not all(
                math.isfinite(v)
                for point in points
                for v in point
            ):

                raise RuntimeError("Invalid geometry")

            return tuple(
                max(p[i] for p in points)
                - min(p[i] for p in points)
                for i in range(3)
            )

        body = dimensions(groups["body"])
        torso = dimensions(groups["torso"])

        height = body[2]

        torso_width = torso[0]
        torso_depth = torso[1]
        torso_height = torso[2]

        values = (
            height,
            torso_width,
            torso_depth,
            torso_height,
            shoulder_width
        )

        if not all(
            math.isfinite(v) and v > 0.0001
            for v in values
        ):

            raise RuntimeError("Invalid body proportions")

        breathing_limit = min(
            height * 0.0015,
            torso_height * 0.005,
            torso_depth * 0.01
        )

        return {
            "body_height": height,
            "torso_width": torso_width,
            "torso_depth": torso_depth,
            "torso_height": torso_height,
            "shoulder_width": shoulder_width,
            "breathing_limit": breathing_limit,

            "torso_rotation_limits": tuple(
                math.radians(v)
                for v in (0.6, 0.4, 0.3)
            ),

            "shoulder_rotation_limits": tuple(
                math.radians(v)
                for v in (0.4, 0.3, 0.2)
            )
        }

    def statistics(self):

        return {
            "adaptive_geometry": True,
            "root_relative_measurement": True,
            "character_specific_breathing": True,
            "non_destructive_calibration": True
        }