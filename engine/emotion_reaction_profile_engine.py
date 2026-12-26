from emotion_movement_profile_engine import EmotionMovementProfile


class EmotionReactionProfile:

    CHANNELS = (
        "reaction_delay_multiplier",
        "reaction_duration_multiplier",
        "head_reaction_multiplier",
        "facial_reaction_multiplier",
        "body_reaction_multiplier"
    )

    PROFILES = {
        "neutral":   (1.00, 1.00, 1.00, 1.00, 1.00),
        "talking":   (1.00, 1.00, 1.00, 1.00, 1.00),
        "happy":     (0.80, 1.10, 1.20, 1.25, 1.15),
        "sad":       (1.25, 1.20, 0.65, 1.15, 0.70),
        "angry":     (0.85, 0.90, 0.80, 1.20, 0.75),
        "confused":  (1.15, 1.25, 1.15, 1.20, 0.85),
        "surprised": (0.55, 0.85, 1.30, 1.35, 1.20)
    }

    @classmethod
    def evaluate(cls, emotion="neutral", strength=1.0):

        emotion = EmotionMovementProfile.resolve_emotion(
            emotion
        )

        strength = EmotionMovementProfile.validate_strength(
            strength
        )

        values = cls.PROFILES[emotion]

        result = {
            channel: 1.0 + (value - 1.0) * strength
            for channel, value in zip(
                cls.CHANNELS,
                values
            )
        }

        return {
            "emotion": emotion,
            "strength": strength,
            **result
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_emotions": len(cls.PROFILES),
            "reaction_channels": len(cls.CHANNELS),
            "continuous_strength": True,
            "neutral_compatibility": True,
            "blender_independent": True
        }
