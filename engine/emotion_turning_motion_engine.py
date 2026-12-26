import math

from emotion_movement_profile_engine import (
    EmotionMovementProfile
)

from personality_turning_motion_engine import (
    PersonalityTurningMotionEngine
)


class EmotionTurningMotionEngine:

    def __init__(
        self,
        character_id,
        emotion="neutral",
        strength=1.0,
        personality_movement=False
    ):

        if type(personality_movement) is not bool:
            raise ValueError("Invalid personality movement flag")

        self.character_id = character_id
        self.personality_movement = personality_movement

        self.emotional = EmotionMovementProfile.evaluate(
            emotion,
            strength
        )

        self.personality = (
            PersonalityTurningMotionEngine(character_id)
            if personality_movement
            else None
        )

        self.personality_bias = (
            self.personality.bias
            if self.personality is not None
            else 0.0
        )

        self.emotion_bias = self.emotional["turning_bias"]

        self.bias = max(
            -0.25,
            min(
                0.25,
                self.personality_bias + self.emotion_bias
            )
        )

    def evaluate(self, progress):

        if isinstance(progress, bool):
            raise ValueError("Invalid turning progress")

        progress = float(progress)

        if not math.isfinite(progress):
            raise ValueError("Invalid turning progress")

        if not 0.0 <= progress <= 1.0:
            raise ValueError("Turning progress out of range")

        x = progress

        adjusted = x + self.bias * x * (1.0 - x)

        derivative = 1.0 + self.bias * (1.0 - 2.0 * x)

        second_derivative = -2.0 * self.bias

        return {
            "progress": x,
            "adjusted_progress": adjusted,
            "progress_derivative": derivative,
            "progress_second_derivative": second_derivative,
            "emotion": self.emotional["emotion"],
            "emotion_strength": self.emotional["strength"],
            "personality_bias": self.personality_bias,
            "emotion_bias": self.emotion_bias,
            "turning_bias": self.bias
        }

    def statistics(self):

        return {
            "character_id": self.character_id,
            "emotion": self.emotional["emotion"],
            "emotion_strength": self.emotional["strength"],
            "personality_movement": self.personality_movement,
            "personality_bias": self.personality_bias,
            "emotion_bias": self.emotion_bias,
            "turning_bias": self.bias,
            "preserve_duration": True,
            "preserve_final_angle": True,
            "blender_independent": True
        }
