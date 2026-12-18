import bpy
import math

from torso_motion_engine import TorsoMotionEngine


class AdaptiveTorsoEngine:

    def __init__(self, rig, profile):

        self.rig = rig
        self.profile = profile

        self.torso = rig["torso"]
        self.pelvis = rig["pelvis"]
        self.root = rig["root"]

        if self.torso.parent != self.pelvis:
            raise RuntimeError("Invalid torso hierarchy")

        if self.pelvis.parent != self.root:
            raise RuntimeError("Invalid pelvis hierarchy")

        self.intensity = (
            0.4 + 0.6 * profile.gesture_intensity
        )

        self.speed = profile.motion_speed

    def evaluate(
        self,
        motion,
        t,
        strength=1.0
    ):

        if not math.isfinite(strength):
            raise ValueError("Invalid strength")

        strength = max(
            0.0,
            min(1.0, strength)
        )

        if motion == "neutral":
            motion = "talking"

        return TorsoMotionEngine.evaluate(
            motion,
            t,
            strength=strength * self.intensity,
            speed=self.speed
        )

    def apply(
        self,
        motion,
        t,
        strength=1.0
    ):

        pose = self.evaluate(
            motion,
            t,
            strength
        )

        self.torso.rotation_euler = pose

        bpy.context.view_layer.update()

        return pose

    def reset(self):

        self.torso.rotation_euler = (0, 0, 0)

        bpy.context.view_layer.update()

    def statistics(self):

        return {
            "intensity": self.intensity,
            "motion_speed": self.speed,
            "rotation_limits":
                TorsoMotionEngine.LIMITS,
            "pelvis_motion": False
        }
