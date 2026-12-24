import math

from personality_standing_engine import (
    resolve_standing_profile
)

from dynamic_balance_engine import (
    DynamicBalanceEngine
)

from adaptive_pelvis_compensation_engine import (
    AdaptivePelvisCompensationEngine
)


BALANCE_PROFILES = {
    "friendly":     (0.060, 0.15, 0.080, 8.0, 0.85),
    "energetic":    (0.075, 0.18, 0.120, 12.0, 1.00),
    "confident":    (0.055, 0.12, 0.070, 7.0, 0.80),
    "intelligent":  (0.065, 0.16, 0.075, 9.0, 0.90),
    "calm":         (0.070, 0.18, 0.060, 5.0, 0.75),
    "strict":       (0.065, 0.12, 0.050, 10.0, 0.90),
    "adventurous":  (0.075, 0.18, 0.110, 11.0, 0.95)
}


def resolve_balance_profile(character):

    standing = resolve_standing_profile(character)

    personality = standing["personality"]

    values = BALANCE_PROFILES[personality]

    return {
        "character": character,
        "personality": personality,
        "safety_margin": values[0],
        "prediction_time": values[1],
        "maximum_offset": values[2],
        "response_speed": values[3],
        "strength": values[4]
    }


class PersonalityBalanceEngine:

    def __init__(self, actor):

        self.actor = actor

        self.profile = resolve_balance_profile(
            actor["character_id"]
        )

        self.balance = DynamicBalanceEngine(
            actor,
            safety_margin=self.profile["safety_margin"],
            prediction_time=self.profile["prediction_time"],
            maximum_correction=self.profile["maximum_offset"]
        )

        self.compensation = (
            AdaptivePelvisCompensationEngine(
                actor,
                maximum_offset=self.profile["maximum_offset"],
                response_speed=self.profile["response_speed"]
            )
        )

    def evaluate(self, dt=1.0 / 30.0):

        return self.balance.evaluate(dt)

    def apply(
        self,
        base_location,
        dt=1.0 / 30.0,
        intensity=1.0
    ):

        if not math.isfinite(intensity):
            raise ValueError("Invalid intensity")

        intensity = max(0.0, min(1.0, intensity))

        balance = self.evaluate(dt)

        result = self.compensation.apply(
            balance,
            base_location,
            dt=dt,
            strength=(
                self.profile["strength"]
                * intensity
            )
        )

        return {
            "profile": dict(self.profile),
            "balance": balance,
            "compensation": result
        }

    def reset(self):

        self.balance.reset()
        self.compensation.reset()

    def statistics(self):

        return {
            **self.profile,
            "personality_balance": True,
            "predictive_balance": True,
            "adaptive_compensation": True
        }
