import math

from smooth_gesture_blend_engine import (
    SmoothGestureBlendEngine
)


class PersonalityTransitionEngine:

    def __init__(
        self,
        profile,
        preferred_duration=0.35,
        **settings
    ):

        self.profile = profile

        self.speed = float(profile.motion_speed)

        if not math.isfinite(self.speed) or self.speed <= 0:
            raise ValueError("Invalid personality speed")

        if (
            not math.isfinite(preferred_duration)
            or preferred_duration <= 0
        ):
            raise ValueError("Invalid preferred duration")

        self.preferred_duration = preferred_duration

        self.blender = SmoothGestureBlendEngine(
            **settings
        )

    def required_duration(
        self,
        outgoing_pose,
        incoming_pose
    ):

        safe_duration = self.blender.required_duration(
            outgoing_pose,
            incoming_pose
        )

        personality_duration = max(
            safe_duration / self.speed,
            self.preferred_duration / self.speed
        )

        return max(
            safe_duration,
            personality_duration
        )

    def blend(
        self,
        outgoing_pose,
        incoming_pose,
        elapsed,
        duration
    ):

        return self.blender.blend(
            outgoing_pose,
            incoming_pose,
            elapsed,
            duration
        )

    def statistics(self):

        return {
            "character": self.profile.character_id,
            "personality": self.profile.type,
            "motion_speed": self.speed,
            "preferred_duration": self.preferred_duration,
            "adjusted_preferred_duration": (
                self.preferred_duration / self.speed
            )
        }
