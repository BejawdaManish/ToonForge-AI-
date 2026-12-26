from emotional_animation_config import EmotionalAnimationConfig

import bpy
import math
import os

from intelligent_blink_engine import IntelligentBlinkEngine
from facial_micro_expression_engine import FacialMicroExpressionEngine
from conversational_facial_reaction_engine import ConversationalFacialReactionEngine

from emotional_eyebrow_motion_engine import (
    EmotionalEyebrowMotionEngine
)

from adaptive_gesture_engine import measure_proportions

from personality_gesture_engine import PersonalityGestureEngine
from natural_gesture_engine import NaturalGestureEngine
from trajectory_smoothing_engine import TrajectorySmoothingEngine
from personality_head_motion_engine import PersonalityHeadMotion
from personality_facial_engine import PersonalityFacialEngine
from personality_reaction_engine import PersonalityReactionEngine

from universal_facial_engine import (
    EMOTIONS,
    NEUTRAL,
    apply_expression,
    blink_at,
    insert_face_keyframes
)

from universal_lipsync_engine import apply_mouth
from expressive_lipsync_engine import ExpressiveLipSyncEngine

from dialogue_sync_engine import (
    animate_dialogue,
    get_speaker_pose
)

from unified_animation_engine import (
    prepare_gesture_rig,
    facial_snapshot,
    snapshot_error
)

TOLERANCE = 0.0001

FACIAL_MOTIONS = {
    "talking": "neutral",
    "neutral": "neutral",
    "idle": "neutral",
    "listen_neutral": "neutral",
    "listen_happy": "happy",
    "listen_confused": "confused",
    "listen_defensive": "surprised",
    "listen_surprised": "surprised",
    "listen_sad": "sad"
}


def mix(base, target, weight):

    return tuple(
        a * (1.0 - weight) + b * weight
        for a, b in zip(base, target)
    )


def check_values(actual, expected, label):

    actual = tuple(actual)
    expected = tuple(expected)

    if len(actual) != len(expected):

        raise RuntimeError(f"Channel mismatch: {label}")

    if not all(math.isfinite(v) for v in actual):

        raise RuntimeError(f"Invalid values: {label}")

    error = max(
        abs(a - b)
        for a, b in zip(actual, expected)
    )

    if error > TOLERANCE:

        raise RuntimeError(
            f"Verification failed: {label}, error={error}"
        )

    return error


def animate_personality(
    scene,
    rig,
    face,
    mouth_rig,
    manifest,
    timeline,
    cues,
    speaker,
    profile,
    natural_pose=False,
    smooth_transitions=False,
    natural_body_language=False,
    actor=None,
    emotion_gestures=False,
    emotion_actors=None,
    speech_intensity_profile=None
):

    if type(emotion_gestures) is not bool:
        raise ValueError("Invalid emotional gesture flag")


    from emotional_upper_body_posture_engine import (
        EmotionalUpperBodyPostureEngine
    )

    emotion_posture = (
        EmotionalAnimationConfig().enabled("posture")
        and actor is not None
        and natural_body_language
    )

    emotional_engine = None

    if emotion_gestures or emotion_posture:

        if actor is None or not natural_body_language:
            raise ValueError(
                "Emotional gestures require natural body language"
            )

        from unified_emotion_movement_engine import (
            UnifiedEmotionMovementEngine
        )

        if emotion_actors is None:
            raise ValueError("Missing emotional actor registry")

        emotional_engine = UnifiedEmotionMovementEngine(
            emotion_actors,
            timeline
        )

    fps = manifest["fps"]
    total = manifest["total_frames"]

    scene.frame_start = 1
    scene.frame_end = total
    scene.render.fps = fps
    scene.render.fps_base = 1.0

    scene.frame_set(1)

    gesture_rig = prepare_gesture_rig(rig)

    body_engine = None
    body_timeline = None

    if natural_body_language:

        from adaptive_context_gesture_engine import (
            AdaptiveContextGestureEngine
        )

        from body_controller_engine import (
            build_body_controllers
        )

        from unified_personality_body_language_engine import (
            UnifiedPersonalityBodyLanguageEngine
        )

        from body_language_timeline_engine import (
            BodyLanguageTimelineEngine
        )

        body_timeline = BodyLanguageTimelineEngine(
            timeline, speaker
        )

        gestures = AdaptiveContextGestureEngine(
            rig, profile
        )

        build_body_controllers(
            scene,
            rig,
            actor=actor
        )

        body_engine = UnifiedPersonalityBodyLanguageEngine(
            rig, profile, gestures
        )

        body_engine.reset()

    elif natural_pose:

        gestures = NaturalGestureEngine(
            gesture_rig,
            profile
        )

    else:

        proportions = measure_proportions(gesture_rig)

        gestures = PersonalityGestureEngine(
            gesture_rig,
            proportions,
            profile
        )

    head_motion = PersonalityHeadMotion(
        rig,
        profile
    )

    facial = PersonalityFacialEngine(
        face,
        profile
    )

    story = {
        "dialogue": [
            {
                "speaker": line["speaker"],
                "emotion": line.get("emotion", "neutral")
            }
            for line in timeline
        ]
    }

    reactions = PersonalityReactionEngine(
        profile,
        speaker,
        story,
        timeline
    )

    natural_reactions = None
    natural_reaction_frames = 0
    natural_nod_frames = 0

    if (
        os.getenv("TOONFORGE_NATURAL_REACTIONS", "0") == "1"
        and body_engine is not None
    ):

        from production_natural_reaction_engine import (
            ProductionNaturalReactionEngine
        )

        natural_reactions = ProductionNaturalReactionEngine(
            profile,
            speaker,
            story,
            timeline,
            emotional_enabled=(
                os.getenv(
                    "TOONFORGE_EMOTIONAL_REACTIONS",
                    os.getenv("TOONFORGE_EMOTIONAL_ANIMATION", "0")
                ) == "1"
            )
        )

    head = rig["head"]
    root = rig["root"]

    controls = gestures.controls


    standing_engine = None

    if (
        actor is not None
        and actor.get("full_body_assembled")
        and natural_pose
    ):

        from personality_standing_engine import (
            PersonalityStandingEngine
        )

        standing_engine = PersonalityStandingEngine(
            rig,
            actor["character_id"]
        )

    arm_relaxation = None

    relaxation_enabled = (
        os.environ.get("TOONFORGE_NATURAL_ARM_RELAXATION", "0") == "1"
    )

    if (
        relaxation_enabled
        and body_engine is not None
        and standing_engine is not None
    ):

        from natural_arm_relaxation_engine import (
            NaturalArmRelaxationEngine
        )

        arm_relaxation = NaturalArmRelaxationEngine(
            rig,
            actor["character_id"]
        )

    natural_shoulders_enabled = (
        os.environ.get("TOONFORGE_NATURAL_SHOULDERS", "0") == "1"
        and body_engine is not None
        and standing_engine is not None
    )

    if natural_shoulders_enabled:

        from emotional_shoulder_motion_engine import (
            EmotionalShoulderMotionEngine
        )

        from shoulder_torso_coordination_engine import (
            ShoulderTorsoCoordinationEngine
        )

        shoulder_overlay_frames = 0

    # Keep legacy gesture controllers unchanged.
    smoothing_controls = list(controls)

    if body_engine is not None:

        smoothing_controls.append(
            rig["torso"]
        )

    trajectory_class = TrajectorySmoothingEngine

    if os.environ.get(
        "TOONFORGE_ADAPTIVE_TRAJECTORY_SMOOTHING", "0"
    ) == "1":

        from adaptive_trajectory_smoothing_engine import (
            AdaptiveTrajectorySmoothingEngine
        )

        trajectory_class = AdaptiveTrajectorySmoothingEngine

    trajectory_engine = (
        trajectory_class(
            fps=fps,
            motion_speed=profile.motion_speed
        )
        if smooth_transitions
        else None
    )

    gesture_tracks = {
        obj.name: []
        for obj in smoothing_controls
    }

    transition_count = 0
    previous_state = None

    mouth = mouth_rig["controller"]

    blink_offset = 0.0 if speaker == "A" else 0.65

    from emotional_lipsync_config import EmotionalLipSyncConfig

    emotional_lipsync = EmotionalLipSyncConfig.enabled()

    from audio_speech_intensity_engine import (
        AudioSpeechIntensityEngine
    )

    expressive_lipsync = (
        (
            os.environ.get(
                "TOONFORGE_EXPRESSIVE_LIPSYNC", "0"
            ) == "1"
            or emotional_lipsync
        )
        and profile.enabled("lip_sync")
    )

    expressive_mouth_expected = {}

    intelligent_blink = None

    if (
        os.environ.get(
            "TOONFORGE_INTELLIGENT_BLINKING", "0"
        ) == "1"
        and profile.enabled("blinking")
    ):

        blink_seed = sum(
            (index + 1) * ord(char)
            for index, char in enumerate(str(speaker))
        )

        intelligent_blink = IntelligentBlinkEngine(
            profile.type,
            seed=blink_seed
        )

    counts = {
        "speaker": 0,
        "listener": 0,
        "idle": 0
    }

    expected = {}

    head_keyframes = 0
    gesture_keyframes = 0
    torso_keyframes = 0
    facial_frames = 0
    facial_preservation_checks = 0
    blink_frames = 0

    print("STAGE 1: PERSONALITY LIP SYNC")

    if profile.enabled("lip_sync"):

        animate_dialogue(
            scene,
            mouth_rig,
            manifest,
            timeline,
            cues,
            speaker
        )

    else:

        for frame in range(1, total + 1):

            scene.frame_set(frame)

            apply_mouth(
                mouth_rig,
                width=1.0,
                opening=1.0
            )

            if not mouth.keyframe_insert(
                data_path="scale",
                frame=frame
            ):

                raise RuntimeError("Mouth keyframe failed")

    print("STAGE 2: PERSONALITY ANIMATION")

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        t = (frame - 1) / fps

        state = reactions.evaluate(t)

        natural_reaction = (
            natural_reactions.evaluate(t)
            if natural_reactions is not None
            else None
        )

        role = state["role"]
        motion = state["motion"]
        weight = state["weight"]
        local_time = state["local_time"]

        counts[role] += 1

        mouth_before = tuple(mouth.scale)

        root_before = root.matrix_world.copy()

        # Facial animation.

        emotion = FACIAL_MOTIONS.get(
            motion,
            motion
        )

        if expressive_lipsync:

            base_pose = get_speaker_pose(
                cues,
                speaker,
                t,
                adaptive=emotional_lipsync
            )

            speaking_now = any(
                line["speaker"] == speaker
                and line["start"] <= t < line["end"]
                for line in timeline
            )

            expressive_pose = ExpressiveLipSyncEngine.evaluate(
                pose=base_pose,
                personality=profile.type,
                time=t,
                emotion=emotion,
                strength=min(
                    1.0,
                    max(0.0, profile.facial_intensity)
                ),
                speaking=speaking_now,
                phase_offset=blink_offset,
                audio_intensity=(
                    AudioSpeechIntensityEngine.sample(
                        speech_intensity_profile, t
                    )
                    if emotional_lipsync
                    and speaking_now
                    and speech_intensity_profile is not None
                    else None
                ),
                emotional_lipsync=emotional_lipsync
            )

            if emotional_lipsync:

                from speech_pause_protection_engine import (
                    SpeechPauseProtectionEngine
                )

                expressive_pose = SpeechPauseProtectionEngine.evaluate(
                    pose=expressive_pose,
                    cues=cues,
                    timeline=timeline,
                    speaker=speaker,
                    time=t,
                    personality=profile.type,
                    emotion=emotion
                )

            apply_mouth(
                mouth_rig,
                width=expressive_pose[0],
                opening=expressive_pose[1]
            )

            if not mouth.keyframe_insert(
                data_path="scale",
                frame=frame
            ):
                raise RuntimeError(
                    "Expressive mouth keyframe failed"
                )

            expressive_mouth_expected[frame] = expressive_pose

            mouth_before = tuple(mouth.scale)

        config = EMOTIONS.get(
            emotion,
            NEUTRAL
        )

        expression = facial.apply_config(
            config,
            t + blink_offset,
            strength=weight
        )

        if intelligent_blink is not None:

            blink = intelligent_blink.evaluate(
                t,
                role=role,
                emotion=emotion
            )

            apply_expression(
                face,
                expression,
                blink
            )

        else:

            blink = (
                blink_at(t + blink_offset)
                if profile.enabled("blinking")
                else 1.0
            )

        if (
            os.environ.get(
                "TOONFORGE_EMOTIONAL_EYEBROWS", "0"
            ) == "1"
            and profile.enabled("facial_expressions")
            and role != "idle"
        ):

            eyebrow_emotion = (
                "talking"
                if role == "speaker" and emotion == "neutral"
                else emotion
            )

            expression = EmotionalEyebrowMotionEngine.evaluate(
                config=expression,
                emotion=eyebrow_emotion,
                personality=profile.type,
                elapsed=max(0.0, local_time),
                strength=min(
                    1.0,
                    max(0.0, weight * profile.facial_intensity)
                )
            )

            apply_expression(
                face,
                expression,
                blink
            )

        if (
            os.environ.get(
                "TOONFORGE_FACIAL_MICRO_EXPRESSIONS", "0"
            ) == "1"
            and profile.enabled("facial_expressions")
        ):

            expression = FacialMicroExpressionEngine.evaluate(
                config=expression,
                personality=profile.type,
                time=t,
                role=role,
                emotion=emotion,
                blink=blink,
                strength=min(
                    1.0,
                    max(0.0, profile.facial_intensity)
                ),
                phase_offset=blink_offset
            )

            apply_expression(
                face,
                expression,
                blink
            )

        if (
            os.environ.get(
                "TOONFORGE_CONVERSATIONAL_FACIAL_REACTIONS", "0"
            ) == "1"
            and profile.enabled("facial_expressions")
            and role != "idle"
            and (
                role != "listener"
                or profile.enabled("listener_reactions")
            )
        ):

            expression = ConversationalFacialReactionEngine.evaluate(
                config=expression,
                personality=profile.type,
                role=role,
                emotion=emotion,
                elapsed=max(0.0, local_time),
                weight=min(
                    1.0,
                    max(
                        0.0,
                        weight * profile.facial_intensity
                    )
                ),
                blink=blink
            )

            apply_expression(
                face,
                expression,
                blink
            )

        if blink < 0.8:

            blink_frames += 1

        insert_face_keyframes(
            face,
            frame
        )

        facial_frames += 1

        check_values(
            mouth.scale,
            mouth_before,
            "Facial mouth preservation"
        )

        before = facial_snapshot(
            face,
            mouth_rig
        )

        # Unified body language.

        if body_engine is not None:

            body_state = body_timeline.evaluate(t)

            emotional_profile = None
            posture_profile = None

            if emotional_engine is not None:

                emotional_state = emotional_engine.evaluate(
                    speaker,
                    t
                )

                if emotion_gestures:

                    emotional_profile = emotional_state[
                        "emotion_gesture_profile"
                    ]

                if emotion_posture:

                    posture_profile = emotional_state[
                        "emotion_posture_profile"
                    ]

            if body_state["role"] == "idle":

                body_engine.reset()
                body_engine.emotional_clock.reset()
                body_engine.emotional_event = None

            else:

                settings = {
                    "role": body_state["role"],
                    "base_duration": body_state["duration"],
                    "strength": body_state["strength"],
                    "emotion_profile": emotional_profile
                }

                if (
                    actor is not None
                    and body_state["role"] == "speaker"
                    and os.getenv(
                        "TOONFORGE_INTERACTION_GESTURES", "0"
                    ) == "1"
                ):

                    settings["preferred_side"] = actor.get(
                        "interaction_gesture_side", "right"
                    )

                settings["emotional_event"] = (
                    body_state["role"],
                    body_state["dialogue"],
                    round(t - body_state["local_time"], 6)
                )

                initial = body_engine.evaluate(
                    body_state["dialogue"],
                    0.0,
                    **settings
                )

                effective_duration = (
                    initial["duration"]
                    + initial["reaction_delay"]
                )

                progress = min(
                    1.0,
                    body_state["local_time"]
                    / body_state["duration"]
                )

                body_result = body_engine.apply(
                    body_state["dialogue"],
                    progress * effective_duration,
                    advance_emotional_clock=True,
                    **settings
                )

            if (
                natural_reactions is not None
                and body_state["role"] == "listener"
            ):

                rig["torso"].rotation_euler = (
                    natural_reaction["torso_rotation"]
                )

            if arm_relaxation is not None:

                relaxation_role = body_state["role"]

                if relaxation_role == "idle":

                    relaxation_envelope = 0.0

                    relaxation_weights = {
                        "Left": 0.0,
                        "Right": 0.0
                    }

                else:

                    relaxation_envelope = (
                        body_result["envelope"]
                        if profile.enabled("gestures")
                        else 0.0
                    )

                    relaxation_weights = body_result["arm_weights"]

                arm_relaxation.apply_conversation(
                    role=relaxation_role,
                    envelope=relaxation_envelope,
                    arm_weights=relaxation_weights,
                    emotion_profile=emotional_profile
                )

            if actor is not None:

                for side, finger_rig in actor.get(
                    "finger_rigs", {}
                ).items():

                    if body_state["role"] == "idle":

                        gesture_name = "idle"
                        finger_strength = 0.0
                        gesture_progress = None
                        finger_expression = 1.0

                    else:

                        gesture_name = body_result["gesture"]

                        natural_motion = body_result.get(
                            "natural_motion"
                        )

                        natural_expression = body_result.get(
                            "natural_expression"
                        )

                        gesture_progress = (
                            natural_motion["progress"]
                            if natural_motion is not None
                            else None
                        )

                        finger_expression = (
                            natural_expression["finger_expression"]
                            if natural_expression is not None
                            else 1.0
                        )

                        finger_strength = (
                            body_result["envelope"]
                            * body_result["arm_weights"][side]
                            * body_state["strength"]
                            * profile.gesture_intensity
                        )

                        if not profile.enabled("gestures"):
                            finger_strength = 0.0

                    finger_rig.apply_gesture(
                        gesture_name,
                        strength=finger_strength,
                        frame=frame,
                        fps=fps,
                        gesture_progress=gesture_progress,
                        finger_expression=finger_expression,
                        motion_personality=profile.type,
                        personality=(
                            profile.type
                            if os.getenv(
                                "TOONFORGE_NATURAL_HAND_POSTURE", "0"
                            ) == "1"
                            else None
                        ),
                        hand_openness=(
                            emotional_profile["hand_openness"]
                            if emotional_profile is not None
                            and profile.enabled("gestures")
                            else 1.0
                        )
                    )

        else:

            # Personality gestures.

            gestures.apply("idle", t)

            idle_rotations = {
                obj.name: tuple(obj.rotation_euler)
                for obj in controls
            }

            if role != "idle":

                gesture = (
                    "talking"
                    if motion == "neutral"
                    else motion
                )

                gestures.apply(
                    gesture,
                    local_time
                )

                for obj in controls:

                    obj.rotation_euler = mix(
                        idle_rotations[obj.name],
                        tuple(obj.rotation_euler),
                        weight
                    )



        # Advanced standing posture overlay.
        # Natural arm relaxation owns the arm resting pose
        # when enabled. Avoid overwriting it with legacy poses.

        if standing_engine is not None and arm_relaxation is None:

            config = standing_engine.evaluate()

            if emotion_posture and posture_profile is not None:

                config["strength"] = min(
                    1.0,
                    config["strength"]
                    * posture_profile["standing_strength_multiplier"]
                )

                config["asymmetry"] = max(
                    -1.0,
                    min(
                        1.0,
                        config["asymmetry"]
                        * posture_profile["standing_asymmetry_multiplier"]
                    )
                )

            standing_pose = (
                standing_engine.engine.get_standing_pose(
                    strength=config["strength"],
                    asymmetry=config["asymmetry"]
                )
            )

            blend = 1.0 if role == "idle" else 0.20

            if body_engine is not None:

                if body_state["role"] == "idle":
                    blend = 1.0
                else:
                    blend = 0.35 * (
                        1.0 - max(
                            0.0,
                            min(1.0, body_result["envelope"])
                        )
                    )

            for obj in controls:

                target = standing_pose.get(obj.name)

                if target is not None:

                    obj.rotation_euler = mix(
                        tuple(obj.rotation_euler),
                        target,
                        blend
                    )

        if (
            emotion_posture
            and body_engine is not None
            and posture_profile is not None
        ):

            posture_result = EmotionalUpperBodyPostureEngine.evaluate(
                tuple(rig["torso"].rotation_euler),
                tuple(rig["arms"]["Left"].rotation_euler),
                tuple(rig["arms"]["Right"].rotation_euler),
                profile=posture_profile
            )

            rig["torso"].rotation_euler = (
                posture_result["torso_rotation"]
            )

            for side in ("Left", "Right"):

                shoulder = rig["arms"][side]

                posture_blend = (
                    0.25
                    if body_state["role"] == "speaker"
                    else 1.0
                )

                if os.getenv(
                    "TOONFORGE_REFINED_SHOULDERS", "0"
                ) == "1":

                    activity = 0.0

                    if (
                        body_state["role"] != "idle"
                        and profile.enabled("gestures")
                    ):

                        activity = max(
                            0.0,
                            min(
                                1.0,
                                body_result["envelope"]
                                * body_result["arm_weights"][side]
                            )
                        )

                    posture_blend *= (
                        0.75 * (1.0 - activity)
                    )

                shoulder.rotation_euler = mix(
                    tuple(shoulder.rotation_euler),
                    posture_result[side.lower() + "_shoulder"],
                    posture_blend
                )

        # Natural shoulder movement overlay.

        if natural_shoulders_enabled:

            shoulder_role = body_state["role"]

            torso_rotation = tuple(
                rig["torso"].rotation_euler
            )

            for side in ("Left", "Right"):

                activity = 0.0

                if (
                    shoulder_role != "idle"
                    and profile.enabled("gestures")
                ):

                    activity = max(
                        0.0,
                        min(
                            1.0,
                            body_result["envelope"]
                            * body_result["arm_weights"][side]
                        )
                    )

                shoulder = rig["arms"][side]

                shoulder_motion = (
                    EmotionalShoulderMotionEngine.evaluate(
                        profile.type,
                        t,
                        role=shoulder_role,
                        strength=1.0,
                        gesture_activity=0.0,
                        side=side,
                        emotion_profile=emotional_profile
                    )
                )

                coordinated = (
                    ShoulderTorsoCoordinationEngine.evaluate(
                        torso_rotation,
                        tuple(shoulder.rotation_euler),
                        shoulder_motion["offset"],
                        role=shoulder_role,
                        side=side,
                        gesture_activity=activity
                    )
                )

                shoulder.rotation_euler = (
                    coordinated["rotation"]
                )

            shoulder_overlay_frames += 1

        if (
            natural_reaction is not None
            and natural_reaction["active"]
        ):

            for side in ("Left", "Right"):

                shoulder = rig["arms"][side]

                baseline = tuple(
                    shoulder.rotation_euler
                )

                offset = natural_reaction[
                    "shoulder_rotations"
                ][side]

                activity = 0.0

                if (
                    body_state["role"] != "idle"
                    and profile.enabled("gestures")
                ):

                    activity = max(
                        0.0,
                        min(
                            1.0,
                            body_result["envelope"]
                            * body_result["arm_weights"][side]
                        )
                    )

                clearance = 1.0 - activity

                clearance = clearance ** 2 * (
                    3.0 - 2.0 * clearance
                )

                offset = tuple(
                    value * clearance * 0.85
                    for value in offset
                )

                shoulder.rotation_euler = tuple(
                    max(
                        -max(1.4, abs(a)),
                        min(max(1.4, abs(a)), a + b)
                    )
                    for a, b in zip(baseline, offset)
                )

            natural_reaction_frames += 1

        # Collect raw gesture trajectories.

        if trajectory_engine is not None:

            current_state = (
                (
                    body_state["role"],
                    body_state["line_index"]
                )
                if body_engine is not None
                else (role, motion)
            )

            if (
                previous_state is not None
                and current_state != previous_state
            ):
                transition_count += 1

            previous_state = current_state

            for obj in smoothing_controls:

                gesture_tracks[obj.name].append(
                    tuple(obj.rotation_euler)
                )

        # Personality head movement.

        idle_head = head_motion.apply(
            "idle",
            t
        )

        if (
            natural_reactions is not None
            and role != "speaker"
        ):

            offset = (
                natural_reaction["head_rotation"]
                if profile.enabled("head_motion")
                else (0.0, 0.0, 0.0)
            )

            head.rotation_euler = tuple(
                a + b
                for a, b in zip(idle_head, offset)
            )

            if any(abs(v) > 1e-8 for v in offset):
                natural_nod_frames += 1

        elif role != "idle":

            target_head = head_motion.apply(
                motion,
                local_time
            )

            head.rotation_euler = mix(
                idle_head,
                target_head,
                weight
            )

        bpy.context.view_layer.update()

        after = facial_snapshot(
            face,
            mouth_rig
        )

        if snapshot_error(before, after) > TOLERANCE:

            raise RuntimeError(
                f"Facial interference at frame {frame}"
            )

        facial_preservation_checks += len(before)

        root_error = max(
            abs(
                root_before[r][c]
                - root.matrix_world[r][c]
            )
            for r in range(4)
            for c in range(4)
        )

        if root_error > TOLERANCE:

            raise RuntimeError(
                f"Root movement at frame {frame}"
            )

        rotations = {}

        for obj in [head, *controls]:

            rotation = tuple(obj.rotation_euler)

            if not all(math.isfinite(v) for v in rotation):

                raise RuntimeError("Invalid joint rotation")

            rotations[obj.name] = rotation

            if not obj.keyframe_insert(
                data_path="rotation_euler",
                frame=frame
            ):

                raise RuntimeError(
                    f"Keyframe failed: {obj.name}"
                )

            if obj == head:

                head_keyframes += 1

            else:

                gesture_keyframes += 1

        if body_engine is not None:

            torso = rig["torso"]

            rotations[torso.name] = tuple(
                torso.rotation_euler
            )

            if not torso.keyframe_insert(
                data_path="rotation_euler",
                frame=frame
            ):
                raise RuntimeError("Torso keyframe failed")

            torso_keyframes += 1

        expected[frame] = {
            "rotations": rotations,
            "expression": expression,
            "blink": blink
        }

    # Offline trajectory smoothing.

    smoothed_samples = 0

    if trajectory_engine is not None:

        print("STAGE 2B: TRAJECTORY SMOOTHING")

        smoothed_tracks = (
            trajectory_engine.smooth_tracks(
                gesture_tracks
            )
        )

        secondary_motion_enabled = (
            os.environ.get(
                "TOONFORGE_SECONDARY_BODY_MOTION", "0"
            ) == "1"
        )

        if secondary_motion_enabled:

            from secondary_body_motion_engine import (
                SecondaryBodyMotionEngine
            )

            secondary_tracks = 0

            for obj in smoothing_controls:

                name = obj.name.lower()

                joint = next(
                    (
                        value
                        for value in ("shoulder", "elbow", "wrist")
                        if value in name
                    ),
                    None
                )

                if joint is None:
                    continue

                smoothed_tracks[obj.name] = (
                    SecondaryBodyMotionEngine.refine(
                        smoothed_tracks[obj.name],
                        fps,
                        joint,
                        profile.type
                    )
                )

                secondary_tracks += 1

            print(
                "SECONDARY MOTION TRACKS:",
                secondary_tracks
            )

        anticipation_enabled = (
            os.environ.get(
                "TOONFORGE_ANTICIPATION_FOLLOW_THROUGH", "0"
            ) == "1"
        )

        if anticipation_enabled:

            from anticipation_follow_through_engine import (
                AnticipationFollowThroughEngine
            )

            anticipation_tracks = 0

            for obj in smoothing_controls:

                name = obj.name.lower()

                joint = next(
                    (
                        value
                        for value in ("shoulder", "elbow", "wrist")
                        if value in name
                    ),
                    None
                )

                if joint is None:
                    continue

                smoothed_tracks[obj.name] = (
                    AnticipationFollowThroughEngine.refine(
                        smoothed_tracks[obj.name],
                        fps,
                        joint
                    )
                )

                anticipation_tracks += 1

            print(
                "ANTICIPATION FOLLOW-THROUGH TRACKS:",
                anticipation_tracks
            )

        if os.getenv(
            "TOONFORGE_WHOLE_BODY_ANIMATION_POLISH", "0"
        ) == "1":

            from whole_body_animation_polish_engine import (
                WholeBodyAnimationPolishEngine
            )

            smoothed_tracks = (
                WholeBodyAnimationPolishEngine.refine(
                    gesture_tracks,
                    smoothed_tracks,
                    fps
                )
            )

            print(
                "WHOLE BODY POLISHED TRACKS:",
                len(smoothed_tracks)
            )

        cross_controller_enabled = (
            os.environ.get(
                "TOONFORGE_CROSS_CONTROLLER_SYNCHRONIZATION", "0"
            ) == "1"
        )

        if cross_controller_enabled:

            from cross_controller_synchronization_engine import (
                CrossControllerSynchronizationEngine
            )

            smoothed_tracks = (
                CrossControllerSynchronizationEngine.refine(
                    gesture_tracks,
                    smoothed_tracks
                )
            )

            print(
                "CROSS-CONTROLLER SYNCHRONIZED TRACKS:",
                len(smoothed_tracks)
            )

        for frame in range(1, total + 1):

            scene.frame_set(frame)

            for obj in smoothing_controls:

                rotation = smoothed_tracks[
                    obj.name
                ][frame - 1]

                original_rotation = gesture_tracks[
                    obj.name
                ][frame - 1]

                if max(
                    abs(a - b)
                    for a, b in zip(
                        rotation,
                        original_rotation
                    )
                ) > 1e-6:

                    smoothed_samples += 1

                obj.rotation_euler = rotation

                if not obj.keyframe_insert(
                    data_path="rotation_euler",
                    frame=frame
                ):

                    raise RuntimeError(
                        f"Smooth keyframe failed: {obj.name}"
                    )

                expected[frame]["rotations"][
                    obj.name
                ] = rotation

        bpy.context.view_layer.update()

        print("SMOOTHED SAMPLES:", smoothed_samples)

    print("STAGE 3: PERSONALITY PLAYBACK VERIFICATION")

    playback_checks = 0
    mouth_checks = 0
    eye_checks = 0
    brow_checks = 0
    maximum_error = 0.0

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        t = (frame - 1) / fps

        target = expected[frame]

        if body_engine is not None:

            torso = rig["torso"]

            error = check_values(
                torso.rotation_euler,
                target["rotations"][torso.name],
                "Torso playback"
            )

            maximum_error = max(
                maximum_error, error
            )

            playback_checks += 1

        for obj in [head, *controls]:

            error = check_values(
                obj.rotation_euler,
                target["rotations"][obj.name],
                obj.name
            )

            maximum_error = max(
                maximum_error,
                error
            )

            playback_checks += 1

        expected_mouth = (
            get_speaker_pose(cues, speaker, t)
            if profile.enabled("lip_sync")
            else (1.0, 1.0)
        )

        if expressive_lipsync:

            expected_mouth = expressive_mouth_expected[frame]

        check_values(
            (mouth.scale.x, mouth.scale.z),
            expected_mouth,
            "Lip sync"
        )

        mouth_checks += 1

        expression = target["expression"]

        expected_eye = max(
            0.05,
            expression[0] * target["blink"]
        )

        for index, side in enumerate(("Left", "Right")):

            eye = face["eyes"][side]["controller"]

            check_values(
                (eye.scale.z,),
                (expected_eye,),
                f"Eye {side}"
            )

            eye_checks += 1

            brow_data = face["brows"][side]

            brow = brow_data["controller"]

            expected_rotation = math.radians(
                expression[index + 1]
            )

            expected_height = (
                brow_data["location"].z
                + expression[index + 3]
                * face["lift_scale"]
            )

            check_values(
                (
                    brow.rotation_euler.y,
                    brow.location.z
                ),
                (
                    expected_rotation,
                    expected_height
                ),
                f"Brow {side}"
            )

            brow_checks += 2

    scene.frame_set(1)

    scene["personality_animation"] = True
    scene["natural_body_language"] = bool(natural_body_language)
    scene["natural_pose_animation"] = bool(natural_pose)
    scene["smooth_transition_animation"] = bool(smooth_transitions)
    scene["personality_type"] = profile.type

    statistics = {
        "natural_pose": bool(natural_pose),
        "natural_body_language": bool(natural_body_language),
        "torso_keyframes": torso_keyframes,
        "smooth_transitions": bool(smooth_transitions),
        "transition_statistics": (
            {
                "transitions": transition_count,
                "interruptions": 0,
                "blended_frames": total,
                "total_frames": total,
                "smoothed_samples": smoothed_samples,
                "smoothed_controllers": len(
                    smoothing_controls
                ),
                "method": trajectory_engine.statistics().get(
                    "method", "offline_gaussian"
                ),
                "settings": trajectory_engine.statistics()
            }
            if trajectory_engine is not None
            else {}
        ),
        "frames": total,
        "speaker_frames": counts["speaker"],
        "listener_frames": counts["listener"],
        "idle_frames": counts["idle"],
        "natural_reactions_enabled":
            natural_reactions is not None,
        "natural_reaction_frames":
            natural_reaction_frames,
        "natural_nod_frames":
            natural_nod_frames,
        "head_keyframes": head_keyframes,
        "gesture_keyframes": gesture_keyframes,
        "facial_frames": facial_frames,
        "facial_preservation_checks":
            facial_preservation_checks,
        "playback_checks": playback_checks,
        "mouth_checks": mouth_checks,
        "eye_checks": eye_checks,
        "brow_checks": brow_checks,
        "blink_frames": blink_frames,
        "maximum_playback_error": maximum_error
    }

    print("UNIFIED PERSONALITY RESULTS")

    for key, value in statistics.items():

        print(key.upper(), ":", value)

    print("TOONFORGE UNIFIED PERSONALITY SUCCESS")

    statistics["expressive_mouth_expected"] = (
        expressive_mouth_expected
        if expressive_lipsync
        else {}
    )

    return statistics
