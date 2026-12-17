import bpy
import math
import sys

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from adaptive_gesture_engine import measure_proportions

from universal_gesture_library import UniversalGestureLibrary

from universal_head_motion_engine import apply_head_rotation

from head_motion_scheduler import HeadMotionScheduler

from dialogue_sync_engine import animate_dialogue

from facial_integration_engine import (
    animate_face,
    verify_combined
)

TOLERANCE = 0.0001


def prepare_gesture_rig(rig):

    gesture_rig = dict(rig)

    gesture_rig["controls"] = [
        *rig["arms"].values(),
        *rig["elbows"].values(),
        *rig["hands"].values()
    ]

    return gesture_rig


def facial_snapshot(face, mouth_rig):

    controllers = [
        mouth_rig["controller"]
    ]

    for side in ("Left", "Right"):

        controllers.append(
            face["eyes"][side]["controller"]
        )

        controllers.append(
            face["brows"][side]["controller"]
        )

    return {
        obj.name: (
            tuple(obj.location),
            tuple(obj.rotation_euler),
            tuple(obj.scale)
        )
        for obj in controllers
    }


def snapshot_error(before, after):

    return max(
        abs(a - b)
        for name in before
        for first, second in zip(
            before[name],
            after[name]
        )
        for a, b in zip(first, second)
    )


def gesture_name(motion):

    if motion == "neutral":
        return "talking"

    return motion


def animate_unified(
    scene,
    rig,
    face,
    mouth_rig,
    manifest,
    timeline,
    cues,
    speaker
):

    fps = manifest["fps"]

    total = manifest["total_frames"]

    scene.frame_set(1)

    gesture_rig = prepare_gesture_rig(rig)

    proportions = measure_proportions(
        gesture_rig
    )

    gestures = UniversalGestureLibrary(
        gesture_rig,
        proportions
    )

    story = {
        "dialogue": [
            {
                "speaker": line["speaker"],
                "emotion": line.get(
                    "emotion", "neutral"
                )
            }
            for line in timeline
        ]
    }

    scheduler = HeadMotionScheduler(
        speaker,
        story,
        timeline
    )

    print("\nSTAGE 1: LIP SYNC")

    animate_dialogue(
        scene,
        mouth_rig,
        manifest,
        timeline,
        cues,
        speaker
    )

    print("\nSTAGE 2: FACIAL EXPRESSIONS")

    facial_statistics = animate_face(
        scene,
        face,
        mouth_rig,
        manifest,
        timeline,
        cues,
        speaker
    )

    print("\nSTAGE 3: HEAD AND BODY ANIMATION")

    controls = gesture_rig["controls"]

    head = rig["head"]

    root = rig["root"]

    expected = {}

    counts = {
        "speaker": 0,
        "listener": 0,
        "idle": 0
    }

    facial_checks = 0

    head_keyframes = 0

    gesture_keyframes = 0

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        t = (frame - 1) / fps

        before = facial_snapshot(
            face, mouth_rig
        )

        root_before = root.matrix_world.copy()

        state = scheduler.evaluate(t)

        segment = scheduler.select(t)

        counts[state["role"]] += 1

        # Evaluate the base idle gesture.

        gestures.apply(
            "idle",
            t,
            strength=1.0
        )

        idle_rotations = {
            obj.name: tuple(obj.rotation_euler)
            for obj in controls
        }

        # Blend active gestures with idle motion.

        if segment is not None:

            local_time = t - segment["start"]

            gestures.apply(
                gesture_name(state["motion"]),
                local_time,
                strength=1.0
            )

            weight = state["weight"]

            for obj in controls:

                base = idle_rotations[obj.name]

                target = tuple(obj.rotation_euler)

                obj.rotation_euler = tuple(
                    a * (1.0 - weight) + b * weight
                    for a, b in zip(base, target)
                )

        # Apply scheduled head rotation.

        apply_head_rotation(
            head,
            state["rotation"]
        )

        bpy.context.view_layer.update()

        after = facial_snapshot(
            face, mouth_rig
        )

        if snapshot_error(before, after) > TOLERANCE:

            raise RuntimeError(
                f"Facial controller interference: {frame}"
            )

        facial_checks += len(before)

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
                f"Unexpected root movement: {frame}"
            )

        # Save independent animation channels.

        expected[frame] = {}

        for obj in [head, *controls]:

            rotation = tuple(
                obj.rotation_euler
            )

            if not all(
                math.isfinite(v)
                for v in rotation
            ):

                raise RuntimeError(
                    f"Invalid rotation: {obj.name}"
                )

            expected[frame][obj.name] = rotation

            success = obj.keyframe_insert(
                data_path="rotation_euler",
                frame=frame
            )

            if not success:

                raise RuntimeError(
                    f"Keyframe failed: {obj.name}"
                )

            if obj == head:

                head_keyframes += 1

            else:

                gesture_keyframes += 1

    print("\nSTAGE 4: COMBINED PLAYBACK VERIFICATION")

    playback_checks = 0

    maximum_error = 0.0

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        for obj in [head, *controls]:

            target = expected[frame][obj.name]

            actual = tuple(obj.rotation_euler)

            error = max(
                abs(a - b)
                for a, b in zip(actual, target)
            )

            maximum_error = max(
                maximum_error, error
            )

            if error > TOLERANCE:

                raise RuntimeError(
                    f"Playback failed: {obj.name}, {frame}"
                )

            playback_checks += 1

    # Reuse the existing facial validation after
    # adding head and gesture animation.

    verify_combined(
        scene,
        face,
        mouth_rig,
        manifest,
        timeline,
        cues,
        speaker
    )

    scene.frame_set(1)

    scene["unified_animation"] = True

    statistics = {
        "frames": total,
        "speaker_frames": counts["speaker"],
        "listener_frames": counts["listener"],
        "idle_frames": counts["idle"],
        "head_keyframes": head_keyframes,
        "gesture_keyframes": gesture_keyframes,
        "facial_preservation_checks": facial_checks,
        "playback_checks": playback_checks,
        "maximum_playback_error": maximum_error,
        "facial_statistics": facial_statistics
    }

    print("\nUNIFIED ANIMATION RESULTS")

    for key, value in statistics.items():

        print(key.upper(), ":", value)

    print("TOONFORGE UNIFIED ANIMATION SUCCESS")

    return statistics
