import bpy
import math

from mathutils import Euler, Vector

from active_speaker_engine import ActiveSpeakerEngine
from idle_overlay_engine import IdleOverlayEngine
from body_language_engine import BodyLanguageEngine


TOLERANCE = 0.0001


def snapshot(matrix):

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


def animate_multi_character_idle(
    scene,
    actors,
    manifest,
    timeline,
    coordination_data=None
):

    if scene.get("multi_character_idle"):
        raise RuntimeError("Idle animation already applied")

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
        "idle_keyframes": 0,
        "breathing_checks": 0,
        "rotation_checks": 0,
        "protected_checks": 0,
        "foot_stability_checks": 0,
        "root_stability_checks": 0,
        "pelvis_stability_checks": 0,
        "playback_checks": 0
    }

    coordination_frames = {}

    if coordination_data is not None:
        if not isinstance(coordination_data, dict):
            raise TypeError("Expected coordination dictionary")

        if coordination_data:
            raise ValueError("Coordination dictionary must be empty")

    maximum_error = 0.0
    maximum_foot_error = 0.0
    maximum_playback_error = 0.0

    scene.frame_set(1)
    bpy.context.view_layer.update()

    for actor in actors:

        actor_id = actor["actor_id"]
        rig = actor["rig"]

        engine = IdleOverlayEngine(
            rig, actor, actor["profile"]
        )

        engines[actor_id] = engine

        animated = (
            engine.torso,
            engine.shoulders["Left"],
            engine.shoulders["Right"]
        )

        protected[actor_id] = [
            obj
            for obj in actor["collection"].objects
            if obj not in animated
        ]

        stationary[actor_id] = [
            obj
            for name, obj in actor["objects"].items()
            if BodyLanguageEngine.classify(name)
            == "lower_body"
        ]

        assert stationary[actor_id]

    print("IDLE: BASELINE CAPTURE")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        baseline[frame] = {}

        for actor in actors:

            actor_id = actor["actor_id"]
            rig = actor["rig"]
            engine = engines[actor_id]

            baseline[frame][actor_id] = {
                "animation": engine.capture_baseline(),

                "torso_position": tuple(
                    rig["root"].matrix_world.inverted()
                    @ engine.torso.matrix_world.translation
                ),

                "root": snapshot(
                    rig["root"].matrix_world
                ),

                "pelvis": snapshot(
                    rig["pelvis"].matrix_world
                ),

                "protected": {
                    obj.name: snapshot(obj.matrix_basis)
                    for obj in protected[actor_id]
                },

                "feet": {
                    obj.name: snapshot(obj.matrix_world)
                    for obj in stationary[actor_id]
                }
            }

    print("IDLE: ANIMATION GENERATION")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        t = (frame - 1) / fps

        expected[frame] = {}

        for actor in actors:

            actor_id = actor["actor_id"]
            rig = actor["rig"]
            engine = engines[actor_id]

            original = baseline[frame][actor_id]

            state = speaker.evaluate_actor(
                actor_id, t
            )

            role = state["role"]

            result = engine.apply(
                dt,
                original["animation"],
                role=role
            )

            if coordination_data is not None:

                coordination_frames.setdefault(
                    frame, {}
                )[actor_id] = {

                    "base_torso": tuple(
                        original["animation"]["torso_rotation"]
                    ),

                    "idle_rotation": tuple(
                        result["torso_rotation_offset"]
                    ),

                    "combined_torso": tuple(
                        result["torso_rotation"]
                    )
                }

            counts[f"{role}_frames"] += 1

            position = (
                rig["root"].matrix_world.inverted()
                @ engine.torso.matrix_world.translation
            )

            displacement = (
                position
                - Vector(original["torso_position"])
            )

            target = (
                0.0,
                0.0,
                result["adaptive_breathing_offset"]
            )

            assert error_between(
                displacement, target
            ) <= TOLERANCE

            assert abs(displacement.z) <= (
                engine.calibration["breathing_limit"]
                + TOLERANCE
            )

            counts["breathing_checks"] += 1

            for obj, base_key, offset_key, limit_key in (
                (
                    engine.torso,
                    "torso_rotation",
                    "torso_rotation_offset",
                    "torso_rotation_limits"
                ),
                (
                    engine.shoulders["Left"],
                    "left_shoulder_rotation",
                    "left_shoulder_offset",
                    "shoulder_rotation_limits"
                ),
                (
                    engine.shoulders["Right"],
                    "right_shoulder_rotation",
                    "right_shoulder_offset",
                    "shoulder_rotation_limits"
                )
            ):

                base = Euler(
                    original["animation"][base_key],
                    "XYZ"
                ).to_quaternion()

                actual = (
                    base.inverted()
                    @ obj.rotation_euler.to_quaternion()
                ).to_euler("XYZ")

                for value, wanted, limit in zip(
                    actual,
                    result[offset_key],
                    engine.calibration[limit_key]
                ):

                    assert math.isfinite(value)

                    assert abs(
                        value - wanted
                    ) <= TOLERANCE

                    assert abs(value) <= (
                        limit + TOLERANCE
                    )

                    counts["rotation_checks"] += 1

            offsets = (
                (result["adaptive_breathing_offset"],)
                + result["torso_rotation_offset"]
                + result["left_shoulder_offset"]
                + result["right_shoulder_offset"]
            )

            if any(abs(v) > 1e-6 for v in offsets):

                counts["changed_frames"] += 1

            for obj, channel in (
                (engine.torso, "location"),
                (engine.torso, "rotation_euler"),
                (
                    engine.shoulders["Left"],
                    "rotation_euler"
                ),
                (
                    engine.shoulders["Right"],
                    "rotation_euler"
                )
            ):

                assert obj.keyframe_insert(
                    data_path=channel,
                    frame=frame
                )

                counts["idle_keyframes"] += 1

            expected[frame][actor_id] = (
                engine.capture_baseline()
            )

            counts["actor_frames"] += 1

    print("IDLE: PLAYBACK VERIFICATION")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        for actor in actors:

            actor_id = actor["actor_id"]
            rig = actor["rig"]
            engine = engines[actor_id]

            original = baseline[frame][actor_id]

            actual = engine.capture_baseline()
            target = expected[frame][actor_id]

            for key in target:

                error = error_between(
                    actual[key], target[key]
                )

                assert error <= TOLERANCE

                maximum_playback_error = max(
                    maximum_playback_error, error
                )

                counts["playback_checks"] += 1

            for obj in protected[actor_id]:

                error = error_between(
                    snapshot(obj.matrix_basis),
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
                    snapshot(obj.matrix_world),
                    original["feet"][obj.name]
                )

                assert error <= TOLERANCE

                maximum_foot_error = max(
                    maximum_foot_error, error
                )

                counts["foot_stability_checks"] += 1

            assert error_between(
                snapshot(rig["root"].matrix_world),
                original["root"]
            ) <= TOLERANCE

            counts["root_stability_checks"] += 1

            assert error_between(
                snapshot(rig["pelvis"].matrix_world),
                original["pelvis"]
            ) <= TOLERANCE

            counts["pelvis_stability_checks"] += 1

    assert counts["actor_frames"] == (
        total * len(actors)
    )

    assert counts["changed_frames"] > 0

    scene.frame_set(1)

    coordination_records = 0

    if coordination_data is not None:

        assert len(coordination_frames) == total

        for frame, records in coordination_frames.items():

            assert set(records) == set(engines)

            for record in records.values():

                for values in record.values():

                    assert len(values) == 3

                    assert all(
                        math.isfinite(v) for v in values
                    )

                reconstructed = IdleOverlayEngine.blend_rotation(
                    record["base_torso"],
                    record["idle_rotation"]
                )

                assert error_between(
                    reconstructed,
                    record["combined_torso"]
                ) <= TOLERANCE

                coordination_records += 1

        assert coordination_records == total * len(actors)

        coordination_data.update(coordination_frames)

    counts["coordination_records"] = coordination_records

    scene["multi_character_idle"] = True

    return {
        **counts,

        "maximum_error": maximum_error,

        "maximum_foot_error":
            maximum_foot_error,

        "maximum_playback_error":
            maximum_playback_error,

        "failed": 0
    }