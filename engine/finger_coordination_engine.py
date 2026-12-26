import math


class FingerCoordinationEngine:

    DELAYS = {
        "Thumb": 0.00,
        "Index": 0.02,
        "Middle": 0.04,
        "Ring": 0.06,
        "Pinky": 0.08
    }

    @staticmethod
    def smooth(value):

        p = max(0.0, min(1.0, value))

        result = p ** 3 * (p * (6 * p - 15) + 10)

        return max(0.0, min(1.0, result))

    @classmethod
    def evaluate(
        cls,
        finger,
        progress,
        strength=1.0,
        pose="relaxed"
    ):

        if finger not in cls.DELAYS:
            raise ValueError("Unsupported finger")

        if pose not in (
            "open", "relaxed", "pointing", "fist"
        ):
            raise ValueError("Unsupported pose")

        if not all(
            math.isfinite(v)
            for v in (progress, strength)
        ):
            raise ValueError("Invalid finger input")

        progress = max(0.0, min(1.0, progress))
        strength = max(0.0, min(1.0, strength))

        delay = cls.DELAYS[finger]

        if pose in ("pointing", "fist"):
            delay *= 0.25

        attack = cls.smooth(
            (progress - delay) / 0.25
        )

        release = cls.smooth(
            (1.0 - progress) / (0.30 + delay)
        )

        return strength * attack * release

    @classmethod
    def statistics(cls):

        return {
            "supported_fingers": 5,
            "supported_poses": 4,
            "staggered_activation": True,
            "smooth_curling": True,
            "smooth_release": True
        }
