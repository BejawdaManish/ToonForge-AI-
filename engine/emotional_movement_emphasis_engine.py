import math


class EmotionalMovementEmphasisEngine:

    JOINT_FACTORS = {
        "shoulder": 0.12,
        "elbow": 0.18,
        "wrist": 0.15,
        "torso": 0.08
    }

    @classmethod
    def evaluate(
        cls,
        progress,
        emotion_profile=None,
        role="speaker",
        strength=1.0,
        enabled=True
    ):

        if not all(
            math.isfinite(v)
            for v in (progress, strength)
        ):
            raise ValueError("Invalid emphasis parameters")

        result = {
            joint: 1.0
            for joint in cls.JOINT_FACTORS
        }

        if (
            not enabled
            or role != "speaker"
            or emotion_profile is None
        ):
            return result

        intensity = emotion_profile["gesture_intensity"]

        if (
            not math.isfinite(intensity)
            or not 0.5 <= intensity <= 1.5
        ):
            raise ValueError("Invalid emotional intensity")

        progress = max(0.0, min(1.0, progress))
        strength = max(0.0, min(1.0, strength))

        emotional_activity = (
            intensity - 1.0
        ) * 2.0

        # Localized emphasis during the stroke
        # and early hold phases.

        if not 0.20 < progress < 0.70:
            return result

        local = (progress - 0.20) / 0.50

        envelope = (
            16.0
            * local ** 2
            * (1.0 - local) ** 2
        )

        for joint, factor in cls.JOINT_FACTORS.items():

            result[joint] = (
                1.0
                + factor
                * emotional_activity
                * envelope
                * strength
            )

        return result
