import bpy

from adaptive_torso_engine import (
    AdaptiveTorsoEngine
)

from personality_weight_shift_engine import (
    PersonalityWeightShiftEngine
)

from posture_compensation_engine import (
    PostureCompensationEngine
)


class AdaptiveWeightShiftEngine:

    def __init__(self, rig, profile):

        self.rig = rig
        self.profile = profile

        self.torso_engine = AdaptiveTorsoEngine(
            rig,
            profile
        )

        self.shift_engine = (
            PersonalityWeightShiftEngine(profile)
        )

        self.torso = rig["torso"]
        self.pelvis = rig["pelvis"]
        self.root = rig["root"]

    def evaluate(
        self,
        motion,
        t,
        motion_strength=1.0,
        shift_strength=1.0,
        phase_offset=0.0
    ):

        base = self.torso_engine.evaluate(
            motion,
            t,
            strength=motion_strength
        )

        shift = self.shift_engine.evaluate(
            t,
            strength=shift_strength,
            phase_offset=phase_offset
        )

        result = PostureCompensationEngine.combine(
            base,
            shift["rotation"]
        )

        return {
            **result,
            "bias": shift["bias"],
            "left_weight": shift["left_weight"],
            "right_weight": shift["right_weight"]
        }

    def apply(
        self,
        motion,
        t,
        motion_strength=1.0,
        shift_strength=1.0,
        phase_offset=0.0
    ):

        result = self.evaluate(
            motion,
            t,
            motion_strength,
            shift_strength,
            phase_offset
        )

        self.torso.rotation_euler = (
            result["rotation"]
        )

        bpy.context.view_layer.update()

        return result

    def reset(self):

        self.torso_engine.reset()

    def statistics(self):

        return {
            "personality": self.profile.type,
            "torso":
                self.torso_engine.statistics(),
            "weight_shift":
                self.shift_engine.statistics(),
            "pelvis_motion": False,
            "foot_motion": False
        }
