import bpy
import math

from mathutils import Vector

from speaker_attention_engine import SpeakerAttentionEngine
from active_speaker_engine import ActiveSpeakerEngine
from coordinated_orientation_engine import CoordinatedOrientationEngine


TOLERANCE = 0.0001


def snapshot(obj):

    return tuple(
        value
        for row in obj.matrix_basis
        for value in row
    )


def animate_multi_character_coordinated(
    scene,
    actors,
    manifest,
    timeline,
    coordination_data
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

    if not scene.get("multi_character_idle"):
        raise RuntimeError("Idle animation must run first")

    if set(coordination_data) != set(range(1, total + 1)):
        raise ValueError("Incomplete coordination frames")

    for records in coordination_data.values():

        if set(records) != set(actor_ids):
            raise ValueError("Incomplete actor coordination data")

    engines = {}
    protected = {}

    for actor in actors:

        actor_id = actor["actor_id"]

        rig = actor["rig"]

        engines[actor_id] = CoordinatedOrientationEngine(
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

    counts.update({
        "coordination_checks": 0,
        "idle_preservation_checks": 0,
        "rotation_limit_checks": 0,
        "composition_checks": 0,
        "quaternion_checks": 0,
        "clamped_axes": 0,
        "clipped_idle_axes": 0
    })

    maximum_composition_error = 0.0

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

            record = coordination_data[frame][actor_id]

            base_torso = record["base_torso"]
            idle_rotation = record["idle_rotation"]

            current_torso = tuple(
                rig["torso"].rotation_euler
            )

            assert max(
                abs(a - b)
                for a, b in zip(
                    current_torso,
                    record["combined_torso"]
                )
            ) <= TOLERANCE

            counts["coordination_checks"] += 1

            result = engines[actor_id].evaluate(
                direction.normalized(),
                dt,
                tuple(rig["head"].rotation_euler),
                base_torso,
                idle_rotation=idle_rotation,
                role=role,
                emotion=state.get("emotion") or "neutral",
                attention_strength=1.0
            )

            from mathutils import Euler

            original = Euler(base_torso, "XYZ")

            reference = (
                original.to_quaternion()
                @ Euler(idle_rotation, "XYZ").to_quaternion()
            ).to_euler("XYZ", original)

            limits = tuple(
                map(
                    math.radians,
                    engines[actor_id].TORSO_LIMITS
                )
            )

            for axis in range(3):

                base = base_torso[axis]
                limit = limits[axis]

                lower = min(-limit, base)
                upper = max(limit, base)

                requested = reference[axis] - base

                expected_idle = max(
                    lower - base,
                    min(upper - base, requested)
                )

                actual_idle = result["idle_offset"][axis]

                assert abs(
                    actual_idle - expected_idle
                ) <= TOLERANCE

                counts["idle_preservation_checks"] += 1

                if abs(actual_idle - requested) > 1e-7:
                    counts["clipped_idle_axes"] += 1

                actual = result["torso_rotation"][axis]

                assert (
                    lower - TOLERANCE
                    <= actual
                    <= upper + TOLERANCE
                )

                counts["rotation_limit_checks"] += 1

                expected_rotation = (
                    base
                    + actual_idle
                    + result["orientation_offset"][axis]
                )

                error = abs(actual - expected_rotation)

                assert error <= TOLERANCE

                maximum_composition_error = max(
                    maximum_composition_error,
                    error
                )

                counts["composition_checks"] += 1

            assert abs(
                result["quaternion_norm"] - 1.0
            ) <= TOLERANCE

            counts["quaternion_checks"] += 1

            counts["clamped_axes"] += result["clamped_axes"]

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

    assert counts["coordination_checks"] == total * len(actors)

    scene["context_aware_orientation"] = True
    scene["coordinated_orientation"] = True

    return {
        **counts,
        "maximum_error": maximum_error,
        "maximum_composition_error": maximum_composition_error,
        "coordinated_orientation": True,
        "failed": 0
    }