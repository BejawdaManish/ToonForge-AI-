import math
import bpy

from environment_aware_grounding_engine import (
    EnvironmentAwareGroundingEngine
)


class FurnitureSeatingCompatibilityEngine:

    PROFILE_VERSION = 1

    WIDTH_MARGIN = .05
    MINIMUM_HEIGHT_RATIO = .65
    MAXIMUM_HEIGHT_RATIO = 1.25

    @staticmethod
    def require(collection, suffix):

        matches = [
            obj for obj in collection.all_objects
            if obj.name.endswith(suffix)
        ]

        if len(matches) != 1:
            raise RuntimeError(
                f"Missing or ambiguous object: {suffix}"
            )

        return matches[0]

    @classmethod
    def measure_actor(cls, collection):

        bpy.context.view_layer.update()

        depsgraph = (
            bpy.context.evaluated_depsgraph_get()
        )

        def position(suffix):

            obj = cls.require(collection, suffix)

            return obj.evaluated_get(
                depsgraph
            ).matrix_world.translation.copy()

        waist = cls.require(
            collection, "Body_Waist"
        )

        left = position("Left_Hip_Controller")
        right = position("Right_Hip_Controller")

        legs = {}

        for side in ("Left", "Right"):

            hip = position(
                f"{side}_Hip_Controller"
            )

            knee = position(
                f"{side}_Knee_Controller"
            )

            ankle = position(
                f"{side}_Ankle_Controller"
            )

            sole = cls.require(
                collection,
                f"{side}_Advanced_Sole"
            ).evaluated_get(depsgraph)

            sole_z = min(
                (sole.matrix_world @ vertex.co).z
                for vertex in sole.data.vertices
            )

            legs[side] = {
                "thigh_length": (hip - knee).length,
                "shin_length": (knee - ankle).length,
                "ankle_to_sole": ankle.z - sole_z,
                "standing_hip_height": hip.z - sole_z
            }

        preferred_height = sum(
            leg["shin_length"] + leg["ankle_to_sole"]
            for leg in legs.values()
        ) / 2.0

        return {
            "actor": collection.name,
            "hip_width": (left - right).length,
            "waist_width": float(waist.dimensions.x),
            "waist_depth": float(waist.dimensions.y),
            "preferred_seat_height": preferred_height,
            "legs": legs
        }

    @classmethod
    def evaluate(
        cls,
        proportions,
        target,
        ground_height
    ):

        if "sit" not in target["actions"]:

            raise ValueError(
                "Target is not a seating surface"
            )

        if not math.isfinite(ground_height):

            raise ValueError("Invalid ground height")

        seat_height = (
            target["height"] - ground_height
        )

        required_width = (
            proportions["waist_width"]
            + cls.WIDTH_MARGIN * 2
        )

        required_depth = (
            proportions["waist_depth"]
        )

        preferred = proportions[
            "preferred_seat_height"
        ]

        height_ratio = seat_height / preferred

        width_ok = target["width"] >= required_width

        depth_ok = target["depth"] >= required_depth

        height_ok = (
            cls.MINIMUM_HEIGHT_RATIO
            <= height_ratio
            <= cls.MAXIMUM_HEIGHT_RATIO
        )

        reasons = []

        if not width_ok:
            reasons.append("insufficient_width")

        if not depth_ok:
            reasons.append("insufficient_depth")

        if not height_ok:
            reasons.append("incompatible_height")

        return {
            "profile_version": cls.PROFILE_VERSION,
            "actor": proportions["actor"],
            "target": target["target"],
            "compatible": not reasons,
            "seat_width": target["width"],
            "seat_depth": target["depth"],
            "seat_height": seat_height,
            "required_width": required_width,
            "required_depth": required_depth,
            "preferred_seat_height": preferred,
            "height_ratio": height_ratio,
            "width_compatible": width_ok,
            "depth_compatible": depth_ok,
            "height_compatible": height_ok,
            "minimum_width_scale": max(
                1.0,
                required_width / target["width"]
            ),
            "minimum_depth_scale": max(
                1.0,
                required_depth / target["depth"]
            ),
            "reasons": reasons
        }

    @classmethod
    def find_compatible(
        cls,
        proportions,
        targets,
        ground_height
    ):

        reports = [
            cls.evaluate(
                proportions,
                target,
                ground_height
            )
            for target in targets
            if "sit" in target["actions"]
        ]

        return {
            "actor": proportions["actor"],
            "evaluated": len(reports),
            "compatible": [
                report for report in reports
                if report["compatible"]
            ],
            "incompatible": [
                report for report in reports
                if not report["compatible"]
            ]
        }
