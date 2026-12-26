import math


class NaturalFingerCurvatureEngine:

    PROFILES = {
        "Index":  (0.90, 1.05, 0.85),
        "Middle": (0.95, 1.10, 0.90),
        "Ring":   (1.05, 1.12, 0.95),
        "Pinky":  (1.12, 1.15, 1.05),
        "Thumb":  (0.95, 1.05)
    }

    LIMITS = {
        "Index":  (75.0, 75.0, 50.0),
        "Middle": (75.0, 75.0, 50.0),
        "Ring":   (75.0, 75.0, 50.0),
        "Pinky":  (75.0, 75.0, 50.0),
        "Thumb":  (35.0, 45.0)
    }

    @classmethod
    def evaluate(
        cls,
        finger,
        joint,
        angle,
        pose="relaxed",
        strength=1.0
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
            raise ValueError("Invalid finger pose")

        if not all(
            math.isfinite(v)
            for v in (angle, strength)
        ):
            raise ValueError("Invalid curvature input")

        if angle < 0.0 or angle > 75.0:
            raise ValueError("Invalid finger angle")

        strength = max(0.0, min(1.0, strength))

        # Preserve intentional hand shapes.
        if pose in ("pointing", "fist"):
            return angle

        if strength == 0.0 or angle == 0.0:
            return angle

        multiplier = cls.PROFILES[finger][joint]

        target = angle * multiplier

        limit = cls.LIMITS[finger][joint]

        # Do not introduce abrupt changes to legacy poses.
        target = min(max(limit, angle), target)

        result = angle + (
            target - angle
        ) * strength

        return max(0.0, min(75.0, result))

    @classmethod
    def statistics(cls):

        return {
            "supported_fingers": len(cls.PROFILES),
            "supported_joints": sum(
                len(v) for v in cls.PROFILES.values()
            ),
            "independent_joint_curvature": True,
            "pointing_protected": True,
            "fist_protected": True,
            "zero_strength_compatible": True
        }
