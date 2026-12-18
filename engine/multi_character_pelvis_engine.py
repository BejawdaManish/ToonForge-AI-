import bpy
import math

from active_speaker_engine import ActiveSpeakerEngine
from pelvis_overlay_engine import PelvisOverlayEngine
from body_language_engine import BodyLanguageEngine


TOLERANCE = 0.0001


def matrix_values(matrix):

    return tuple(
        value
        for row in matrix
        for value in row
    )


def error_between(a, b):

    return max(
        abs(x - y)
        for x, y in zip(a, b)
    )


def animate_multi_character_pelvis(
    scene,
    actors,
    manifest,
    timeline
):

    if scene.get("multi_character_pelvis"):
        raise RuntimeError("Pelvis animation already applied")

    actors = list(actors)

    total = manifest["total_frames"]
    fps = manifest["fps"]
    dt = 1.0 / fps

    speaker = ActiveSpeakerEngine(
        [actor["actor_id"] for actor in actors],
        timeline
    )

    engines = {}
    protected = {}
    stationary = {}
    baseline = {}
    expected = {}

    counts = {
        "actors": len(actors),
        "frames": total,
        "actor_frames": 0,
        "speaker_frames": 0,
        "listener_frames": 0,
        "idle_frames": 0,
        "changed_frames": 0,
        "pelvis_keyframes": 0,
        "protected_checks": 0,
        "foot_stability_checks": 0,
        "root_stability_checks": 0,
        "location_checks": 0,
        "rotation_checks": 0,
        "playback_checks": 0
    }

    maximum_error = 0.0
    maximum_foot_error = 0.0
    maximum_playback_error = 0.0

    scene.frame_set(1)
    bpy.context.view_layer.update()

    for index, actor in enumerate(actors):

        actor_id = actor["actor_id"]
        rig = actor["rig"]

        engines[actor_id] = PelvisOverlayEngine(
            rig,
            actor,
            actor["profile"],
            phase_offset=index * 1.37
        )

        protected[actor_id] = [
            obj
            for obj in actor["collection"].objects
            if obj != rig["pelvis"]
        ]

        stationary[actor_id] = [
            obj
            for name, obj in actor["objects"].items()
            if BodyLanguageEngine.classify(name)
            == "lower_body"
        ]

        assert stationary[actor_id]

    print("PELVIS: BASELINE CAPTURE")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        baseline[frame] = {}

        for actor in actors:

            actor_id = actor["actor_id"]
            rig = actor["rig"]
            pelvis = rig["pelvis"]
            root = rig["root"]

            baseline[frame][actor_id] = {
                "location": tuple(pelvis.location),
                "rotation": tuple(pelvis.rotation_euler),

                "pelvis_position": tuple(
                    root.matrix_world.inverted()
                    @ pelvis.matrix_world.translation
                ),

                "root": matrix_values(
                    root.matrix_world
                ),

                "protected": {
                    obj.name: matrix_values(
                        obj.matrix_basis
                    )
                    for obj in protected[actor_id]
                },

                "feet": {
                    obj.name: matrix_values(
                        obj.matrix_world
                    )
                    for obj in stationary[actor_id]
                }
            }

    print("PELVIS: ANIMATION GENERATION")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        t = (frame - 1) / fps

        expected[frame] = {}

        for actor in actors:

            actor_id = actor["actor_id"]
            rig = actor["rig"]
            pelvis = rig["pelvis"]

            original = baseline[frame][actor_id]

            state = speaker.evaluate_actor(
                actor_id, t
            )

            role = state["role"]
            emotion = state.get("emotion") or "neutral"

            result = engines[actor_id].apply(
                dt,
                original["location"],
                original["rotation"],
                role=role,
                emotion=emotion
            )

            counts[f"{role}_frames"] += 1

            calibration = (
                engines[actor_id].engine.calibration
            )

            position = (
                rig["root"].matrix_world.inverted()
                @ pelvis.matrix_world.translation
            )

            for actual, base, target, limit in zip(
                position,
                original["pelvis_position"],
                result["location_offset"],
                calibration["location_limits"]
            ):

                offset = actual - base

                assert abs(offset - target) <= TOLERANCE
                assert abs(offset) <= limit + TOLERANCE

                counts["location_checks"] += 1

            for value, limit in zip(
                result["rotation_offset"],
                calibration["rotation_limits"]
            ):

                assert math.isfinite(value)
                assert abs(value) <= limit + TOLERANCE

                counts["rotation_checks"] += 1

            offsets = (
                result["location_offset"]
                + result["rotation_offset"]
            )

            if any(abs(v) > 1e-6 for v in offsets):

                counts["changed_frames"] += 1

            for channel in (
                "location",
                "rotation_euler"
            ):

                assert pelvis.keyframe_insert(
                    data_path=channel,
                    frame=frame
                )

                counts["pelvis_keyframes"] += 1

            expected[frame][actor_id] = {
                "location": tuple(pelvis.location),
                "rotation": tuple(pelvis.rotation_euler)
            }

            counts["actor_frames"] += 1

    print("PELVIS: PLAYBACK VERIFICATION")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        for actor in actors:

            actor_id = actor["actor_id"]
            rig = actor["rig"]
            pelvis = rig["pelvis"]

            original = baseline[frame][actor_id]
            target = expected[frame][actor_id]

            for actual, wanted in (
                (
                    tuple(pelvis.location),
                    target["location"]
                ),
                (
                    tuple(pelvis.rotation_euler),
                    target["rotation"]
                )
            ):

                error = error_between(actual, wanted)

                assert error <= TOLERANCE

                maximum_playback_error = max(
                    maximum_playback_error,
                    error
                )

                counts["playback_checks"] += 1

            for obj in protected[actor_id]:

                error = error_between(
                    matrix_values(obj.matrix_basis),
                    original["protected"][obj.name]
                )

                assert error <= TOLERANCE, (
                    f"Protected animation changed: "
                    f"{obj.name}, frame {frame}"
                )

                maximum_error = max(
                    maximum_error, error
                )

                counts["protected_checks"] += 1

            for obj in stationary[actor_id]:

                error = error_between(
                    matrix_values(obj.matrix_world),
                    original["feet"][obj.name]
                )

                assert error <= TOLERANCE

                maximum_foot_error = max(
                    maximum_foot_error,
                    error
                )

                counts["foot_stability_checks"] += 1

            assert error_between(
                matrix_values(rig["root"].matrix_world),
                original["root"]
            ) <= TOLERANCE

            counts["root_stability_checks"] += 1

    assert counts["actor_frames"] == total * len(actors)

    assert counts["changed_frames"] > 0

    scene.frame_set(1)

    scene["multi_character_pelvis"] = True

    return {
        **counts,
        "maximum_error": maximum_error,
        "maximum_foot_error": maximum_foot_error,
        "maximum_playback_error": maximum_playback_error,
        "failed": 0
    }