import math


class NaturalMovementAsymmetryEngine:

    PERSONALITY_FACTORS = {
        "energetic": 0.22,
        "confident": 0.18,
        "friendly": 0.12,
        "intelligent": 0.15,
        "calm": 0.08,
        "strict": 0.10,
        "adventurous": 0.20
    }

    PROTECTED_GESTURES = {
        "shrug",
        "open_palms",
        "celebration",
        "raised_hands",
        "defensive",
        "wave",
        "goodbye_wave"
    }

    @classmethod
    def evaluate(
        cls,
        weights,
        progress,
        personality,
        gesture,
        role="speaker",
        strength=1.0,
        enabled=True
    ):

        if set(weights) != {"Left", "Right"}:
            raise ValueError("Invalid arm weights")

        if not all(
            math.isfinite(v) and 0.0 <= v <= 1.0
            for v in weights.values()
        ):
            raise ValueError("Invalid arm weight")

        if not all(
            math.isfinite(v)
            for v in (progress, strength)
        ):
            raise ValueError("Invalid asymmetry parameters")

        result = dict(weights)

        if (
            not enabled
            or role != "speaker"
            or gesture in cls.PROTECTED_GESTURES
        ):
            return result

        progress = max(0.0, min(1.0, progress))
        strength = max(0.0, min(1.0, strength))

        left = weights["Left"]
        right = weights["Right"]

        # Preserve balanced and single-arm gestures.
        if left == right or min(left, right) == 0.0:
            return result

        supporting = "Left" if left < right else "Right"

        factor = cls.PERSONALITY_FACTORS.get(
            personality, 0.12
        )

        envelope = (
            16.0
            * progress ** 2
            * (1.0 - progress) ** 2
        )

        reduction = factor * envelope * strength

        result[supporting] *= 1.0 - reduction

        return result
