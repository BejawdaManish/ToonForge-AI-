import math
import os

from natural_gesture_motion_engine import NaturalGestureMotionEngine
from wrist_expression_engine import WristExpressionEngine
from unified_gesture_expression_engine import UnifiedGestureExpressionEngine

from emotional_gesture_clock import EmotionalGestureClock

from posture_compensation_engine import PostureCompensationEngine

from emotional_arm_pose_engine import EmotionalArmPoseEngine
from emotion_gesture_profile_engine import EmotionGestureProfile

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
        self.emotional_clock = EmotionalGestureClock()
        self.emotional_event = None

        from gesture_repetition_reduction_engine import (
            GestureRepetitionReductionEngine
        )

        self.gesture_history = GestureRepetitionReductionEngine()



    def evaluate(
        self,
        dialogue,
        t,
        role="speaker",
        base_duration=1.5,
        strength=1.0,
        preferred_side="right",
        phase_offset=0.0,
        emotion_profile=None,
        advance_emotional_clock=False,
        emotional_event=None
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

        if (
            os.getenv(
                "TOONFORGE_INTELLIGENT_GESTURE_VARIATION", "0"
            ) == "1"
            and self.profile.enabled("gestures")
        ):
            from intelligent_gesture_variation_engine import (
                IntelligentGestureVariationEngine
            )

            selector = (
                self.gesture_history.select
                if os.getenv(
                    "TOONFORGE_GESTURE_REPETITION_REDUCTION", "0"
                ) == "1"
                else IntelligentGestureVariationEngine.select
            )

            mapping = selector(
                mapping=mapping,
                dialogue=dialogue,
                personality=self.profile.type,
                event_id=emotional_event,
                available_gestures=self.gestures.library.GESTURES.keys(),
                role=role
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

        phase_time = None

        if (
            advance_emotional_clock
            and emotion_profile is not None
            and self.profile.enabled("gestures")
        ):

            if emotional_event != self.emotional_event:
                self.emotional_clock.reset()
                self.emotional_event = emotional_event

            phase_time = self.emotional_clock.evaluate(
                sample_time,
                emotion_profile["gesture_speed"]
            )

        offsets = self.gestures.library.evaluate(
            mapping["selected_gesture"],
            sample_time,
            duration=sample_duration,
            strength=mapping["strength"],
            phase_time=phase_time,
            motion_speed=(
                emotion_profile["gesture_speed"]
                if emotion_profile is not None
                and self.profile.enabled("gestures")
                else 1.0
            )
        )


        natural_expression = None
        natural_motion = None

        if (
            os.getenv("TOONFORGE_NATURAL_GESTURES") == "1"
            and self.profile.enabled("gestures")
        ):

            natural_expression = (
                UnifiedGestureExpressionEngine.evaluate(
                    self.profile.type,
                    emotion_profile=emotion_profile,
                    strength=0.5
                )
            )

            natural_sample_time = active_time

            if os.getenv(
                "TOONFORGE_NATURAL_ANIMATION_TIMING", "0"
            ) == "1":

                from natural_animation_timing_engine import (
                    NaturalAnimationTimingEngine
                )

                timing = NaturalAnimationTimingEngine.evaluate(
                    active_time,
                    duration,
                    self.profile.type,
                    role=role,
                    strength=strength
                )

                natural_sample_time = timing["adjusted_time"]

            if os.getenv(
                "TOONFORGE_DIALOGUE_GESTURE_TIMING", "0"
            ) == "1":

                from dialogue_gesture_timing_engine import (
                    DialogueGestureTimingEngine
                )

                dialogue_timing = DialogueGestureTimingEngine.evaluate(
                    natural_sample_time,
                    duration,
                    dialogue,
                    context=mapping["context"],
                    role=role,
                    strength=strength
                )

                natural_sample_time = dialogue_timing["adjusted_time"]

            natural_motion = NaturalGestureMotionEngine.evaluate(
                natural_sample_time,
                duration
            )

            gesture_name = mapping["selected_gesture"]

            shoulder, elbow, wrist, frequency, amplitude = (
                self.gestures.library.GESTURES[gesture_name]
            )

            targets = {
                "shoulder": shoulder,
                "elbow": elbow,
                "wrist": wrist
            }

            for side in ("Left", "Right"):

                sign = -1.0 if side == "Left" else 1.0

                wrist_offset = WristExpressionEngine.evaluate(
                    gesture_name,
                    natural_motion["progress"],
                    strength=min(
                        1.0,
                        mapping["strength"]
                        * natural_expression["wrist_expression"]
                    ),
                    side=side
                )

                for joint in ("shoulder", "elbow", "wrist"):

                    key = f"{side}_{joint}"

                    if gesture_name in ("wave", "goodbye_wave"):
                        base = offsets[key]
                    else:
                        x, y, z = targets[joint]

                        base = tuple(
                            math.radians(value)
                            * mapping["strength"]
                            for value in (x, y * sign, z * sign)
                        )

                    weight = natural_motion[f"{joint}_weight"]

                    # Existing emotional intensity is applied later.
                    # Avoid applying it twice.
                    emotional_gain = (
                        math.sqrt(emotion_profile["gesture_intensity"])
                        if emotion_profile is not None
                        else 1.0
                    )

                    gain = (
                        natural_expression["amplitude"]
                        / emotional_gain
                    )

                    rotation = tuple(
                        value * weight * gain
                        for value in base
                    )

                    if joint == "wrist":

                        rotation = tuple(
                            a + b
                            for a, b in zip(rotation, wrist_offset)
                        )

                    limit = self.gestures.library.LIMITS[joint]

                    offsets[key] = tuple(
                        max(-limit, min(limit, value))
                        for value in rotation
                    )

        # Expressive forward speaking gestures.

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

        emotional_enabled = (
            emotion_profile is not None
            and self.profile.enabled("gestures")
        )

        if emotional_enabled:

            for channel in EmotionGestureProfile.CHANNELS:

                value = emotion_profile[channel]

                if (
                    not math.isfinite(value)
                    or not 0.5 <= value <= 1.5
                ):
                    raise ValueError(
                        "Invalid emotional gesture multiplier"
                    )

        if (
            os.getenv(
                "TOONFORGE_NATURAL_MOVEMENT_ASYMMETRY", "0"
            ) == "1"
            and self.profile.enabled("gestures")
        ):
            from natural_movement_asymmetry_engine import (
                NaturalMovementAsymmetryEngine
            )

            asymmetry_progress = (
                natural_motion["progress"]
                if natural_motion is not None
                else active_time / duration
            )

            style = dict(style)

            style["weights"] = NaturalMovementAsymmetryEngine.evaluate(
                weights=style["weights"],
                progress=asymmetry_progress,
                personality=self.profile.type,
                gesture=mapping["selected_gesture"],
                role=role,
                strength=strength
            )

            style["effective_weights"] = {
                side: weight * style["gesture_strength"]
                for side, weight in style["weights"].items()
            }

        emphasis = {
            "shoulder": 1.0,
            "elbow": 1.0,
            "wrist": 1.0,
            "torso": 1.0
        }

        if (
            os.getenv(
                "TOONFORGE_EMOTIONAL_MOVEMENT_EMPHASIS", "0"
            ) == "1"
            and emotional_enabled
        ):
            from emotional_movement_emphasis_engine import (
                EmotionalMovementEmphasisEngine
            )

            emphasis_progress = (
                natural_motion["progress"]
                if natural_motion is not None
                else active_time / duration
            )

            emphasis = EmotionalMovementEmphasisEngine.evaluate(
                progress=emphasis_progress,
                emotion_profile=emotion_profile,
                role=role,
                strength=strength
            )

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

            if emotional_enabled:

                emotional_weight = weight

                if style["weights"]["Left"] != style["weights"]["Right"]:

                    dominant = max(style["weights"].values())

                    if weight < dominant:

                        emotional_weight = max(
                            0.0,
                            min(
                                1.0,
                                dominant - (
                                    dominant - weight
                                ) * emotion_profile["asymmetry"]
                            )
                        )

                result = EmotionalArmPoseEngine.evaluate(
                    joint,
                    baseline=rest[controller.name],
                    offset=tuple(
                        value
                        * scale
                        * emotional_weight
                        * state["envelope"]
                        * emphasis[joint]
                        for value in offsets[key]
                    ),
                    profile=emotion_profile
                )

                rotations[controller.name] = tuple(
                    max(-limit, min(limit, value))
                    for value in result["rotation"]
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
            "torso_rotation": (
                tuple(
                    max(
                        -limit,
                        min(
                            limit,
                            value
                            * emotion_profile["torso_expression"]
                            * emphasis["torso"]
                        )
                    )
                    for value, limit in zip(
                        posture["rotation"],
                        PostureCompensationEngine.LIMITS
                    )
                )
                if emotional_enabled
                else posture["rotation"]
            ),
            "natural_motion": natural_motion,
            "natural_expression": natural_expression,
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
