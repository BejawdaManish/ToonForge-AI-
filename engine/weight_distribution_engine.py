import bpy
import math

from center_of_mass_engine import CenterOfMassEngine
from foot_support_engine import FootSupportEngine


class WeightDistributionEngine:

    def __init__(self, actor):

        self.actor = actor

        self.center_engine = CenterOfMassEngine(actor)
        self.support_engine = FootSupportEngine(actor)

        self.soles = self.support_engine.soles

    @staticmethod
    def clamp(value, minimum, maximum):

        return max(minimum, min(maximum, value))

    @staticmethod
    def estimate(projection, left, right):

        values = (*projection, *left, *right)

        if not all(math.isfinite(v) for v in values):
            raise ValueError("Invalid weight distribution input")

        dx = right[0] - left[0]
        dy = right[1] - left[1]

        distance_squared = dx * dx + dy * dy

        if distance_squared < 1e-10:
            raise RuntimeError("Degenerate foot separation")

        px = projection[0] - left[0]
        py = projection[1] - left[1]

        raw_right = (
            px * dx + py * dy
        ) / distance_squared

        right_weight = max(0.0, min(1.0, raw_right))
        left_weight = 1.0 - right_weight

        return {
            "left_weight": left_weight,
            "right_weight": right_weight,
            "bias": right_weight - left_weight,
            "raw_right_weight": raw_right,
            "clamped": raw_right < 0.0 or raw_right > 1.0
        }

    def foot_center(self, side, depsgraph):

        obj = self.soles[side]

        evaluated = obj.evaluated_get(depsgraph)

        points = [
            evaluated.matrix_world @ vertex.co
            for vertex in evaluated.data.vertices
        ]

        if not points:
            raise RuntimeError("Empty foot geometry")

        minimum_z = min(p.z for p in points)

        contact_points = [
            p for p in points
            if p.z <= minimum_z + 0.015
        ]

        return (
            sum(p.x for p in contact_points) / len(contact_points),
            sum(p.y for p in contact_points) / len(contact_points)
        )

    def evaluate(self):

        bpy.context.view_layer.update()

        mass = self.center_engine.evaluate()

        projection = mass["ground_projection"]

        support = self.support_engine.evaluate(
            projection
        )

        depsgraph = bpy.context.evaluated_depsgraph_get()

        left = self.foot_center("Left", depsgraph)
        right = self.foot_center("Right", depsgraph)

        result = self.estimate(
            projection,
            left,
            right
        )

        contacts = support["contact_feet"]

        if contacts == ["Left"]:

            result["left_weight"] = 1.0
            result["right_weight"] = 0.0

        elif contacts == ["Right"]:

            result["left_weight"] = 0.0
            result["right_weight"] = 1.0

        result["bias"] = (
            result["right_weight"]
            - result["left_weight"]
        )

        return {
            **result,
            "character": self.actor["character_id"],
            "projection": projection,
            "left_foot_center": left,
            "right_foot_center": right,
            "contact_feet": contacts,
            "contact_count": len(contacts),
            "balance_margin": support["balance_margin"],
            "stable": support["stable"],
            "total_weight": (
                result["left_weight"]
                + result["right_weight"]
            )
        }

    def statistics(self):

        return {
            "geometry_based": True,
            "center_of_mass": True,
            "foot_support": True,
            "single_foot_support": True,
            "normalized_distribution": True,
            "physical_force_simulation": False
        }
