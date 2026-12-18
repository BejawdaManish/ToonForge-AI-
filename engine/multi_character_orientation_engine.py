import bpy
import math

from mathutils import Vector

from speaker_attention_engine import SpeakerAttentionEngine
from active_speaker_engine import ActiveSpeakerEngine
from orientation_overlay_engine import OrientationOverlayEngine


TOLERANCE = 0.0001


def snapshot(obj):

    return tuple(
        value
        for row in obj.matrix_basis
        for value in row
    )


def animate_multi_character_orientation(
    scene,
    actors,
    manifest,
    timeline
):

    if scene.get("context_aware_orientation"):
        raise RuntimeError("Orientation already applied")

    actors = list(actors)

    total = manifest["total_frames"]
    fps = manifest["fps"]
    dt = 1.0 / fps

    actor_ids = [
        actor["actor_id"]
        for actor in actors
    ]

    speaker = ActiveSpeakerEngine(
        actor_ids, timeline
    )

    attention = SpeakerAttentionEngine(speaker)

    engines = {}
    protected = {}

    for actor in actors:

        actor_id = actor["actor_id"]

        rig = actor["rig"]

        engines[actor_id] = OrientationOverlayEngine(
            rig, actor["profile"]
        )

        protected[actor_id] = [
            obj
            for obj in actor["collection"].objects
            if obj not in (rig["head"], rig["torso"])
        ]

    counts = {
        "actors": len(actors),
        "frames": total,
        "actor_frames": 0,
        "speaker_frames": 0,
        "listener_frames": 0,
        "idle_frames": 0,
        "changed_frames": 0,
        "orientation_keyframes": 0,
        "protected_checks": 0,
        "playback_checks": 0
    }

    baseline = {}
    expected = {}

    maximum_error = 0.0

    # Capture the original animation before editing.

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        baseline[frame] = {}

        for actor in actors:

            actor_id = actor["actor_id"]

            baseline[frame][actor_id] = {
                obj.name: snapshot(obj)
                for obj in protected[actor_id]
            }

    # Calculate and apply orientation.

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        t = (frame - 1) / fps

        expected[frame] = {}

        positions = {}
        directions = {}
        results = {}

        # Capture all positions before modifying any actor.

        for actor in actors:

            actor_id = actor["actor_id"]

            rig = actor["rig"]

            positions[actor_id] = (
                rig["head"].matrix_world.translation.copy()
            )

            directions[actor_id] = (
                rig["root"].matrix_world.to_quaternion()
                @ Vector((0, -1, 0))
            )

        for actor in actors:

            actor_id = actor["actor_id"]

            rig = actor["rig"]

            state = attention.evaluate(actor_id, t)

            role = state["role"]

            counts[f"{role}_frames"] += 1

            forward = directions[actor_id]

            direction = (
                forward * state["neutral_weight"]
            )

            for other_id in actor_ids:

                if other_id == actor_id:
                    continue

                weight = state["attention_weights"][other_id]

                if weight <= 0:
                    continue

                offset = (
                    positions[other_id]
                    - positions[actor_id]
                )

                if offset.length > 1e-8:

                    direction += (
                        offset.normalized() * weight
                    )

                else:

                    direction += forward * weight

            if direction.length <= 1e-8:

                direction = forward.copy()

            # Evaluate without modifying the rig.

            result = engines[actor_id].evaluate(
                direction.normalized(),
                dt,
                tuple(rig["head"].rotation_euler),
                tuple(rig["torso"].rotation_euler),
                role=role,
                emotion=state.get("emotion") or "neutral",
                attention_strength=1.0
            )

            results[actor_id] = result

        # Apply only after every actor has been evaluated.

        for actor in actors:

            actor_id = actor["actor_id"]

            rig = actor["rig"]

            result = results[actor_id]

            rig["head"].rotation_euler = (
                result["head_rotation"]
            )

            rig["torso"].rotation_euler = (
                result["torso_rotation"]
            )

            for key in ("head", "torso"):

                rig[key].keyframe_insert(
                    data_path="rotation_euler",
                    frame=frame
                )

                counts["orientation_keyframes"] += 1

            expected[frame][actor_id] = {
                key: tuple(rig[key].rotation_euler)
                for key in ("head", "torso")
            }

            offsets = (
                result["head_offset"]
                + result["torso_offset"]
            )

            if any(abs(v) > 1e-5 for v in offsets):

                counts["changed_frames"] += 1

            counts["actor_frames"] += 1

        bpy.context.view_layer.update()

    # Verify playback and protected animation.

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        for actor in actors:

            actor_id = actor["actor_id"]

            rig = actor["rig"]

            for key in ("head", "torso"):

                actual = tuple(
                    rig[key].rotation_euler
                )

                target = expected[frame][actor_id][key]

                error = max(
                    abs(a - b)
                    for a, b in zip(actual, target)
                )

                assert error <= TOLERANCE

                maximum_error = max(
                    maximum_error, error
                )

                counts["playback_checks"] += 1

            for obj in protected[actor_id]:

                original = (
                    baseline[frame][actor_id][obj.name]
                )

                current = snapshot(obj)

                error = max(
                    abs(a - b)
                    for a, b in zip(original, current)
                )

                assert error <= TOLERANCE, (
                    f"Protected animation changed: "
                    f"{obj.name}, frame {frame}"
                )

                maximum_error = max(
                    maximum_error, error
                )

                counts["protected_checks"] += 1

    scene.frame_set(1)

    scene["context_aware_orientation"] = True

    return {
        **counts,
        "maximum_error": maximum_error,
        "failed": 0
    }