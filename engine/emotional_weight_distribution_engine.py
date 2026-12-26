import math

from emotion_posture_profile_engine import EmotionPostureProfile
from weight_shift_engine import WeightShiftEngine


class EmotionalWeightDistributionEngine:

    @classmethod
    def evaluate(
        cls,
        base_bias,
        emotion="neutral",
        strength=1.0,
        profile=None
    ):

        if isinstance(base_bias, bool):
            raise ValueError("Invalid weight bias")

        if not math.isfinite(base_bias):
            raise ValueError("Invalid weight bias")

        if not -1.0 <= base_bias <= 1.0:
            raise ValueError("Weight bias outside limits")

        if profile is None:

            profile = EmotionPostureProfile.evaluate(
                emotion,
                strength
            )

        multiplier = profile["weight_shift_multiplier"]

        if (
            not math.isfinite(multiplier)
            or not 0.60 <= multiplier <= 1.20
        ):
            raise ValueError("Invalid weight multiplier")

        bias = max(
            -1.0,
            min(1.0, base_bias * multiplier)
        )

        return {
            **WeightShiftEngine.from_bias(bias),
            "base_bias": base_bias,
            "weight_shift_multiplier": multiplier,
            "modified": bias != base_bias
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_emotions": 7,
            "normalized_weight_distribution": True,
            "neutral_compatibility": True,
            "bounded_bias": True,
            "blender_independent": True
        }
