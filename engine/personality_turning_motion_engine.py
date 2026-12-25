import math

from personality_movement_profile_engine import (
    PersonalityMovementProfile
)


class PersonalityTurningMotionEngine:

    def __init__(self, character_id):

        self.profile = PersonalityMovementProfile.from_character(
            character_id
        )

        self.motion_speed = self.profile.motion_speed

        self.bias = max(
            -0.25,
            min(0.25, self.motion_speed - 1.0)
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
            "personality": self.profile.profile.type,
            "motion_speed": self.motion_speed
        }

    def statistics(self):

        return {
            "character_id": self.profile.profile.character_id,
            "personality": self.profile.profile.type,
            "motion_speed": self.motion_speed,
            "timing_bias": self.bias,
            "preserve_duration": True,
            "preserve_final_angle": True
        }
