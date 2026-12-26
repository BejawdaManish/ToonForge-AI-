import math

from personality_shoulder_motion_engine import (
    PersonalityShoulderMotionEngine
)


class EmotionalShoulderMotionEngine:

    LIMIT = math.radians(5.0)

    @classmethod
    def evaluate(
        cls,
        personality,
        t,
        role="idle",
        strength=1.0,
        gesture_activity=0.0,
        side="Right",
        emotion_profile=None
    ):

        result = PersonalityShoulderMotionEngine.evaluate(
            personality,
            t,
            role=role,
            strength=strength,
            gesture_activity=gesture_activity,
            side=side
        )

        intensity = 1.0
        relaxation = 1.0

        if emotion_profile is not None:

            intensity = float(
                emotion_profile["gesture_intensity"]
            )

            relaxation = float(
                emotion_profile["shoulder_relaxation"]
            )

            for value in (intensity, relaxation):

                if not math.isfinite(value):
                    raise ValueError("Invalid emotional shoulder profile")

                if not 0.5 <= value <= 1.5:
                    raise ValueError("Emotional profile outside limits")

        gain = math.sqrt(intensity)

        factors = (
            gain,
            gain * relaxation,
            gain
        )

        offset = tuple(
            max(
                -cls.LIMIT,
                min(cls.LIMIT, value * factor)
            )
            for value, factor in zip(
                result["offset"],
                factors
            )
        )

        return {
            **result,
            "offset": offset,
            "emotional_intensity": intensity,
            "shoulder_relaxation": relaxation,
            "emotional_gain": gain
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_personalities": 7,
            "supported_roles": 3,
            "emotional_intensity": True,
            "emotional_relaxation": True,
            "neutral_compatibility": True,
            "gesture_protection": True,
            "external_api_required": False
        }
