import bpy
import math
import os

from listener_reaction_scheduler import (
    ListenerReactionScheduler
)

from listener_coordination_engine import (
    ListenerCoordinationEngine
)

from universal_facial_engine import (
    insert_face_keyframes
)

TOLERANCE = 0.0001


def snapshot(obj):

    return (
        tuple(obj.location)
        + tuple(obj.rotation_euler)
        + tuple(obj.scale)
    )


def verify(actual, expected):

    error = max(
        abs(a - b)
        for a, b in zip(actual, expected)
    )

    assert error <= TOLERANCE, error

    return error


def animate_multi_character_listeners(
    scene,
    actors,
    manifest,
    timeline,
    emotion_reactions=False
):

    if type(emotion_reactions) is not bool:
        raise ValueError("Invalid emotional reaction flag")

    actors = list(actors)

    total = manifest["total_frames"]
    fps = manifest["fps"]

    systems = {}
    baseline = {}
    expected = {}

    counts = {
        "speaker_frames": 0,
        "listener_frames": 0,
        "idle_frames": 0,
        "active_reaction_frames": 0,
        "emotional_reaction_frames": 0,
        "dynamic_emotional_reaction_frames": 0,
        "protected_checks": 0,
        "speaker_preservation_checks": 0,
        "playback_checks": 0,
        "keyframe_insertions": 0,
        "changed_frames": 0
    }

    maximum_error = 0.0

    lines = sorted(
        timeline,
        key=lambda line: line["start"]
    )

    print("STAGE 1: LISTENER INITIALIZATION")

    for actor in actors:

        actor_id = actor["actor_id"]

        rig = actor["rig"]
        face = actor["face"]
        profile = actor["profile"]

        scheduler = ListenerReactionScheduler(
            profile,
            actor_id=actor_id,
            emotion_reactions=emotion_reactions
        )

        events = {}

        for index, line in enumerate(lines):

            if line["speaker"] == actor_id:
                continue

            dialogue = line.get(
                "text",
                line.get("dialogue", "")
            )

            if not isinstance(dialogue, str) or not dialogue.strip():

                raise ValueError(
                    f"Missing dialogue text: {index}"
                )

            events[index] = scheduler.schedule(
                dialogue,
                float(line["start"]),
                float(line["end"]),
                line.get("emotion", "neutral"),
                event_id=index
            )

        animated = [
            rig["head"],
            rig["torso"]
        ]

        for side in ("Left", "Right"):

            animated.append(
                face["eyes"][side]["controller"]
            )

            animated.append(
                face["brows"][side]["controller"]
            )

        animated_names = {
            obj.name for obj in animated
        }

        protected = [
            obj
            for obj in actor["controllers"]
            if obj.name not in animated_names
        ]

        systems[actor_id] = {
            "scheduler": scheduler,
            "engine": ListenerCoordinationEngine(profile),
            "events": events,
            "animated": animated,
            "protected": protected,
            "active_frames": 0,
            "changed_frames": 0
        }

        print(
            "LISTENER READY:",
            actor_id,
            profile.type,
            "EVENTS:",
            len(events)
        )

    print("STAGE 2: BASELINE CAPTURE")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        baseline[frame] = {
            obj.name: snapshot(obj)
            for actor in actors
            for obj in actor["controllers"]
        }

    print("STAGE 3: INDEPENDENT LISTENER ANIMATION")

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        t = (frame - 1) / fps

        expected[frame] = dict(baseline[frame])

        active_lines = [
            (index, line)
            for index, line in enumerate(lines)
            if line["start"] <= t < line["end"]
        ]

        for actor in actors:

            actor_id = actor["actor_id"]

            system = systems[actor_id]

            rig = actor["rig"]
            face = actor["face"]

            speaking = any(
                line["speaker"] == actor_id
                for _, line in active_lines
            )

            if speaking:

                counts["speaker_frames"] += 1
                continue

            if not active_lines:

                counts["idle_frames"] += 1
                continue

            counts["listener_frames"] += 1

            index, line = active_lines[0]

            event = system["events"][index]

            reaction = system["scheduler"].evaluate(
                event,
                t,
                role="listener"
            )

            if not reaction["active"]:
                continue

            counts["active_reaction_frames"] += 1

            if emotion_reactions:

                counts["emotional_reaction_frames"] += 1

                emotional_profile = reaction[
                    "emotion_reaction_profile"
                ]

                if any(
                    abs(value - 1.0) > 1e-8
                    for key, value in emotional_profile.items()
                    if key.endswith("_multiplier")
                ):

                    counts["dynamic_emotional_reaction_frames"] += 1
            system["active_frames"] += 1

            head = rig["head"]
            torso = rig["torso"]

            base_head = baseline[frame][head.name][3:6]
            base_torso = baseline[frame][torso.name][3:6]

            result = system["engine"].evaluate(reaction)

            coordinated_reactions = (
                os.getenv(
                    "TOONFORGE_COORDINATED_LISTENER_REACTIONS",
                    "0"
                ) == "1"
                and actor.get(
                    "primary_natural_reactions", False
                )
            )

            if coordinated_reactions:
                result["head_rotation"] = (0.0, 0.0, 0.0)
                result["torso_rotation"] = (0.0, 0.0, 0.0)

            # Blend from the existing animation instead
            # of replacing the complete listener pose.

            head.rotation_euler = tuple(
                base + offset
                for base, offset in zip(
                    base_head,
                    result["head_rotation"]
                )
            )

            torso.rotation_euler = tuple(
                base + offset
                for base, offset in zip(
                    base_torso,
                    result["torso_rotation"]
                )
            )

            # Preserve existing blink timing.
            # Apply facial reaction as a weighted overlay.

            config = result["facial_config"]
            strength = result["facial_strength"]

            for side_index, side in enumerate(
                ("Left", "Right")
            ):

                eye = face["eyes"][side]["controller"]

                brow_data = face["brows"][side]

                brow = brow_data["controller"]

                eye_base = baseline[frame][eye.name]
                brow_base = baseline[frame][brow.name]

                eye.scale = (
                    eye_base[6],
                    eye_base[7],
                    max(0.05, eye_base[8] * config[0])
                )

                brow.rotation_euler = (
                    brow_base[3],
                    brow_base[4] * (1.0 - strength)
                    + math.radians(config[side_index + 1]),
                    brow_base[5]
                )

                target_z = (
                    brow_data["location"].z
                    + config[side_index + 3]
                    * face["lift_scale"]
                )

                brow.location = (
                    brow_base[0],
                    brow_base[1],
                    brow_base[2]
                    + (target_z - brow_data["location"].z)
                    - strength * (
                        brow_base[2]
                        - brow_data["location"].z
                    )
                )

            bpy.context.view_layer.update()

            changed = False

            for obj in system["animated"]:

                state = snapshot(obj)

                original = baseline[frame][obj.name]

                if max(
                    abs(a - b)
                    for a, b in zip(state, original)
                ) > 1e-6:

                    changed = True

                expected[frame][obj.name] = state

            if changed:

                counts["changed_frames"] += 1
                system["changed_frames"] += 1

            for obj in (head, torso):

                assert obj.keyframe_insert(
                    data_path="rotation_euler",
                    frame=frame
                )

            insert_face_keyframes(face, frame)

            counts["keyframe_insertions"] += 8

    print("STAGE 4: PLAYBACK VERIFICATION")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        t = (frame - 1) / fps

        for actor in actors:

            actor_id = actor["actor_id"]

            system = systems[actor_id]

            speaking = any(
                line["speaker"] == actor_id
                and line["start"] <= t < line["end"]
                for line in lines
            )

            for obj in actor["controllers"]:

                error = verify(
                    snapshot(obj),
                    expected[frame][obj.name]
                )

                maximum_error = max(
                    maximum_error,
                    error
                )

                counts["playback_checks"] += 1

                if speaking:

                    verify(
                        snapshot(obj),
                        baseline[frame][obj.name]
                    )

                    counts["speaker_preservation_checks"] += 1

            for obj in system["protected"]:

                verify(
                    snapshot(obj),
                    baseline[frame][obj.name]
                )

                counts["protected_checks"] += 1

    if len(actors) == 1 or not lines:

        assert counts["active_reaction_frames"] == 0
        assert counts["changed_frames"] == 0

    elif any(system["events"] for system in systems.values()):

        assert counts["active_reaction_frames"] > 0
        assert counts["changed_frames"] > 0

    else:

        assert counts["active_reaction_frames"] == 0
        assert counts["changed_frames"] == 0

    assert (
        counts["speaker_frames"]
        + counts["listener_frames"]
        + counts["idle_frames"]
    ) == total * len(actors)

    scene.frame_set(1)

    scene["independent_listener_reactions"] = True
    scene["emotion_reactions"] = emotion_reactions

    return {
        "actors": len(actors),
        "emotion_reactions": emotion_reactions,
        "frames": total,
        "actor_frames": total * len(actors),
        **counts,
        "maximum_error": maximum_error,
        "actor_statistics": {
            actor_id: {
                "scheduled_events": len(system["events"]),
                "active_frames": system["active_frames"],
                "changed_frames": system["changed_frames"]
            }
            for actor_id, system in systems.items()
        },
        "failed": 0
    }