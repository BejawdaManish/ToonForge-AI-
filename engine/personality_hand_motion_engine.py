import math


class PersonalityHandMotionEngine:

    PROFILES = {
        "energetic": 1.25,
        "adventurous": 1.15,
        "friendly": 1.05,
        "intelligent": 1.00,
        "confident": 0.95,
        "strict": 0.90,
        "calm": 0.75
    }

    @classmethod
    def evaluate(
        cls,
        personality,
        response_speed,
        pose="relaxed",
        strength=1.0
    ):

        if personality not in cls.PROFILES:
            raise ValueError("Invalid personality")

        if pose not in (
            "relaxed", "open", "pointing", "fist"
        ):
            raise ValueError("Invalid pose")

        if not all(
            math.isfinite(v)
            for v in (response_speed, strength)
        ):
            raise ValueError("Invalid hand motion input")

        if response_speed <= 0:
            raise ValueError("Invalid response speed")

        strength = max(0.0, min(1.0, strength))

        if pose in ("pointing", "fist"):
            return response_speed

        multiplier = 1.0 + (
            cls.PROFILES[personality] - 1.0
        ) * strength

        return response_speed * multiplier

    @classmethod
    def statistics(cls):

        return {
            "supported_personalities": len(cls.PROFILES),
            "adaptive_response_speed": True,
            "protected_explicit_gestures": True,
            "neutral_strength_support": True
        }
