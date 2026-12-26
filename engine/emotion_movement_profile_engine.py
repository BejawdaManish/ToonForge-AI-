import math


class EmotionMovementProfile:

    PROFILES = {
        "neutral":   (1.00, 1.00, 1.00, 0.00),
        "talking":   (1.00, 1.00, 1.00, 0.00),
        "happy":     (1.15, 1.15, 1.10, 0.10),
        "sad":       (0.75, 0.65, 0.70, -0.15),
        "angry":     (1.10, 1.10, 1.15, 0.15),
        "confused":  (0.85, 0.80, 0.85, -0.10),
        "surprised": (1.00, 1.10, 1.10, 0.05)
    }

    @classmethod
    def resolve_emotion(cls, emotion):

        if not isinstance(emotion, str):
            raise ValueError("Invalid emotion")

        emotion = emotion.strip().lower()

        if emotion not in cls.PROFILES:
            raise ValueError("Unsupported emotion")

        return emotion

    @staticmethod
    def validate_strength(strength):

        if isinstance(strength, bool):
            raise ValueError("Invalid emotion strength")

        strength = float(strength)

        if not math.isfinite(strength):
            raise ValueError("Invalid emotion strength")

        if not 0.0 <= strength <= 1.0:
            raise ValueError("Emotion strength out of range")

        return strength

    @classmethod
    def evaluate(cls, emotion="neutral", strength=1.0):

        emotion = cls.resolve_emotion(emotion)
        strength = cls.validate_strength(strength)

        speed, arm, torso, turning = cls.PROFILES[emotion]

        return {
            "emotion": emotion,
            "strength": strength,

            "walking_multiplier":
                1.0 + (speed - 1.0) * strength,

            "arm_swing_multiplier":
                1.0 + (arm - 1.0) * strength,

            "torso_motion_multiplier":
                1.0 + (torso - 1.0) * strength,

            "turning_bias":
                turning * strength,

            "preserve_segment_duration": True,
            "preserve_turn_angle": True,
            "preserve_foot_contact": True,
            "preserve_dialogue_animation": True
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_emotions": len(cls.PROFILES),
            "emotions": sorted(cls.PROFILES),
            "continuous_strength": True,
            "blender_independent": True,
            "external_api_required": False
        }
