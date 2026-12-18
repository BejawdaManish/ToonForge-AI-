import math

from listener_context_engine import ListenerContextEngine


class PersonalityListenerEngine:

    def __init__(self, profile):

        self.profile = profile

        if (
            not math.isfinite(profile.motion_speed)
            or profile.motion_speed <= 0
        ):
            raise ValueError("Invalid motion speed")

    @staticmethod
    def clamp(value):

        return max(0.0, min(1.0, value))

    def evaluate(
        self,
        dialogue,
        emotion="neutral",
        strength=1.0
    ):

        result = ListenerContextEngine.evaluate(
            dialogue,
            emotion=emotion,
            strength=strength
        )

        profile = self.profile

        enabled = profile.enabled(
            "listener_reactions"
        )

        reaction_strength = (
            self.clamp(
                result["strength"]
                * profile.reaction_intensity
            )
            if enabled else 0.0
        )

        head_strength = (
            self.clamp(
                reaction_strength
                * profile.head_motion_intensity
            )
            if profile.enabled("head_motion")
            else 0.0
        )

        facial_strength = (
            self.clamp(
                reaction_strength
                * profile.facial_intensity
            )
            if profile.enabled("facial_expressions")
            else 0.0
        )

        gesture_strength = (
            self.clamp(
                reaction_strength
                * profile.gesture_intensity
                * 0.35
            )
            if profile.enabled("gestures")
            else 0.0
        )

        return {
            **result,

            "character": profile.character_id,

            "personality": profile.type,

            "enabled": enabled,

            "reaction_strength": reaction_strength,

            "head_strength": head_strength,

            "facial_strength": facial_strength,

            "gesture_strength": gesture_strength,

            "motion_speed": profile.motion_speed
        }

    def statistics(self):

        return {
            "character": self.profile.character_id,
            "personality": self.profile.type,
            "motion_speed": self.profile.motion_speed,
            "reaction_intensity":
                self.profile.reaction_intensity,
            "external_api_required": False
        }