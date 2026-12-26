import math


class DynamicStandingProfileEngine:

    # Knee strength, weight transfer intensity,
    # transfer period, asymmetry, breathing intensity.

    PROFILES = {
        "friendly":     (0.75, 0.65, 5.5, 0.30, 0.85),
        "energetic":    (0.85, 0.85, 4.0, 0.45, 1.00),
        "confident":    (0.60, 0.50, 6.5, 0.20, 0.75),
        "intelligent":  (0.70, 0.45, 7.0, 0.15, 0.80),
        "calm":         (0.80, 0.40, 8.0, 0.10, 0.90),
        "strict":       (0.50, 0.30, 7.5, 0.05, 0.65),
        "adventurous":  (0.85, 0.80, 4.5, 0.50, 0.95)
    }

    ROLE_WEIGHTS = {
        "idle": 1.00,
        "listener": 0.80,
        "speaker": 0.65
    }

    @classmethod
    def evaluate(
        cls,
        personality,
        role="idle",
        strength=1.0
    ):

        if personality not in cls.PROFILES:
            raise ValueError("Unknown personality")

        if role not in cls.ROLE_WEIGHTS:
            raise ValueError("Invalid standing role")

        if not math.isfinite(strength):
            raise ValueError("Invalid posture strength")

        strength = max(0.0, min(1.0, strength))

        knee, transfer, period, asymmetry, breathing = (
            cls.PROFILES[personality]
        )

        role_weight = cls.ROLE_WEIGHTS[role]

        return {
            "personality": personality,
            "role": role,
            "knee_strength": (
                0.65 + (knee - 0.65) * strength
            ),
            "transfer_intensity": (
                transfer * role_weight * strength
            ),
            "transfer_period": period,
            "asymmetry": asymmetry * strength,
            "breathing_intensity": (
                1.0 + (breathing - 1.0) * strength
            ),
            "role_weight": role_weight
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_personalities": len(cls.PROFILES),
            "supported_roles": len(cls.ROLE_WEIGHTS),
            "adaptive_knee_strength": True,
            "personality_weight_transfer": True,
            "asymmetric_standing": True,
            "breathing_coordination_profile": True,
            "external_api_required": False
        }
