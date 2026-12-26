from personality_movement_profile_engine import (
    PersonalityMovementProfile
)

from emotion_movement_profile_engine import (
    EmotionMovementProfile
)


class PersonalityEmotionMovementEngine:

    def __init__(self, character_id):

        self.character_id = character_id

        self.personality = (
            PersonalityMovementProfile.from_character(
                character_id
            )
        )

    @staticmethod
    def clamp(value, minimum, maximum):

        return max(minimum, min(maximum, value))

    def evaluate(
        self,
        emotion="neutral",
        strength=1.0,
        base_speed=0.75
    ):

        personality = self.personality.evaluate(
            base_speed
        )

        emotional = EmotionMovementProfile.evaluate(
            emotion,
            strength
        )

        walking_speed = self.clamp(
            personality["walking_speed_factor"]
            * emotional["walking_multiplier"],
            0.5,
            1.5
        )

        personality_bias = self.clamp(
            personality["motion_speed"] - 1.0,
            -0.25,
            0.25
        )

        turning_bias = self.clamp(
            personality_bias
            + emotional["turning_bias"],
            -0.25,
            0.25
        )

        return {
            **personality,

            "emotion": emotional["emotion"],
            "emotion_strength": emotional["strength"],

            "personality_walking_speed":
                personality["walking_speed_factor"],

            "walking_speed_factor":
                walking_speed,

            "emotion_walking_multiplier":
                emotional["walking_multiplier"],

            "emotion_arm_swing_multiplier":
                emotional["arm_swing_multiplier"],

            "emotion_torso_motion_multiplier":
                emotional["torso_motion_multiplier"],

            "personality_turning_bias":
                personality_bias,

            "emotion_turning_bias":
                emotional["turning_bias"],

            "turning_bias":
                turning_bias,

            "preserve_segment_duration": True,
            "preserve_turn_angle": True,
            "preserve_foot_contact": True,
            "preserve_dialogue_animation": True
        }

    def statistics(self):

        return {
            "character_id": self.character_id,
            "personality_emotion_blending": True,
            "supported_emotions":
                len(EmotionMovementProfile.PROFILES),
            "bounded_walking_speed": True,
            "bounded_turning_bias": True,
            "neutral_compatibility": True,
            "blender_independent": True
        }
