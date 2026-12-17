import math

from universal_head_motion_library import evaluate_motion
from universal_head_motion_engine import apply_head_rotation


class PersonalityHeadMotion:

    def __init__(self, rig, profile):

        self.rig = rig
        self.head = rig["head"]
        self.profile = profile

    def reset(self):

        self.head.rotation_euler = (0, 0, 0)

    def apply(self, motion, t, strength=1.0):

        if not math.isfinite(t) or t < 0:

            raise ValueError("Invalid motion time")

        if not math.isfinite(strength):

            raise ValueError("Invalid motion strength")

        if not self.profile.enabled("head_motion"):

            self.reset()

            return tuple(self.head.rotation_euler)

        strength = max(0.0, min(1.0, strength))

        adjusted_time = t * self.profile.motion_speed

        rotation = evaluate_motion(
            motion,
            adjusted_time
        )

        intensity = (
            self.profile.head_motion_intensity
            * strength
        )

        apply_head_rotation(
            self.head,
            rotation,
            intensity
        )

        return tuple(self.head.rotation_euler)

    def statistics(self):

        return {
            "character": self.profile.character_id,
            "personality": self.profile.type,
            "head_motion_intensity":
                self.profile.head_motion_intensity,
            "motion_speed":
                self.profile.motion_speed,
            "head_motion_enabled":
                self.profile.enabled("head_motion")
        }
