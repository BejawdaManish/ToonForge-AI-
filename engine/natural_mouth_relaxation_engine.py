import math


class NaturalMouthRelaxationEngine:

    PROFILE_VERSION = 1

    REST_POSE = (0.80, 0.10)

    RELAXATION_DURATIONS = {
        "neutral":   0.10,
        "talking":   0.10,
        "happy":     0.12,
        "sad":       0.16,
        "angry":     0.08,
        "confused":  0.14,
        "surprised": 0.12
    }

    PERSONALITIES = {
        "friendly":    1.00,
        "energetic":   0.80,
        "confident":   0.95,
        "intelligent": 1.05,
        "calm":        1.25,
        "strict":      0.85,
        "adventurous": 0.90
    }

    @staticmethod
    def smoothstep(value):

        value = max(0.0, min(1.0, value))

        return value * value * (3.0 - 2.0 * value)

    @classmethod
    def relaxation_duration(
        cls,
        personality,
        emotion="neutral",
        pause_duration=0.30
    ):

        if personality not in cls.PERSONALITIES:
            raise ValueError("Unknown personality")

        if (
            not math.isfinite(pause_duration)
            or pause_duration < 0
        ):
            raise ValueError("Invalid pause duration")

        duration = (
            cls.RELAXATION_DURATIONS.get(
                emotion,
                cls.RELAXATION_DURATIONS["neutral"]
            )
            * cls.PERSONALITIES[personality]
        )

        return min(
            duration,
            pause_duration * 0.50
        )

    @classmethod
    def evaluate(
        cls,
        pose,
        personality,
        emotion="neutral",
        elapsed=0.0,
        pause_duration=0.30,
        speaking=False,
        listener=False,
        enabled=True
    ):

        if len(pose) != 2:
            raise ValueError("Invalid mouth pose")

        width, opening = pose

        if not all(
            math.isfinite(v)
            for v in (
                width,
                opening,
                elapsed,
                pause_duration
            )
        ):
            raise ValueError("Invalid relaxation input")

        if (
            width <= 0
            or opening <= 0
            or elapsed < 0
            or pause_duration < 0
        ):
            raise ValueError("Invalid relaxation dimensions")

        if personality not in cls.PERSONALITIES:
            raise ValueError("Unknown personality")

        if not enabled or speaking:
            return tuple(pose)

        if listener:
            return cls.REST_POSE

        duration = cls.relaxation_duration(
            personality,
            emotion,
            pause_duration
        )

        if duration <= 0 or elapsed >= duration:
            return cls.REST_POSE

        # Never reopen a closed mouth during relaxation.
        if opening <= cls.REST_POSE[1]:
            return tuple(pose)

        if elapsed == 0:
            return tuple(pose)

        progress = cls.smoothstep(
            elapsed / duration
        )

        return tuple(
            start + (end - start) * progress
            for start, end in zip(
                pose,
                cls.REST_POSE
            )
        )
