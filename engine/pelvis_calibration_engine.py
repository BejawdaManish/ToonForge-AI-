import bpy
import math

from mathutils import Vector
from body_language_engine import BodyLanguageEngine


class PelvisCalibrationEngine:

    def __init__(self, rig, actor):

        self.rig = rig
        self.actor = actor
        self.root = rig["root"]
        self.pelvis = rig["pelvis"]

    def measure(self):

        bpy.context.view_layer.update()

        inverse = self.root.matrix_world.inverted()

        groups = {
            "body": [],
            "pelvis": [],
            "left_leg": [],
            "right_leg": []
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

            if region == "pelvis":
                groups["pelvis"].extend(points)

            if region == "lower_body":

                if name.startswith("Left_"):
                    groups["left_leg"].extend(points)

                elif name.startswith("Right_"):
                    groups["right_leg"].extend(points)

        for name, points in groups.items():

            if not points:
                raise RuntimeError(
                    f"Missing geometry: {name}"
                )

            if not all(
                math.isfinite(value)
                for point in points
                for value in point
            ):
                raise RuntimeError(
                    f"Invalid geometry: {name}"
                )

        def bounds(points):

            return (
                Vector(tuple(
                    min(p[i] for p in points)
                    for i in range(3)
                )),
                Vector(tuple(
                    max(p[i] for p in points)
                    for i in range(3)
                ))
            )

        body_min, body_max = bounds(groups["body"])

        waist_min, waist_max = bounds(groups["pelvis"])

        left_min, left_max = bounds(groups["left_leg"])

        right_min, right_max = bounds(groups["right_leg"])

        height = body_max.z - body_min.z

        waist_width = waist_max.x - waist_min.x
        waist_depth = waist_max.y - waist_min.y
        waist_height = waist_max.z - waist_min.z

        left_center = (left_min + left_max) * 0.5
        right_center = (right_min + right_max) * 0.5

        stance_width = abs(
            right_center.x - left_center.x
        )

        dimensions = (
            height,
            waist_width,
            waist_depth,
            waist_height,
            stance_width
        )

        if not all(
            math.isfinite(v) and v > 0.0001
            for v in dimensions
        ):
            raise RuntimeError(
                "Invalid pelvis proportions"
            )

        lateral_limit = min(
            height * 0.008,
            waist_width * 0.04,
            stance_width * 0.04
        )

        forward_limit = min(
            height * 0.003,
            waist_depth * 0.04
        )

        vertical_limit = min(
            height * 0.002,
            waist_height * 0.04
        )

        return {
            "body_height": height,
            "waist_width": waist_width,
            "waist_depth": waist_depth,
            "waist_height": waist_height,
            "stance_width": stance_width,
            "pelvis_position": tuple(
                inverse @ self.pelvis.matrix_world.translation
            ),
            "left_leg_top": left_max.z,
            "right_leg_top": right_max.z,
            "location_limits": (
                lateral_limit,
                forward_limit,
                vertical_limit
            ),
            "rotation_limits": (
                math.radians(1.0),
                math.radians(2.0),
                math.radians(1.5)
            )
        }

    def statistics(self):

        return {
            "adaptive_geometry": True,
            "root_relative_measurement": True,
            "non_destructive_calibration": True,
            "character_specific_limits": True
        }