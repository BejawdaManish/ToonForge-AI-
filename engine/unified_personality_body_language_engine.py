import math

from adaptive_context_gesture_engine import (
    AdaptiveContextGestureEngine
)

from refined_hand_gesture_engine import (
    RefinedHandGestureEngine
)

from personality_gesture_style_engine import (
    PersonalityGestureStyleEngine
)

from personality_posture_engine import (
    PersonalityPostureEngine
)

from conversational_body_language_engine import (
    ConversationalBodyLanguageEngine
)


class UnifiedPersonalityBodyLanguageEngine:

    def __init__(self, rig, profile, gesture_engine):

        self.rig = rig
        self.profile = profile

        # The gesture engine must be constructed
        # before adding the torso hierarchy.

        if gesture_engine.rig is not rig:
            raise ValueError("Gesture rig mismatch")

        self.gestures = gesture_engine

        self.gestures.library = (
            RefinedHandGestureEngine
        )

        self.styles = (
            PersonalityGestureStyleEngine(
                profile
            )
        )

        self.posture = PersonalityPostureEngine(
            rig,
            profile
        )

        self.conversation = (
            ConversationalBodyLanguageEngine(
                profile
            )
        )

        self.controls = self.gestures.controls

        self.torso = rig["torso"]


    def evaluate(
        self,
        dialogue,
        t,
        role="speaker",
        base_duration=1.5,
        strength=1.0,
        preferred_side="right",
        phase_offset=0.0
    ):

        state = self.conversation.evaluate(
            dialogue,
            t,
            role,
            base_duration,
            strength
        )

        config = (
            self.conversation.body_language.evaluate(
                role,
                strength
            )
        )

        local_time = state["local_time"]
        duration = state["duration"]

        mapping = self.gestures.mapping.from_dialogue(
            dialogue,
            role=role,
            strength_multiplier=(
                config["gesture_strength"]
                * self.profile.gesture_intensity
            ),
            preferred_side=preferred_side,
            available_gestures=(
                self.gestures.library.GESTURES.keys()
            )
        )

        style = self.styles.evaluate(
            mapping["style"],
            role,
            strength
        )

        rest = self.gestures.get_rest_pose()

        speed = config["motion_speed"]

        # Use the conversational timing envelope.
        # Evaluate the gesture library inside its
        # active interval to avoid a second envelope.

        active_time = min(
            max(local_time, 0.0),
            duration
        )

        library_duration = duration * speed

        library_time = active_time * speed

        # Shift the sampling window so the library
        # envelope remains at full activation.

        sample_duration = library_duration * 2.0

        sample_time = (
            library_duration * 0.5
            + library_time
        )

        offsets = self.gestures.library.evaluate(
            mapping["selected_gesture"],
            sample_time,
            duration=sample_duration,
            strength=mapping["strength"]
        )


        # Expressive forward speaking gestures.
        import os

        if (
            os.getenv("TOONFORGE_EXPRESSIVE") == "1"
            and role == "speaker"
            and self.profile.enabled("gestures")
        ):
            for side in ("Left", "Right"):

                for joint in ("shoulder", "elbow", "wrist"):

                    key = f"{side}_{joint}"
                    x, y, z = offsets[key]

                    if joint == "shoulder":
                        x *= 1.8
                        y *= 0.65

                    elif joint == "elbow":
                        x *= 2.5
                        y *= 0.65

                    else:
                        x *= 1.5
                        y *= 1.5

                    offsets[key] = (x, y, z)

        rotations = {}

        for key, controller in (
            self.gestures.controller_map.items()
        ):

            side, joint = key.split("_", 1)

            scale = (
                self.gestures.scales[key]
            )

            weight = style["weights"][side]

            limit = self.gestures.library.LIMITS[
                joint
            ]

            rotations[controller.name] = tuple(

                max(
                    -limit,
                    min(
                        limit,

                        rest[controller.name][axis]
                        + offsets[key][axis]
                        * scale
                        * weight
                        * state["envelope"]
                    )
                )

                for axis in range(3)
            )

        # PersonalityPostureEngine already applies
        # the personality configuration multipliers.

        posture = self.posture.evaluate(
            state["motion"],
            local_time,
            role=role,
            strength=(
                strength * state["envelope"]
            ),
            phase_offset=phase_offset
        )

        return {
            "personality": self.profile.type,
            "role": role,
            "context": state["dialogue_context"],
            "gesture_context": state["gesture_context"],
            "gesture": mapping["selected_gesture"],
            "style": mapping["style"],
            "motion": state["motion"],
            "duration": duration,
            "reaction_delay": state["reaction_delay"],
            "envelope": state["envelope"],
            "active": state["active"],
            "completed": state["completed"],
            "gesture_rotations": rotations,
            "torso_rotation": posture["rotation"],
            "arm_weights": style["weights"]
        }


    def apply(self, *args, **kwargs):

        import bpy

        result = self.evaluate(
            *args,
            **kwargs
        )

        for controller in self.controls:

            controller.rotation_euler = (
                result["gesture_rotations"][
                    controller.name
                ]
            )

        self.torso.rotation_euler = (
            result["torso_rotation"]
        )

        bpy.context.view_layer.update()

        return result


    def reset(self):

        self.gestures.reset()
        self.posture.reset()


    def statistics(self):

        return {
            "personality": self.profile.type,
            "gesture_version": "V2",
            "gesture_controllers": len(self.controls),
            "torso_controllers": 1,
            "supported_roles": 2,
            "supported_context_mappings": 15,
            "personality_gesture_styles": True,
            "personality_movement_timing": True,
            "personality_posture": True,
            "listener_reactions": True,
            "pelvis_motion": False,
            "foot_motion": False,
            "external_api_required": False
        }
