from personality_body_language_engine import (
    PersonalityBodyLanguageEngine
)

from adaptive_weight_shift_engine import (
    AdaptiveWeightShiftEngine
)


class PersonalityPostureEngine:

    def __init__(self, rig, profile):

        self.rig = rig
        self.profile = profile

        self.body_language = (
            PersonalityBodyLanguageEngine(
                profile
            )
        )

        self.posture = AdaptiveWeightShiftEngine(
            rig,
            profile
        )

        self.torso = rig["torso"]


    def evaluate(
        self,
        motion,
        t,
        role="speaker",
        strength=1.0,
        phase_offset=0.0
    ):

        config = self.body_language.evaluate(
            role,
            strength
        )

        result = self.posture.evaluate(
            motion,
            t,
            motion_strength=(
                config["torso_strength"]
            ),
            shift_strength=(
                config["weight_shift_strength"]
            ),
            phase_offset=phase_offset
        )

        return {
            **result,

            "personality":
                self.profile.type,

            "role":
                role,

            "motion":
                motion,

            "torso_strength":
                config["torso_strength"],

            "weight_shift_strength":
                config["weight_shift_strength"],

            "transition_duration":
                config["transition_duration"]
        }


    def apply(
        self,
        motion,
        t,
        role="speaker",
        strength=1.0,
        phase_offset=0.0
    ):

        import bpy

        result = self.evaluate(
            motion,
            t,
            role,
            strength,
            phase_offset
        )

        self.torso.rotation_euler = (
            result["rotation"]
        )

        bpy.context.view_layer.update()

        return result


    def reset(self):

        self.posture.reset()


    def statistics(self):

        return {
            "personality":
                self.profile.type,

            "body_language":
                self.body_language.statistics(),

            "posture":
                self.posture.statistics(),

            "supported_roles":
                2,

            "pelvis_motion":
                False,

            "foot_motion":
                False,

            "external_api_required":
                False
        }
