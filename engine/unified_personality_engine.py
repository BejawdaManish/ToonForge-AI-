from emotional_animation_config import EmotionalAnimationConfig

import bpy
import math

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
    blink_at,
    insert_face_keyframes
)

from universal_lipsync_engine import apply_mouth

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
    emotion_actors=None
):

    if type(emotion_gestures) is not bool:
        raise ValueError("Invalid emotional gesture flag")

    import os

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

    # Keep legacy gesture controllers unchanged.
    smoothing_controls = list(controls)

    if body_engine is not None:

        smoothing_controls.append(
            rig["torso"]
        )

    trajectory_engine = (
        TrajectorySmoothingEngine(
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

        config = EMOTIONS.get(
            emotion,
            NEUTRAL
        )

        expression = facial.apply_config(
            config,
            t + blink_offset,
            strength=weight
        )

        blink = (
            blink_at(t + blink_offset)
            if profile.enabled("blinking")
            else 1.0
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
                    emotional_event=(
                        body_state["role"],
                        body_state["dialogue"],
                        round(t - body_state["local_time"], 6)
                    ),
                    **settings
                )

            if actor is not None:

                for side, finger_rig in actor.get(
                    "finger_rigs", {}
                ).items():

                    if body_state["role"] == "idle":

                        gesture_name = "idle"
                        finger_strength = 0.0

                    else:

                        gesture_name = body_result["gesture"]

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

        if standing_engine is not None:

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

                shoulder.rotation_euler = mix(
                    tuple(shoulder.rotation_euler),
                    posture_result[side.lower() + "_shoulder"],
                    0.25 if body_state["role"] == "speaker" else 1.0
                )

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

        if role != "idle":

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
                "method": "offline_gaussian",
                "settings": trajectory_engine.statistics()
            }
            if trajectory_engine is not None
            else {}
        ),
        "frames": total,
        "speaker_frames": counts["speaker"],
        "listener_frames": counts["listener"],
        "idle_frames": counts["idle"],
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

    return statistics
