import math


class FacialMicroExpressionEngine:

    PROFILES = {
        "friendly":    (0.025, 0.80, 0.0030),
        "energetic":   (0.040, 1.20, 0.0040),
        "confident":   (0.020, 0.60, 0.0020),
        "intelligent": (0.030, 0.90, 0.0035),
        "calm":        (0.015, 0.40, 0.0015),
        "strict":      (0.015, 0.50, 0.0020),
        "adventurous": (0.035, 1.00, 0.0035),
    }

    ROLE_STRENGTH = {
        "speaker": 0.75,
        "listener": 1.0,
        "idle": 0.35,
    }

    EMOTION_STRENGTH = {
        "neutral": 0.65,
        "talking": 0.85,
        "happy": 1.0,
        "angry": 0.55,
        "sad": 0.45,
        "confused": 1.0,
        "surprised": 0.50,
    }

    @classmethod
    def evaluate(
        cls,
        config,
        personality,
        time,
        role="idle",
        emotion="neutral",
        blink=1.0,
        strength=1.0,
        phase_offset=0.0
    ):

        if personality not in cls.PROFILES:
            raise ValueError("Unknown personality")

        if role not in cls.ROLE_STRENGTH:
            raise ValueError("Invalid facial role")

        if len(config) != 5:
            raise ValueError("Invalid facial configuration")

        if not all(
            math.isfinite(v)
            for v in (
                *config, time, blink,
                strength, phase_offset
            )
        ):
            raise ValueError("Invalid micro-expression input")

        if time < 0:
            raise ValueError("Invalid time")

        strength = max(0.0, min(1.0, strength))

        if strength == 0.0 or blink < 0.8:
            return tuple(config)

        eye_amp, brow_amp, lift_amp = (
            cls.PROFILES[personality]
        )

        gain = (
            strength
            * cls.ROLE_STRENGTH[role]
            * cls.EMOTION_STRENGTH.get(emotion, 0.65)
            * max(0.0, min(1.0, (blink - 0.8) / 0.2))
        )

        t = time + phase_offset

        pulse = (
            0.65 * math.sin(1.7 * t)
            + 0.35 * math.sin(3.1 * t + 0.7)
        )

        secondary = (
            0.70 * math.sin(1.3 * t + 0.5)
            + 0.30 * math.sin(2.7 * t)
        )

        eye, left, right, left_lift, right_lift = config

        def bounded(base, offset, low, high):

            return max(
                min(low, base),
                min(max(high, base), base + offset)
            )

        return (
            bounded(eye, eye_amp * pulse * gain, 0.65, 1.30),
            bounded(left, brow_amp * pulse * gain, -30.0, 30.0),
            bounded(right, -brow_amp * secondary * gain, -30.0, 30.0),
            bounded(left_lift, lift_amp * pulse * gain, -0.09, 0.10),
            bounded(right_lift, lift_amp * secondary * gain, -0.09, 0.10),
        )
