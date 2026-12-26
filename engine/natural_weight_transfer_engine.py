import math

from dynamic_standing_profile_engine import (
    DynamicStandingProfileEngine
)


class NaturalWeightTransferEngine:

    MAXIMUM_BIAS = 0.5
    RESPONSE_SPEED = 3.0

    def __init__(self, personality, phase_offset=0.0):

        if personality not in DynamicStandingProfileEngine.PROFILES:
            raise ValueError("Unknown personality")

        if not math.isfinite(phase_offset):
            raise ValueError("Invalid phase offset")

        self.personality = personality
        self.initial_phase = phase_offset % 1.0

        self.reset()

    @staticmethod
    def smooth(value):

        p = max(0.0, min(1.0, value))

        return max(
            0.0,
            min(
                1.0,
                p ** 3 * (p * (6 * p - 15) + 10)
            )
        )

    @classmethod
    def transfer_curve(cls, phase):

        phase %= 1.0

        if phase < 0.20:

            return -1.0, "left_hold"

        if phase < 0.50:

            progress = (phase - 0.20) / 0.30

            return (
                -1.0 + 2.0 * cls.smooth(progress),
                "transfer_right"
            )

        if phase < 0.70:

            return 1.0, "right_hold"

        progress = (phase - 0.70) / 0.30

        return (
            1.0 - 2.0 * cls.smooth(progress),
            "transfer_left"
        )

    def evaluate(
        self,
        dt,
        role="idle",
        strength=1.0,
        emotion_multiplier=1.0
    ):

        if not all(
            math.isfinite(v)
            for v in (dt, strength, emotion_multiplier)
        ):
            raise ValueError("Invalid weight transfer input")

        if dt <= 0:
            raise ValueError("Invalid time step")

        if not 0.5 <= emotion_multiplier <= 1.5:
            raise ValueError("Invalid emotional multiplier")

        profile = DynamicStandingProfileEngine.evaluate(
            self.personality,
            role=role,
            strength=strength
        )

        self.phase = (
            self.phase
            + dt / profile["transfer_period"]
        ) % 1.0

        curve, stage = self.transfer_curve(
            self.phase
        )

        target_amplitude = min(
            self.MAXIMUM_BIAS,
            self.MAXIMUM_BIAS
            * profile["transfer_intensity"]
            * emotion_multiplier
        )

        alpha = 1.0 - math.exp(
            -self.RESPONSE_SPEED * dt
        )

        self.amplitude += (
            target_amplitude - self.amplitude
        ) * alpha

        bias = curve * self.amplitude

        return {
            "personality": self.personality,
            "role": role,
            "phase": self.phase,
            "stage": stage,
            "bias": bias,
            "left_weight": 0.5 - bias * 0.5,
            "right_weight": 0.5 + bias * 0.5,
            "amplitude": self.amplitude,
            "target_amplitude": target_amplitude,
            "knee_strength": profile["knee_strength"]
        }

    def reset(self):

        self.phase = self.initial_phase
        self.amplitude = 0.0

    def statistics(self):

        return {
            "personality": self.personality,
            "smooth_weight_transfer": True,
            "resting_intervals": True,
            "continuous_phase": True,
            "role_aware": True,
            "emotion_aware": True,
            "maximum_bias": self.MAXIMUM_BIAS,
            "external_api_required": False
        }
