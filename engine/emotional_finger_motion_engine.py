import math


class EmotionalFingerMotionEngine:

    PROFILES = {
        "Index":  (0.80, 0.90, 0.85),
        "Middle": (0.95, 1.00, 0.90),
        "Ring":   (1.10, 1.15, 1.05),
        "Pinky":  (1.20, 1.25, 1.15),
        "Thumb":  (0.70, 0.80)
    }

    @classmethod
    def evaluate(
        cls,
        finger,
        joint,
        angle,
        hand_openness=1.0,
        strength=1.0,
        pose="relaxed"
    ):

        if finger not in cls.PROFILES:
            raise ValueError("Invalid finger")

        if not isinstance(joint, int) or isinstance(joint, bool):
            raise ValueError("Invalid joint")

        if not 0 <= joint < len(cls.PROFILES[finger]):
            raise ValueError("Invalid joint index")

        if pose not in (
            "relaxed", "open", "pointing", "fist"
        ):
            raise ValueError("Invalid pose")

        if not all(
            math.isfinite(v)
            for v in (
                angle, hand_openness, strength
            )
        ):
            raise ValueError("Invalid emotional finger input")

        if not 0.0 <= angle <= 75.0:
            raise ValueError("Invalid finger angle")

        if not 0.5 <= hand_openness <= 1.5:
            raise ValueError("Invalid hand openness")

        strength = max(0.0, min(1.0, strength))

        if (
            pose in ("pointing", "fist")
            or strength == 0.0
            or hand_openness == 1.0
        ):
            return angle

        sensitivity = cls.PROFILES[finger][joint]

        emotional_delta = (
            (1.0 - hand_openness)
            * strength
            * sensitivity
        )

        result = angle * (1.0 + emotional_delta)

        return max(0.0, min(75.0, result))

    @classmethod
    def statistics(cls):

        return {
            "supported_fingers": 5,
            "supported_joints": 14,
            "individual_emotional_sensitivity": True,
            "neutral_compatibility": True,
            "explicit_gesture_protection": True
        }
