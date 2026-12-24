import bpy
import math

from mathutils import Vector


class GroundPenetrationEngine:

    SIDES = ("Left", "Right")

    def __init__(
        self,
        actor,
        ground_engine,
        maximum_correction=0.25,
        tolerance=0.0001
    ):

        self.actor = actor
        self.ground_engine = ground_engine

        self.maximum_correction = float(
            maximum_correction
        )

        self.tolerance = float(tolerance)

        if (
            not math.isfinite(self.maximum_correction)
            or self.maximum_correction <= 0
        ):
            raise ValueError("Invalid correction limit")

        if (
            not math.isfinite(self.tolerance)
            or self.tolerance < 0
        ):
            raise ValueError("Invalid tolerance")

        self.soles = {
            side: actor["objects"][
                f"{side}_Advanced_Sole"
            ]
            for side in self.SIDES
        }

    def evaluate_foot(self, side):

        if side not in self.SIDES:
            raise ValueError("Invalid foot side")

        depsgraph = (
            bpy.context.evaluated_depsgraph_get()
        )

        evaluated = (
            self.soles[side].evaluated_get(depsgraph)
        )

        points = [
            evaluated.matrix_world @ vertex.co
            for vertex in evaluated.data.vertices
        ]

        if not points:
            raise RuntimeError("Empty sole geometry")

        clearances = []

        for point in points:

            result = self.ground_engine.detect(point)

            if result["detected"]:

                clearances.append(
                    result["clearance"]
                )

        if not clearances:

            return {
                "side": side,
                "supported": False,
                "penetrating": False,
                "penetration": None,
                "required_correction": None,
                "correction": (0.0, 0.0, 0.0),
                "correction_limited": False,
                "residual_penetration": None,
                "sample_count": 0
            }

        minimum_clearance = min(clearances)

        penetration = max(
            0.0, -minimum_clearance
        )

        required = penetration

        correction = (
            min(required, self.maximum_correction)
            if required > self.tolerance
            else 0.0
        )

        return {
            "side": side,
            "supported": True,
            "penetrating":
                penetration > self.tolerance,
            "minimum_clearance": minimum_clearance,
            "penetration": penetration,
            "required_correction": required,
            "correction": (
                0.0, 0.0, correction
            ),
            "correction_limited":
                required > self.maximum_correction,
            "residual_penetration":
                max(0.0, penetration - correction),
            "sample_count": len(clearances)
        }

    def evaluate(self):

        bpy.context.view_layer.update()

        feet = {
            side: self.evaluate_foot(side)
            for side in self.SIDES
        }

        penetrating = [
            side
            for side, result in feet.items()
            if result["penetrating"]
        ]

        unsupported = [
            side
            for side, result in feet.items()
            if not result["supported"]
        ]

        return {
            "feet": feet,
            "penetrating_feet": penetrating,
            "unsupported_feet": unsupported,
            "penetrating_count": len(penetrating),
            "maximum_penetration": max(
                (
                    result["penetration"]
                    for result in feet.values()
                    if result["supported"]
                ),
                default=None
            ),
            "maximum_correction": max(
                result["correction"][2]
                for result in feet.values()
            ),
            "correction_required": bool(penetrating)
        }

    def correct_target(self, side, target_matrix):

        result = self.evaluate_foot(side)

        target = target_matrix.copy()

        target.translation += Vector(
            result["correction"]
        )

        return {
            "target": target,
            "ground": result
        }

    def statistics(self):

        return {
            "absolute_ground_reference": True,
            "evaluated_sole_geometry": True,
            "independent_foot_correction": True,
            "bounded_correction": True,
            "residual_penetration_reporting": True,
            "vertical_target_correction": True,
            "direct_mesh_translation": False,
            "inverse_kinematics": False
        }
