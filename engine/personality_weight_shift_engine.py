import math

from weight_shift_engine import WeightShiftEngine


class PersonalityWeightShiftEngine:

    SETTINGS = {
        "energetic": (0.85, 4.5),
        "adventurous": (0.75, 5.0),
        "friendly": (0.60, 6.0),
        "confident": (0.45, 7.0),
        "intelligent": (0.40, 7.5),
        "strict": (0.30, 8.0),
        "calm": (0.25, 9.0)
    }

    def __init__(self, profile):

        self.profile = profile

        if profile.type not in self.SETTINGS:
            raise ValueError(
                "Unsupported personality"
            )

        self.intensity, self.period = (
            self.SETTINGS[profile.type]
        )

        self.speed = profile.motion_speed

        if not math.isfinite(self.speed):
            raise ValueError("Invalid speed")

        if self.speed <= 0:
            raise ValueError("Invalid speed")

    def evaluate(
        self,
        t,
        strength=1.0,
        phase_offset=0.0
    ):

        if not all(
            math.isfinite(v)
            for v in (t, strength, phase_offset)
        ):
            raise ValueError("Invalid motion input")

        if t < 0:
            raise ValueError("Invalid time")

        strength = max(
            0.0,
            min(1.0, strength)
        )

        if not self.profile.enabled("gestures"):
            strength = 0.0

        phase = (
            2 * math.pi * t
            * self.speed / self.period
            + phase_offset
        )

        bias = (
            math.sin(phase)
            * self.intensity
            * strength
        )

        return WeightShiftEngine.from_bias(bias)

    def statistics(self):

        return {
            "personality": self.profile.type,
            "intensity": self.intensity,
            "base_period": self.period,
            "effective_period":
                self.period / self.speed,
            "motion_speed": self.speed,
            "maximum_lean_degrees":
                WeightShiftEngine.MAX_LEAN
                * self.intensity,
            "maximum_twist_degrees":
                WeightShiftEngine.MAX_TWIST
                * self.intensity,
            "gestures_enabled":
                self.profile.enabled("gestures")
        }
