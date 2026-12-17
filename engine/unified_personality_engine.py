import bpy
import math

from adaptive_gesture_engine import measure_proportions

from personality_gesture_engine import PersonalityGestureEngine
from natural_gesture_engine import NaturalGestureEngine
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
    natural_pose=False
):

    fps = manifest["fps"]
    total = manifest["total_frames"]

    scene.frame_start = 1
    scene.frame_end = total
    scene.render.fps = fps
    scene.render.fps_base = 1.0

    scene.frame_set(1)

    gesture_rig = prepare_gesture_rig(rig)

    if natural_pose:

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

        expected[frame] = {
            "rotations": rotations,
            "expression": expression,
            "blink": blink
        }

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
    scene["natural_pose_animation"] = bool(natural_pose)
    scene["personality_type"] = profile.type

    statistics = {
        "natural_pose": bool(natural_pose),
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
