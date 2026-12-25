import math

from personality_engine import load_profile
from personality_body_language_engine import (
    PersonalityBodyLanguageEngine
)


class PersonalityMovementProfile:

    def __init__(self, profile):
        self.profile = profile

        body = PersonalityBodyLanguageEngine(profile)
        self.settings = dict(body.settings)

        self.motion_speed = float(profile.motion_speed)

        if (
            not math.isfinite(self.motion_speed)
            or self.motion_speed <= 0.0
        ):
            raise ValueError("Invalid personality motion speed")

    @classmethod
    def from_character(cls, character_id):
        return cls(load_profile(character_id))

    @staticmethod
    def clamp(value, minimum, maximum):
        return max(minimum, min(maximum, value))

    def walking_speed(self, base_speed=0.75):

        if isinstance(base_speed, bool):
            raise ValueError("Invalid base walking speed")

        base_speed = float(base_speed)

        if (
            not math.isfinite(base_speed)
            or not 0.5 <= base_speed <= 1.5
        ):
            raise ValueError("Invalid base walking speed")

        return self.clamp(
            base_speed * self.motion_speed,
            0.5,
            1.5
        )

    def evaluate(self, base_speed=0.75):

        return {
            "character_id": self.profile.character_id,
            "personality": self.profile.type,

            "motion_speed": self.motion_speed,

            "walking_speed_factor":
                self.walking_speed(base_speed),

            "arm_swing_scale":
                self.settings["gesture_scale"],

            "torso_motion_scale":
                self.settings["torso_scale"],

            "weight_shift_scale":
                self.settings["weight_shift_scale"],

            "turning_motion_scale":
                self.settings["torso_scale"],

            "transition_duration":
                self.settings["transition_duration"],

            "preserve_segment_duration": True,
            "preserve_turn_angle": True,
            "preserve_foot_contact": True,
            "preserve_dialogue_animation": True
        }

    def statistics(self):
        return self.evaluate()
