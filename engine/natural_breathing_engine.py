import math


class NaturalBreathingEngine:

    DEFAULT_PERIOD = 4.5
    INHALE_RATIO = 0.40
    MINIMUM_RATE = 6.0
    MAXIMUM_RATE = 30.0
    RESPONSE_SPEED = 3.0

    def __init__(
        self,
        motion_speed=1.0,
        phase_offset=0.0
    ):

        if not all(
            math.isfinite(v)
            for v in (motion_speed, phase_offset)
        ):
            raise ValueError("Invalid breathing settings")

        if motion_speed <= 0:
            raise ValueError("Invalid breathing speed")

        self.motion_speed = motion_speed
        self.phase_offset = phase_offset

        self.reset()

    @staticmethod
    def smoothstep(value):

        value = max(0.0, min(1.0, value))

        return value ** 3 * (
            value * (6.0 * value - 15.0) + 10.0
        )

    @classmethod
    def sample(cls, phase):

        if not math.isfinite(phase):
            raise ValueError("Invalid breathing phase")

        phase %= 1.0

        if phase < cls.INHALE_RATIO:

            progress = phase / cls.INHALE_RATIO

            expansion = cls.smoothstep(progress)

            state = "inhale"

        else:

            progress = (
                (phase - cls.INHALE_RATIO)
                / (1.0 - cls.INHALE_RATIO)
            )

            expansion = (
                1.0 - cls.smoothstep(progress)
            )

            state = "exhale"

        return {
            "phase": phase,
            "state": state,
            "progress": progress,
            "expansion": expansion,
            "breathing": 2.0 * expansion - 1.0
        }

    def reset(self):

        self.phase = (
            self.phase_offset / (2.0 * math.pi)
        ) % 1.0

        self.rate = self.default_rate()

    def default_rate(self):

        return max(
            self.MINIMUM_RATE,
            min(
                self.MAXIMUM_RATE,
                60.0 / self.DEFAULT_PERIOD
                * self.motion_speed
            )
        )

    def evaluate(
        self,
        dt,
        rate_multiplier=1.0
    ):

        if not all(
            math.isfinite(v)
            for v in (dt, rate_multiplier)
        ):
            raise ValueError("Invalid breathing input")

        if dt <= 0 or rate_multiplier <= 0:
            raise ValueError("Invalid breathing timing")

        target_rate = max(
            self.MINIMUM_RATE,
            min(
                self.MAXIMUM_RATE,
                self.default_rate() * rate_multiplier
            )
        )

        previous_rate = self.rate

        decay = math.exp(
            -self.RESPONSE_SPEED * dt
        )

        self.rate = (
            target_rate
            + (previous_rate - target_rate) * decay
        )

        integrated_rate = (
            target_rate * dt
            + (previous_rate - target_rate)
            * (-math.expm1(-self.RESPONSE_SPEED * dt))
            / self.RESPONSE_SPEED
        )

        self.phase = (
            self.phase + integrated_rate / 60.0
        ) % 1.0

        result = self.sample(self.phase)

        period = 60.0 / self.rate

        return {
            **result,
            "breaths_per_minute": self.rate,
            "target_rate": target_rate,
            "period": period,
            "inhale_duration": (
                period * self.INHALE_RATIO
            ),
            "exhale_duration": (
                period * (1.0 - self.INHALE_RATIO)
            )
        }

    def statistics(self):

        return {
            "natural_breathing": True,
            "asymmetric_cycle": True,
            "smooth_rate_transitions": True,
            "continuous_phase": True,
            "inhale_ratio": self.INHALE_RATIO,
            "exhale_ratio": 1.0 - self.INHALE_RATIO,
            "minimum_rate": self.MINIMUM_RATE,
            "maximum_rate": self.MAXIMUM_RATE
        }
