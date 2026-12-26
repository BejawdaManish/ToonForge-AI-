from emotion_movement_profile_engine import EmotionMovementProfile


class EmotionGestureProfile:

    CHANNELS = (
        "gesture_intensity",
        "shoulder_relaxation",
        "hand_openness",
        "asymmetry",
        "gesture_speed",
        "torso_expression"
    )

    PROFILES = {
        "neutral":   (1.00, 1.00, 1.00, 1.00, 1.00, 1.00),
        "talking":   (1.00, 1.00, 1.00, 1.00, 1.00, 1.00),
        "happy":     (1.25, 1.15, 1.30, 1.10, 1.15, 1.15),
        "sad":       (0.55, 1.25, 0.65, 0.85, 0.70, 0.65),
        "angry":     (1.30, 0.65, 0.60, 1.20, 1.20, 1.20),
        "confused":  (0.85, 1.00, 1.15, 1.35, 0.85, 0.90),
        "surprised": (1.35, 0.80, 1.40, 1.05, 1.25, 1.15)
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

        return {
            "emotion": emotion,
            "strength": strength,

            **{
                channel: 1.0 + (value - 1.0) * strength

                for channel, value in zip(
                    cls.CHANNELS,
                    values
                )
            },

            "preserve_root": True,
            "preserve_pelvis": True,
            "preserve_foot_contact": True,
            "preserve_lip_sync": True,
            "preserve_dialogue_duration": True
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_emotions": len(cls.PROFILES),
            "gesture_channels": len(cls.CHANNELS),
            "continuous_strength": True,
            "neutral_compatibility": True,
            "blender_independent": True
        }
