import math


class WeightShiftEngine:

    MAX_LEAN = 2.5
    MAX_TWIST = 1.0

    STYLES = {
        "neutral": 0.0,
        "left": -1.0,
        "right": 1.0
    }

    @staticmethod
    def smooth(value):

        p = max(0.0, min(1.0, value))

        return p ** 3 * (
            p * (6 * p - 15) + 10
        )

    @classmethod
    def evaluate(
        cls,
        t,
        strength=1.0,
        speed=1.0,
        period=6.0
    ):

        if not all(
            math.isfinite(v)
            for v in (t, strength, speed, period)
        ):
            raise ValueError("Non-finite input")

        if t < 0 or speed <= 0 or period <= 0:
            raise ValueError("Invalid motion parameters")

        strength = max(0.0, min(1.0, strength))

        phase = (
            2 * math.pi * t * speed / period
        )

        bias = math.sin(phase) * strength

        return cls.from_bias(bias)

    @classmethod
    def from_bias(cls, bias):

        if not math.isfinite(bias):
            raise ValueError("Invalid bias")

        bias = max(-1.0, min(1.0, bias))

        return {
            "bias": bias,
            "left_weight": (1.0 - bias) / 2.0,
            "right_weight": (1.0 + bias) / 2.0,
            "rotation": (
                0.0,
                math.radians(cls.MAX_LEAN * bias),
                math.radians(-cls.MAX_TWIST * bias)
            )
        }

    @classmethod
    def transition(
        cls,
        outgoing,
        incoming,
        progress
    ):

        if outgoing not in cls.STYLES:
            raise ValueError("Invalid outgoing style")

        if incoming not in cls.STYLES:
            raise ValueError("Invalid incoming style")

        if not math.isfinite(progress):
            raise ValueError("Invalid progress")

        weight = cls.smooth(progress)

        start = cls.STYLES[outgoing]
        end = cls.STYLES[incoming]

        bias = start + (end - start) * weight

        return cls.from_bias(bias)
