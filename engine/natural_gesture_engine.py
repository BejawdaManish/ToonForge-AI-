import math
import bpy

from adaptive_pose_engine import AdaptivePoseEngine

from personality_gesture_engine import (
    PersonalityGestureEngine
)

from natural_pose_engine import JOINT_LIMITS

from gesture_scaling_engine import clamp


class NaturalGestureEngine:

    def __init__(self, rig, profile):

        self.rig = rig
        self.profile = profile

        self.resting = AdaptivePoseEngine(
            rig,
            profile
        )

        self.gestures = PersonalityGestureEngine(
            rig,
            self.resting.proportions,
            profile
        )

        self.controls = self.resting.controls

        self.limits = {}

        for group, limit in JOINT_LIMITS.items():

            for obj in rig[group].values():

                self.limits[obj.name] = limit

    def get_rest_pose(self):

        return self.resting.get_pose()

    def reset(self):

        return self.resting.apply()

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

        strength = clamp(strength, 0.0, 1.0)

        base = self.get_rest_pose()

        if not self.profile.enabled("gestures"):

            self.reset()

            return self.controls

        self.gestures.apply(
            gesture,
            t,
            strength=strength
        )

        offsets = {
            obj.name: tuple(obj.rotation_euler)
            for obj in self.controls
        }

        for obj in self.controls:

            limit = self.limits[obj.name]

            obj.rotation_euler = tuple(
                clamp(a + b, -limit, limit)
                for a, b in zip(
                    base[obj.name],
                    offsets[obj.name]
                )
            )

        bpy.context.view_layer.update()

        return self.controls

    def statistics(self):

        return {
            "character": self.profile.character_id,
            "personality": self.profile.type,
            "resting_strength":
                self.resting.personality.resting_strength,
            "controllers": len(self.controls),
            "gestures_enabled":
                self.profile.enabled("gestures")
        }
