import math
import os

from natural_shoulder_motion_engine import (
    NaturalShoulderMotionEngine
)


class ShoulderTorsoCoordinationEngine:

    COUNTERBALANCE = {
        "idle": 0.15,
        "listener": 0.25,
        "speaker": 0.35
    }

    MAX_CORRECTION = math.radians(2.5)

    @classmethod
    def evaluate(
        cls,
        torso_rotation,
        shoulder_rotation,
        shoulder_offset,
        role="idle",
        side="Right",
        gesture_activity=0.0,
        strength=1.0
    ):

        if role not in cls.COUNTERBALANCE:
            raise ValueError("Invalid role")

        if side not in ("Left", "Right"):
            raise ValueError("Invalid shoulder side")

        for rotation in (
            torso_rotation,
            shoulder_rotation,
            shoulder_offset
        ):

            if len(rotation) != 3:
                raise ValueError("Invalid rotation")

            if not all(math.isfinite(v) for v in rotation):
                raise ValueError("Non-finite rotation")

        if not all(
            math.isfinite(v)
            for v in (gesture_activity, strength)
        ):
            raise ValueError("Invalid coordination strength")

        activity = max(0.0, min(1.0, gesture_activity))

        strength = max(0.0, min(1.0, strength))

        refined = (
            os.getenv(
                "TOONFORGE_REFINED_SHOULDERS", "0"
            ) == "1"
        )

        clearance = 1.0 - activity

        if refined:

            clearance = clearance ** 2 * (
                3.0 - 2.0 * clearance
            )

        motion_gain = 0.75 if refined else 1.0
        counter_gain = 0.80 if refined else 1.0

        weight = (
            cls.COUNTERBALANCE[role]
            * strength
            * clearance
            * counter_gain
        )

        correction = tuple(
            max(
                -cls.MAX_CORRECTION,
                min(cls.MAX_CORRECTION, -value * weight)
            )
            for value in torso_rotation
        )

        offset = tuple(
            value * strength * clearance * motion_gain + adjustment
            for value, adjustment in zip(
                shoulder_offset,
                correction
            )
        )

        rotation = NaturalShoulderMotionEngine.combine(
            shoulder_rotation,
            offset
        )

        return {
            "side": side,
            "role": role,
            "rotation": rotation,
            "correction": correction,
            "coordination_weight": weight,
            "torso_rotation": tuple(torso_rotation)
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_roles": 3,
            "bilateral_coordination": True,
            "gesture_protection": True,
            "torso_preservation": True,
            "bounded_counterbalance": True,
            "external_api_required": False
        }
