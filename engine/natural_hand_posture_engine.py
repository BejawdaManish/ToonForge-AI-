import math


class NaturalHandPostureEngine:

    PROFILES = {
        "friendly": 1.00,
        "energetic": 0.85,
        "confident": 0.90,
        "intelligent": 1.05,
        "calm": 1.15,
        "strict": 0.95,
        "adventurous": 0.90
    }

    @classmethod
    def evaluate(
        cls,
        personality,
        baseline,
        strength=1.0
    ):

        if personality not in cls.PROFILES:
            raise ValueError("Invalid personality")

        if not math.isfinite(strength):
            raise ValueError("Invalid relaxation strength")

        strength = max(0.0, min(1.0, strength))

        multiplier = 1.0 + (
            cls.PROFILES[personality] - 1.0
        ) * strength

        return {
            finger: tuple(
                max(0.0, min(35.0, angle * multiplier))
                for angle in angles
            )
            for finger, angles in baseline.items()
        }
