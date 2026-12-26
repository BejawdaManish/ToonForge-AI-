import math

from personality_gesture_variation_engine import (
    PersonalityGestureVariationEngine
)


class UnifiedGestureExpressionEngine:

    @staticmethod
    def clamp(value, lower=0.5, upper=1.5):

        return max(lower, min(upper, value))

    @classmethod
    def evaluate(
        cls,
        personality,
        emotion_profile=None,
        strength=1.0
    ):

        personality_profile = (
            PersonalityGestureVariationEngine.evaluate(
                personality,
                strength
            )
        )

        emotion = {
            "gesture_intensity": 1.0,
            "gesture_speed": 1.0,
            "hand_openness": 1.0
        }

        if emotion_profile is not None:

            for channel in emotion:

                value = emotion_profile[channel]

                if (
                    not math.isfinite(value)
                    or not 0.5 <= value <= 1.5
                ):
                    raise ValueError(
                        "Invalid emotional gesture profile"
                    )

                emotion[channel] = value

        return {
            "amplitude": cls.clamp(
                personality_profile["amplitude"]
                * math.sqrt(emotion["gesture_intensity"])
            ),

            "motion_speed": cls.clamp(
                personality_profile["motion_speed"]
                * math.sqrt(emotion["gesture_speed"])
            ),

            "wrist_expression": cls.clamp(
                personality_profile["wrist_expression"]
                * math.sqrt(emotion["hand_openness"])
            ),

            "finger_expression": cls.clamp(
                personality_profile["finger_expression"]
            ),

            "hand_openness": emotion["hand_openness"]
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_personalities": 7,
            "expression_channels": 5,
            "bounded_multipliers": True,
            "emotional_profile_support": True,
            "external_api_required": False
        }
