import math


class NaturalFacialExpressionProfileEngine:

    NEUTRAL = (1.0, 0.0, 0.0, 0.0, 0.0)

    # Eye intensity, brow rotation, brow lift, asymmetry.
    PROFILES = {
        "friendly":    (0.90, 0.85, 1.10, 0.08),
        "energetic":   (1.15, 1.15, 1.20, 0.12),
        "confident":   (0.80, 0.90, 0.85, 0.18),
        "intelligent": (0.85, 0.80, 0.95, 0.15),
        "calm":        (0.65, 0.65, 0.70, 0.04),
        "strict":      (0.85, 1.15, 0.75, 0.05),
        "adventurous": (1.10, 1.05, 1.15, 0.15),
    }

    LIMITS = (
        (0.65, 1.30),
        (-30.0, 30.0),
        (-30.0, 30.0),
        (-0.09, 0.10),
        (-0.09, 0.10),
    )

    @staticmethod
    def clamp(value, lower, upper):

        return max(lower, min(upper, value))

    @classmethod
    def evaluate(cls, personality, config, strength=1.0):

        if personality not in cls.PROFILES:

            raise ValueError(
                f"Unknown facial personality: {personality}"
            )

        if len(config) != 5:

            raise ValueError("Invalid facial configuration")

        if not all(math.isfinite(v) for v in config):

            raise ValueError("Non-finite facial configuration")

        if not math.isfinite(strength):

            raise ValueError("Invalid facial strength")

        strength = cls.clamp(strength, 0.0, 1.0)

        if strength == 0.0 or tuple(config) == cls.NEUTRAL:

            return cls.NEUTRAL

        eye_gain, rotation_gain, lift_gain, asymmetry = (
            cls.PROFILES[personality]
        )

        eye, left_rotation, right_rotation, left_lift, right_lift = config

        target = (
            1.0 + (eye - 1.0) * eye_gain,

            left_rotation * rotation_gain
            * (1.0 + asymmetry),

            right_rotation * rotation_gain
            * (1.0 - asymmetry),

            left_lift * lift_gain
            * (1.0 + asymmetry),

            right_lift * lift_gain
            * (1.0 - asymmetry),
        )

        bounded = tuple(
            cls.clamp(value, lower, upper)
            for value, (lower, upper)
            in zip(target, cls.LIMITS)
        )

        return tuple(
            base + (value - base) * strength
            for base, value in zip(cls.NEUTRAL, bounded)
        )
