import math

from universal_gesture_library import (
    UniversalGestureLibrary
)


class PersonalityGestureEngine:

    def __init__(self, rig, proportions, profile):

        self.rig = rig

        self.profile = profile

        self.library = UniversalGestureLibrary(
            rig,
            proportions
        )

        self.controls = [
            *rig["arms"].values(),
            *rig["elbows"].values(),
            *rig["hands"].values()
        ]

    def reset(self):

        for obj in self.controls:

            obj.rotation_euler = (0, 0, 0)

    def apply(
        self,
        gesture,
        t,
        strength=1.0
    ):

        if not math.isfinite(t) or t < 0:

            raise ValueError("Invalid gesture time")

        if not math.isfinite(strength):

            raise ValueError("Invalid gesture strength")

        if not self.profile.enabled("gestures"):

            self.reset()

            return self.controls

        strength = max(
            0.0,
            min(1.0, strength)
        )

        adjusted_time = (
            t * self.profile.motion_speed
        )

        self.library.apply(
            gesture,
            adjusted_time,
            strength=1.0,
            adaptive=True
        )

        intensity = (
            strength
            * self.profile.gesture_intensity
        )

        for obj in self.controls:

            obj.rotation_euler = tuple(
                value * intensity
                for value in obj.rotation_euler
            )

        return self.controls

    def statistics(self):

        return {
            "character": self.profile.character_id,
            "personality": self.profile.type,
            "gesture_intensity":
                self.profile.gesture_intensity,
            "motion_speed":
                self.profile.motion_speed,
            "controllers": len(self.controls),
            "gestures_enabled":
                self.profile.enabled("gestures")
        }
