import math


class EmotionalEyebrowMotionEngine:

    # Rotation amplitude, lift amplitude, frequency.
    PROFILES = {
        "neutral":   (0.0, 0.000, 0.8),
        "talking":   (1.5, 0.006, 1.2),
        "happy":     (2.0, 0.008, 1.4),
        "angry":     (2.5, 0.005, 1.1),
        "sad":       (1.0, 0.004, 0.6),
        "confused":  (3.0, 0.012, 0.8),
        "surprised": (2.0, 0.010, 1.0),
    }

    PERSONALITIES = {
        "friendly":    0.90,
        "energetic":   1.20,
        "confident":   0.80,
        "intelligent": 0.85,
        "calm":        0.55,
        "strict":      0.75,
        "adventurous": 1.10,
    }

    @classmethod
    def evaluate(
        cls,
        config,
        emotion,
        personality,
        elapsed,
        strength=1.0
    ):

        if len(config) != 5:
            raise ValueError("Invalid facial configuration")

        if not all(math.isfinite(v) for v in config):
            raise ValueError("Invalid facial channels")

        if not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError("Invalid eyebrow animation time")

        if not math.isfinite(strength):
            raise ValueError("Invalid eyebrow strength")

        if personality not in cls.PERSONALITIES:
            raise ValueError("Unknown personality")

        strength = max(0.0, min(1.0, strength))

        if strength == 0.0:
            return tuple(config)

        rotation, lift, frequency = cls.PROFILES.get(
            emotion, cls.PROFILES["neutral"]
        )

        gain = cls.PERSONALITIES[personality] * strength

        phase = 2.0 * math.pi * frequency * elapsed

        onset = min(1.0, elapsed / 0.20)
        onset = onset * onset * (3.0 - 2.0 * onset)

        left = math.sin(phase) * gain * onset

        right = math.sin(phase + 0.35) * gain * onset

        eye, lr, rr, ll, rl = config

        return (
            eye,
            max(-30.0, min(30.0, lr + rotation * left)),
            max(-30.0, min(30.0, rr - rotation * right)),
            max(-0.09, min(0.10, ll + lift * left)),
            max(-0.09, min(0.10, rl + lift * right)),
        )
