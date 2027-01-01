import math


class ConversationalFacialReactionEngine:

    PERSONALITIES = {
        "friendly":    1.00,
        "energetic":   1.20,
        "confident":   0.80,
        "intelligent": 0.95,
        "calm":        0.55,
        "strict":      0.70,
        "adventurous": 1.10,
    }

    # Eye opening, left brow, right brow, brow lift.
    REACTIONS = {
        "neutral":   (0.015, -0.5, 0.5, 0.002),
        "happy":     (-0.035, -2.0, 2.0, 0.008),
        "confused":  (0.040, -3.5, -1.0, 0.009),
        "surprised": (0.090, 0.0, 0.0, 0.014),
        "sad":       (-0.040, -2.0, 2.0, 0.006),
        "angry":     (-0.045, 2.5, -2.5, -0.006),
        "talking":   (0.020, -0.8, 0.8, 0.003),
    }

    @staticmethod
    def smoothstep(value):

        value = max(0.0, min(1.0, value))

        return value * value * (3.0 - 2.0 * value)

    @classmethod
    def evaluate(
        cls,
        config,
        personality,
        role,
        emotion,
        elapsed,
        weight=1.0,
        blink=1.0
    ):

        if personality not in cls.PERSONALITIES:
            raise ValueError("Unknown personality")

        if role not in ("speaker", "listener", "idle"):
            raise ValueError("Invalid facial role")

        if len(config) != 5:
            raise ValueError("Invalid facial configuration")

        if not all(
            math.isfinite(v)
            for v in (*config, elapsed, weight, blink)
        ):
            raise ValueError("Invalid reaction input")

        if elapsed < 0:
            raise ValueError("Invalid reaction time")

        weight = max(0.0, min(1.0, weight))

        if role == "idle" or weight == 0.0 or blink <= 0.8:
            return tuple(config)

        if role == "speaker" and emotion == "neutral":
            emotion = "talking"

        eye, left, right, lift = cls.REACTIONS.get(
            emotion,
            cls.REACTIONS["neutral"]
        )

        onset = cls.smoothstep(elapsed / 0.25)

        if role == "speaker":

            envelope = onset * (
                0.65 + 0.35 * math.sin(3.2 * elapsed)
            )

        else:

            envelope = onset * math.exp(
                -0.40 * elapsed
            )

        blink_gate = cls.smoothstep(
            (blink - 0.8) / 0.2
        )

        gain = (
            cls.PERSONALITIES[personality]
            * weight
            * envelope
            * blink_gate
        )

        offsets = (
            eye,
            left,
            right,
            lift,
            lift
        )

        limits = (
            (0.65, 1.30),
            (-30.0, 30.0),
            (-30.0, 30.0),
            (-0.09, 0.10),
            (-0.09, 0.10)
        )

        return tuple(
            max(
                min(low, base),
                min(max(high, base), base + offset * gain)
            )
            for base, offset, (low, high)
            in zip(config, offsets, limits)
        )
