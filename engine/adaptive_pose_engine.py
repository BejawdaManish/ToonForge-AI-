import math
import bpy

from adaptive_gesture_engine import measure_proportions

from gesture_scaling_engine import (
    calculate_gesture_scales,
    clamp
)

from personality_pose_engine import PersonalityPoseEngine

from natural_pose_engine import JOINT_LIMITS

SIDES = ("Left", "Right")

JOINT_GROUPS = {
    "arms": "shoulder",
    "elbows": "elbow",
    "hands": "wrist"
}


class AdaptivePoseEngine:

    def __init__(self, rig, profile):

        self.rig = rig
        self.profile = profile

        self.personality = PersonalityPoseEngine(
            rig,
            profile
        )

        self.proportions = measure_proportions(rig)

        self.scales = calculate_gesture_scales(
            self.proportions
        )

        self.controls = self.personality.engine.controls

    def get_pose(self, multiplier=1.0):

        if not math.isfinite(multiplier):
            raise ValueError("Invalid pose multiplier")

        base = self.personality.get_pose(multiplier)

        adapted = {}

        for side in SIDES:

            for group, joint in JOINT_GROUPS.items():

                obj = self.rig[group][side]

                scale = self.scales[side][joint]

                limit = JOINT_LIMITS[group]

                adapted[obj.name] = tuple(
                    clamp(
                        value * scale,
                        -limit,
                        limit
                    )
                    for value in base[obj.name]
                )

        return adapted

    def apply(self, multiplier=1.0):

        pose = self.get_pose(multiplier)

        for obj in self.controls:

            obj.rotation_euler = pose[obj.name]

        bpy.context.view_layer.update()

        return pose

    def reset(self):

        self.personality.reset()

    def statistics(self):

        return {
            "character": self.profile.character_id,
            "personality": self.profile.type,
            "resting_strength":
                self.personality.resting_strength,
            "proportions": self.proportions,
            "scales": self.scales,
            "controllers": len(self.controls)
        }
