import math


class ConversationalHandVariationEngine:

    AMPLITUDES = {
        "Index":  (1.5, 1.2, 0.8),
        "Middle": (1.8, 1.4, 1.0),
        "Ring":   (2.0, 1.6, 1.2),
        "Pinky":  (2.2, 1.8, 1.4),
        "Thumb":  (0.8, 0.6)
    }

    PERSONALITIES = {
        "friendly": 1.00,
        "energetic": 1.25,
        "confident": 0.80,
        "intelligent": 0.90,
        "calm": 0.55,
        "strict": 0.65,
        "adventurous": 1.15
    }

    GESTURES = {
        "explaining",
        "conversational",
        "emphatic",
        "apologetic",
        "appreciation",
        "defensive",
        "shrug",
        "open_palms"
    }

    @classmethod
    def evaluate(
        cls,
        finger,
        joint,
        angle,
        gesture,
        progress,
        time,
        strength=1.0,
        personality=None,
        pose="relaxed"
    ):

        if finger not in cls.AMPLITUDES:
            raise ValueError("Invalid finger")

        if not isinstance(joint, int) or isinstance(joint, bool):
            raise ValueError("Invalid joint")

        if not 0 <= joint < len(cls.AMPLITUDES[finger]):
            raise ValueError("Invalid joint index")

        if not all(
            math.isfinite(v)
            for v in (angle, progress, time, strength)
        ):
            raise ValueError("Invalid hand variation input")

        if not 0 <= angle <= 75 or time < 0:
            raise ValueError("Invalid angle or time")

        if personality is not None:
            if personality not in cls.PERSONALITIES:
                raise ValueError("Invalid personality")

        progress = max(0.0, min(1.0, progress))
        strength = max(0.0, min(1.0, strength))

        if (
            gesture not in cls.GESTURES
            or pose in ("pointing", "fist")
            or strength == 0.0
            or progress in (0.0, 1.0)
        ):
            return angle

        envelope = math.sin(math.pi * progress) ** 2

        personality_gain = cls.PERSONALITIES.get(
            personality, 1.0
        )

        finger_phase = (
            list(cls.AMPLITUDES).index(finger) * 0.35
            + joint * 0.20
        )

        variation = (
            0.70 * math.sin(3.2 * time + finger_phase)
            + 0.30 * math.sin(5.1 * time + finger_phase)
        )

        offset = (
            cls.AMPLITUDES[finger][joint]
            * personality_gain
            * envelope
            * strength
            * variation
        )

        return max(0.0, min(75.0, angle + offset))
