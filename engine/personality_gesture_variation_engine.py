import math


class PersonalityGestureVariationEngine:

    # Amplitude, speed, wrist expression, finger expression.
    PROFILES = {
        "energetic":    (1.20, 1.20, 1.20, 1.15),
        "calm":         (0.70, 0.80, 0.75, 0.85),
        "confident":    (1.05, 0.95, 0.90, 0.95),
        "friendly":     (1.00, 1.00, 1.10, 1.10),
        "intelligent":  (0.85, 0.90, 0.95, 1.05),
        "strict":       (0.80, 1.05, 0.65, 0.80),
        "adventurous":  (1.15, 1.10, 1.15, 1.10)
    }

    CHANNELS = (
        "amplitude",
        "motion_speed",
        "wrist_expression",
        "finger_expression"
    )

    @classmethod
    def evaluate(cls, personality, strength=1.0):

        if personality not in cls.PROFILES:
            raise ValueError("Unsupported personality")

        if not math.isfinite(strength):
            raise ValueError("Invalid strength")

        strength = max(0.0, min(1.0, strength))

        values = cls.PROFILES[personality]

        return {
            channel: 1.0 + (value - 1.0) * strength
            for channel, value in zip(cls.CHANNELS, values)
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_personalities": len(cls.PROFILES),
            "variation_channels": len(cls.CHANNELS),
            "neutral_strength_support": True,
            "external_api_required": False
        }
