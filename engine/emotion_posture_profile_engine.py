from emotion_movement_profile_engine import EmotionMovementProfile


class EmotionPostureProfile:

    CHANNELS = (
        "forward_lean_degrees",
        "lateral_lean_degrees",
        "shoulder_opening_degrees",
        "standing_strength_multiplier",
        "standing_asymmetry_multiplier",
        "weight_shift_multiplier"
    )

    PROFILES = {
        "neutral":   (0.0, 0.0,  0.0, 1.00, 1.00, 1.00),
        "talking":   (0.0, 0.0,  0.0, 1.00, 1.00, 1.00),
        "happy":     (-2.0, 0.0, 4.0, 1.10, 1.15, 1.20),
        "sad":       (6.0, 0.0, -4.0, 1.15, 0.80, 0.60),
        "angry":     (5.0, 0.0, -2.0, 0.75, 0.65, 0.80),
        "confused":  (1.0, 4.0,  1.0, 1.00, 1.40, 1.10),
        "surprised": (-5.0, 0.0, 5.0, 0.85, 0.70, 0.70)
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

        result = {}

        for channel, value in zip(cls.CHANNELS, values):

            baseline = (
                1.0 if channel.endswith("_multiplier")
                else 0.0
            )

            result[channel] = (
                baseline + (value - baseline) * strength
            )

        return {
            "emotion": emotion,
            "strength": strength,
            **result,
            "preserve_root": True,
            "preserve_pelvis": True,
            "preserve_foot_contact": True,
            "preserve_dialogue_duration": True
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_emotions": len(cls.PROFILES),
            "posture_channels": len(cls.CHANNELS),
            "continuous_strength": True,
            "neutral_compatibility": True,
            "blender_independent": True
        }
