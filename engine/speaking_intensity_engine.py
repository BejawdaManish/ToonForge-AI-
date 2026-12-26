import math


class SpeakingIntensityEngine:

    PROFILES = {
        "friendly":    (0.025, 0.040),
        "energetic":   (0.045, 0.080),
        "confident":   (0.020, 0.035),
        "intelligent": (0.025, 0.040),
        "calm":        (0.010, 0.020),
        "strict":      (0.015, 0.030),
        "adventurous": (0.035, 0.060),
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
        time,
        strength=1.0,
        phase_offset=0.0
    ):

        if personality not in cls.PROFILES:
            raise ValueError("Unknown personality")

        width, opening = pose

        if not all(
            math.isfinite(v)
            for v in (
                width, opening, time,
                strength, phase_offset
            )
        ):
            raise ValueError("Invalid speaking intensity input")

        if time < 0 or width <= 0 or opening <= 0:
            raise ValueError("Invalid speaking pose")

        strength = max(0.0, min(1.0, strength))

        if opening <= 0.10 or strength == 0.0:
            return tuple(pose)

        width_amp, opening_amp = cls.PROFILES[personality]

        t = time + phase_offset

        variation = (
            0.65 * math.sin(4.1 * t)
            + 0.35 * math.sin(7.3 * t + 0.4)
        )

        articulation = cls.smoothstep(
            (opening - 0.10) / 0.35
        )

        width_protection = cls.smoothstep(
            (width - 0.40) / 0.40
        )

        gain = strength * articulation

        result_width = width * (
            1.0 + width_amp * variation
            * gain * width_protection
        )

        result_opening = opening * (
            1.0 + opening_amp * variation * gain
        )

        return (
            max(min(0.40, width), min(max(1.20, width), result_width)),
            max(min(0.045, opening), min(max(1.65, opening), result_opening))
        )
