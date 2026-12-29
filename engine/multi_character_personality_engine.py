import bpy
import math
import os

from interaction_gesture_direction_engine import (
    InteractionGestureDirectionEngine
)

from personality_engine import load_profile

from unified_personality_engine import (
    animate_personality
)

from dialogue_sync_engine import (
    get_speaker_pose
)

TOLERANCE = 0.0001


def snapshot_actor(actor):

    return {
        obj.name: tuple(
            value
            for row in obj.matrix_world
            for value in row
        )
        for obj in actor["collection"].objects
    }


def verify_snapshot(actor, expected):

    current = snapshot_actor(actor)

    if current.keys() != expected.keys():
        raise RuntimeError("Actor objects changed")

    checks = 0

    for name, values in current.items():

        if not all(math.isfinite(v) for v in values):
            raise RuntimeError(f"Invalid transform: {name}")

        error = max(
            abs(a - b)
            for a, b in zip(values, expected[name])
        )

        if error > TOLERANCE:

            raise RuntimeError(
                f"Actor interference: {name}: {error}"
            )

        checks += 1

    return checks


def capture_playback(scene, actor, total):

    snapshots = {}

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        snapshots[frame] = snapshot_actor(actor)

    scene.frame_set(1)

    return snapshots


def animate_multi_character(
    scene,
    actors,
    manifest,
    timeline,
    cues,
    natural_pose=False,
    smooth_transitions=False,
    natural_body_language=False,
    emotion_gestures=False,
    speech_intensity_profile=None
):

    if type(emotion_gestures) is not bool:
        raise ValueError("Invalid emotional gesture flag")

    if emotion_gestures and not natural_body_language:
        raise ValueError(
            "Emotional gestures require natural body language"
        )

    actors = list(actors)

    emotion_actors = [
        {
            "actor_id": actor["actor_id"],
            "character_id": actor["character_id"]
        }
        for actor in actors
    ]

    total = manifest["total_frames"]
    fps = manifest["fps"]

    actor_ids = [
        actor["actor_id"]
        for actor in actors
    ]

    if len(set(actor_ids)) != len(actor_ids):
        raise ValueError("Duplicate actor IDs")

    if not actor_ids:
        raise ValueError("At least one actor is required")

    if not set(manifest["speakers"]).issubset(actor_ids):
        raise ValueError("Actor and speaker mismatch")

    for actor in actors:

        if not actor.get("rig"):
            raise RuntimeError("Actor is not rigged")

    bpy.context.view_layer.update()

    for actor in actors:

        actor["interaction_gesture_side"] = "right"
        actor["interaction_gesture_target"] = None

        if os.getenv(
            "TOONFORGE_INTERACTION_GESTURES", "0"
        ) != "1":
            continue

        root = actor["rig"]["root"]
        origin = root.matrix_world.translation.copy()

        candidates = [
            other for other in actors
            if other["actor_id"] != actor["actor_id"]
        ]

        if not candidates:
            continue

        target = min(
            candidates,
            key=lambda other: (
                other["rig"]["root"].matrix_world.translation
                - origin
            ).length
        )

        direction = (
            target["rig"]["root"].matrix_world.translation
            - origin
        )

        local = (
            root.matrix_world.to_quaternion().inverted()
            @ direction
        )

        result = InteractionGestureDirectionEngine.evaluate(
            tuple(local)
        )

        if result["valid"]:

            inverse_rotation = (
                root.matrix_world.to_quaternion().inverted()
            )

            left_position = inverse_rotation @ (
                actor["rig"]["arms"]["Left"].matrix_world.translation
                - origin
            )

            right_position = inverse_rotation @ (
                actor["rig"]["arms"]["Right"].matrix_world.translation
                - origin
            )

            preferred_side = result["preferred_side"]

            if result["directional_strength"] >= 0.15:

                if abs(left_position.x - right_position.x) > 1e-6:

                    positive_side = (
                        "left"
                        if left_position.x > right_position.x
                        else "right"
                    )

                    negative_side = (
                        "right"
                        if positive_side == "left"
                        else "left"
                    )

                    preferred_side = (
                        positive_side
                        if local.x > 0
                        else negative_side
                    )

            actor["interaction_gesture_side"] = preferred_side

            actor["interaction_gesture_target"] = (
                target["actor_id"]
            )

    statistics = {}
    expressive_mouth_targets = {}

    playback = {}

    root_positions = {}

    isolation_checks = 0

    for actor in actors:

        actor_id = actor["actor_id"]

        profile = load_profile(
            actor["character_id"]
        )

        actor["profile"] = profile

        root_positions[actor_id] = tuple(
            actor["rig"]["root"].location
        )

        print("\n" + "=" * 60)
        print("ANIMATING ACTOR:", actor_id)
        print("CHARACTER:", actor["character_id"])
        print("PERSONALITY:", profile.type)

        stats = animate_personality(
            scene,
            actor["rig"],
            actor["face"],
            actor["mouth_rig"],
            manifest,
            timeline,
            cues,
            actor_id,
            profile,
            natural_pose=natural_pose,
            smooth_transitions=smooth_transitions,
            natural_body_language=natural_body_language,
            actor=actor,
            emotion_gestures=emotion_gestures,
            emotion_actors=emotion_actors,
            speech_intensity_profile=speech_intensity_profile
        )

        if natural_body_language:

            rig = actor["rig"]

            assert stats["torso_keyframes"] == total

            assert len(actor["controllers"]) == 16

            for controller in rig["body_controls"]:

                if controller.get("actor_id") != actor_id:
                    raise RuntimeError("Body controller ownership mismatch")

                if actor["collection"] not in controller.users_collection:
                    raise RuntimeError("Body controller collection mismatch")

            for obj in actor["collection"].objects:

                if obj.get("actor_id") != actor_id:
                    raise RuntimeError("Actor ownership mismatch")

                current = obj

                while current.parent is not None:

                    current = current.parent

                    if current.get("actor_id") != actor_id:
                        raise RuntimeError("Cross actor parenting")

                if current != rig["root"]:
                    raise RuntimeError("Invalid actor hierarchy")

            print("BODY CONTROLLER OWNERSHIP: PASSED")

        expressive_mouth_targets[actor_id] = stats.pop(
            "expressive_mouth_expected"
        )

        actor["expressive_mouth_expected"] = (
            expressive_mouth_targets[actor_id]
        )

        actor["primary_natural_reactions"] = bool(
            stats.get("natural_reactions_enabled", False)
        )

        statistics[actor_id] = stats

        playback[actor_id] = capture_playback(
            scene,
            actor,
            total
        )

        # Verify previously animated actors.

        for other in actors:

            other_id = other["actor_id"]

            if other_id == actor_id:
                continue

            if other_id not in playback:
                continue

            for frame in range(1, total + 1):

                scene.frame_set(frame)

                bpy.context.view_layer.update()

                isolation_checks += verify_snapshot(
                    other,
                    playback[other_id][frame]
                )

        print("ACTOR ANIMATION PASSED:", actor_id)

    # Verify simultaneous playback.

    playback_checks = 0
    mouth_checks = 0
    root_checks = 0
    silent_mouth_checks = 0

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        t = (frame - 1) / fps

        for actor in actors:

            actor_id = actor["actor_id"]

            playback_checks += verify_snapshot(
                actor,
                playback[actor_id][frame]
            )

            mouth = actor["mouth_rig"]["controller"]

            from emotional_lipsync_config import EmotionalLipSyncConfig

            emotional_lipsync = EmotionalLipSyncConfig.enabled()

            expected = (
                get_speaker_pose(
                    cues,
                    actor_id,
                    t,
                    adaptive=emotional_lipsync
                )
                if actor["profile"].enabled("lip_sync")
                else (1.0, 1.0)
            )

            speaking_now = any(
                line["speaker"] == actor_id
                and line["start"] <= t < line["end"]
                for line in timeline
            )

            expressive_targets = expressive_mouth_targets[
                actor_id
            ]

            if emotional_lipsync and not speaking_now:
                if actor["profile"].enabled("lip_sync"):
                    expected = (0.80, 0.10)

            if expressive_targets:

                expressive_expected = expressive_targets[frame]

                if not speaking_now or expected[1] <= 0.10:

                    if max(
                        abs(a - b)
                        for a, b in zip(
                            expressive_expected,
                            expected
                        )
                    ) > TOLERANCE:

                        raise RuntimeError(
                            f"Protected mouth pose changed: "
                            f"{actor_id}: frame={frame}, "
                            f"time={t:.6f}, "
                            f"speaking={speaking_now}, "
                            f"expected={expected}, "
                            f"expressive={expressive_expected}"
                        )

                else:

                    expected = expressive_expected

            actual = (
                mouth.scale.x,
                mouth.scale.z
            )

            if max(
                abs(a - b)
                for a, b in zip(actual, expected)
            ) > TOLERANCE:

                raise RuntimeError(
                    f"Mouth mismatch: {actor_id}: {frame}"
                )

            mouth_checks += 1

            speaking = any(
                line["speaker"] == actor_id
                and line["start"] <= t < line["end"]
                for line in timeline
            )

            if not speaking:

                silent_mouth_checks += 1

            root = actor["rig"]["root"]

            if max(
                abs(a - b)
                for a, b in zip(
                    root.location,
                    root_positions[actor_id]
                )
            ) > TOLERANCE:

                raise RuntimeError("Actor position changed")

            root_checks += 1

    scene.frame_set(1)

    scene["emotion_gestures"] = emotion_gestures
    scene["multi_character_animation"] = True
    scene["natural_body_language"] = bool(
        natural_body_language
    )
    scene["natural_pose_animation"] = bool(natural_pose)
    scene["smooth_transition_animation"] = bool(smooth_transitions)
    scene["animated_actor_count"] = len(actors)

    return {
        "actors": len(actors),
        "emotion_gestures": emotion_gestures,
        "natural_body_language": bool(
            natural_body_language
        ),
        "torso_keyframes": sum(
            stats["torso_keyframes"]
            for stats in statistics.values()
        ),
        "smooth_transitions": bool(smooth_transitions),
        "frames": total,
        "actor_frames": total * len(actors),
        "isolation_checks": isolation_checks,
        "playback_checks": playback_checks,
        "mouth_checks": mouth_checks,
        "silent_mouth_checks": silent_mouth_checks,
        "root_checks": root_checks,
        "actor_statistics": statistics,
        "failed": 0
    }
