import math

from dynamic_standing_profile_engine import (
    DynamicStandingProfileEngine
)


class RelaxedKneePelvisEngine:

    RESPONSE_SPEED = 4.0
    MAXIMUM_BIAS = 0.5

    def __init__(self, personality):

        if personality not in DynamicStandingProfileEngine.PROFILES:
            raise ValueError("Unknown personality")

        self.personality = personality

        self.reset()

    def evaluate(
        self,
        dt,
        bias,
        role="idle",
        strength=1.0
    ):

        if not all(
            math.isfinite(v)
            for v in (dt, bias, strength)
        ):
            raise ValueError("Invalid posture input")

        if dt <= 0:
            raise ValueError("Invalid time step")

        bias = max(
            -self.MAXIMUM_BIAS,
            min(self.MAXIMUM_BIAS, bias)
        )

        profile = DynamicStandingProfileEngine.evaluate(
            self.personality,
            role=role,
            strength=strength
        )

        target_strength = profile["knee_strength"]

        alpha = 1.0 - math.exp(
            -self.RESPONSE_SPEED * dt
        )

        self.knee_strength += (
            target_strength - self.knee_strength
        ) * alpha

        self.current_bias += (
            bias - self.current_bias
        ) * alpha

        left_weight = (
            0.5 - self.current_bias * 0.5
        )

        right_weight = (
            0.5 + self.current_bias * 0.5
        )

        return {
            "personality": self.personality,
            "role": role,
            "target_bias": bias,
            "current_bias": self.current_bias,
            "knee_strength": self.knee_strength,
            "target_knee_strength": target_strength,
            "left_weight": left_weight,
            "right_weight": right_weight,
            "pelvis_bias": self.current_bias
        }

    def reset(self):

        self.current_bias = 0.0
        self.knee_strength = 0.65

    def statistics(self):

        return {
            "personality": self.personality,
            "adaptive_knee_strength": True,
            "smooth_bias_transitions": True,
            "pelvis_target_coordination": True,
            "physical_foot_locking": False,
            "external_api_required": False
        }
