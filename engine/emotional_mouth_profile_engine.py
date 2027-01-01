import math


class EmotionalMouthProfileEngine:

    PROFILE_VERSION = 1

    # Width gain, opening gain.
    PROFILES = {
        "neutral":   (1.00, 1.00),
        "talking":   (1.00, 1.00),
        "happy":     (1.22, 1.10),
        "sad":       (0.90, 0.80),
        "angry":     (1.10, 1.18),
        "confused":  (0.92, 0.90),
        "surprised": (0.84, 1.28)
    }

    PERSONALITIES = {
        "friendly": 0.90,
        "energetic": 1.20,
        "confident": 0.85,
        "intelligent": 0.80,
        "calm": 0.55,
        "strict": 0.65,
        "adventurous": 1.10
    }

    @staticmethod
    def smoothstep(value):

        value = max(0.0, min(1.0, value))

        return value * value * (3.0 - 2.0 * value)

    @classmethod
    def evaluate(
        cls,
        pose,
        personality,
        emotion="neutral",
        strength=1.0,
        speaking=True,
        enabled=True
    ):

        if len(pose) != 2:
            raise ValueError("Invalid mouth pose")

        width, opening = pose

        if not all(
            math.isfinite(value)
            for value in (width, opening, strength)
        ):
            raise ValueError("Invalid mouth input")

        if width <= 0 or opening <= 0:
            raise ValueError("Invalid mouth dimensions")

        if personality not in cls.PERSONALITIES:
            raise ValueError("Unknown personality")

        strength = max(0.0, min(1.0, strength))

        if (
            not enabled
            or not speaking
            or strength == 0.0
            or opening <= 0.10
        ):
            return tuple(pose)

        width_gain, opening_gain = cls.PROFILES.get(
            emotion,
            cls.PROFILES["neutral"]
        )

        articulation = cls.smoothstep(
            (opening - 0.10) / 0.35
        )

        rounded_protection = cls.smoothstep(
            (width - 0.40) / 0.40
        )

        gain = (
            strength
            * cls.PERSONALITIES[personality]
            * articulation
        )

        result_width = width * (
            1.0
            + (width_gain - 1.0)
            * gain
            * rounded_protection
        )

        result_opening = opening * (
            1.0
            + (opening_gain - 1.0)
            * gain
        )

        return (
            max(
                min(0.40, width),
                min(max(1.20, width), result_width)
            ),
            max(
                min(0.045, opening),
                min(max(1.65, opening), result_opening)
            )
        )
