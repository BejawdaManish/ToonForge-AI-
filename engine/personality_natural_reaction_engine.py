import math


class PersonalityNaturalReactionEngine:

    # Head strength, body strength, speed, asymmetry.
    PROFILES = {
        "friendly":    (1.00, 1.00, 1.00, 0.15),
        "energetic":   (1.25, 1.20, 1.20, 0.25),
        "confident":   (0.90, 0.85, 0.95, 0.10),
        "intelligent": (0.85, 0.75, 0.90, 0.20),
        "calm":        (0.65, 0.60, 0.75, 0.05),
        "strict":      (0.70, 0.65, 0.85, 0.05),
        "adventurous": (1.15, 1.10, 1.10, 0.30)
    }

    @classmethod
    def evaluate(
        cls,
        personality,
        strength=1.0
    ):

        if personality not in cls.PROFILES:
            raise ValueError("Invalid personality")

        if not math.isfinite(strength):
            raise ValueError("Invalid reaction strength")

        strength = max(0.0, min(1.0, strength))

        head, body, speed, asymmetry = (
            cls.PROFILES[personality]
        )

        return {
            "personality": personality,
            "strength": strength,

            "head_multiplier":
                1.0 + (head - 1.0) * strength,

            "body_multiplier":
                1.0 + (body - 1.0) * strength,

            "speed_multiplier":
                1.0 + (speed - 1.0) * strength,

            "asymmetry":
                asymmetry * strength
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_personalities": len(cls.PROFILES),
            "adaptive_head_reactions": True,
            "adaptive_body_reactions": True,
            "adaptive_response_speed": True,
            "asymmetric_reactions": True,
            "neutral_compatibility": True,
            "external_api_required": False
        }
