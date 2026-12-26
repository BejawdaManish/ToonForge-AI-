import math

from dynamic_standing_profile_engine import (
    DynamicStandingProfileEngine
)


class BreathingPostureCoordinationEngine:

    RESPONSE_SPEED = 3.0

    def __init__(self, personality):

        if personality not in DynamicStandingProfileEngine.PROFILES:
            raise ValueError("Unknown personality")

        self.personality = personality

        self.reset()

    def evaluate(
        self,
        dt,
        role="idle",
        bias=0.0,
        strength=1.0
    ):

        if not all(
            math.isfinite(v)
            for v in (dt, bias, strength)
        ):
            raise ValueError("Invalid breathing posture input")

        if dt <= 0:
            raise ValueError("Invalid time step")

        bias = max(-0.5, min(0.5, bias))

        strength = max(0.0, min(1.0, strength))

        profile = DynamicStandingProfileEngine.evaluate(
            self.personality,
            role=role,
            strength=strength
        )

        stability_factor = (
            1.0 - 0.15 * abs(bias) * 2.0 * strength
        )

        target = (
            profile["breathing_intensity"]
            * stability_factor
        )

        alpha = 1.0 - math.exp(
            -self.RESPONSE_SPEED * dt
        )

        self.intensity += (
            target - self.intensity
        ) * alpha

        return {
            "personality": self.personality,
            "role": role,
            "bias": bias,
            "breathing_intensity": self.intensity,
            "target_intensity": target,
            "stability_factor": stability_factor
        }

    def reset(self):

        self.intensity = 1.0

    def statistics(self):

        return {
            "personality": self.personality,
            "smooth_intensity_transitions": True,
            "posture_aware_breathing": True,
            "independent_breathing_cycle": False,
            "direct_geometry_modification": False,
            "external_api_required": False
        }
