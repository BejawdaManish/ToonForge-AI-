import math

from natural_shoulder_motion_engine import (
    NaturalShoulderMotionEngine
)


class PersonalityShoulderMotionEngine:

    # Amplitude, speed, asymmetry.
    PROFILES = {
        "energetic":   (1.30, 1.20, 0.25),
        "calm":        (0.65, 0.75, 0.08),
        "confident":   (1.10, 0.95, 0.15),
        "friendly":    (1.00, 1.00, 0.18),
        "intelligent": (0.85, 0.90, 0.12),
        "strict":      (0.70, 0.85, 0.05),
        "adventurous": (1.20, 1.10, 0.30)
    }

    @classmethod
    def evaluate(
        cls,
        personality,
        t,
        role="idle",
        strength=1.0,
        gesture_activity=0.0,
        side="Right"
    ):

        if personality not in cls.PROFILES:
            raise ValueError("Unknown personality")

        if not all(
            math.isfinite(v)
            for v in (t, strength, gesture_activity)
        ):
            raise ValueError("Invalid shoulder input")

        if t < 0:
            raise ValueError("Invalid shoulder time")

        strength = max(0.0, min(1.0, strength))

        amplitude, speed, asymmetry = (
            cls.PROFILES[personality]
        )

        sign = -1.0 if side == "Left" else 1.0

        side_gain = 1.0 + sign * asymmetry

        offset = NaturalShoulderMotionEngine.evaluate(
            t * speed,
            role=role,
            strength=strength,
            gesture_activity=gesture_activity,
            side=side
        )

        limit = math.radians(4.0)

        rotation = tuple(
            max(
                -limit,
                min(
                    limit,
                    value * amplitude * side_gain
                )
            )
            for value in offset
        )

        return {
            "personality": personality,
            "role": role,
            "side": side,
            "offset": rotation,
            "amplitude": amplitude,
            "speed": speed,
            "asymmetry": asymmetry
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_personalities": len(cls.PROFILES),
            "supported_roles": 3,
            "personality_amplitude": True,
            "personality_speed": True,
            "personality_asymmetry": True,
            "gesture_protection": True,
            "external_api_required": False
        }
