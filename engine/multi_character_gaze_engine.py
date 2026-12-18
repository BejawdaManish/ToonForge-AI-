
import bpy
import math

from gaze_controller_engine import (
    GazeControllerEngine
)

from world_space_gaze_engine import (
    WorldSpaceGazeEngine
)

from adaptive_gaze_limits_engine import (
    AdaptiveGazeLimitsEngine
)

from personality_gaze_engine import (
    PersonalityGazeEngine
)

from gaze_transition_engine import (
    GazeTransitionEngine
)

from gaze_target_engine import (
    GazeTargetEngine
)


from conversational_attention_engine import (
    ConversationalAttentionEngine
)

from attention_stabilization_engine import (
    AttentionStabilizationEngine
)

TOLERANCE = 0.0001


def matrix_values(obj):

    return tuple(
        value
        for row in obj.matrix_world
        for value in row
    )


def animate_multi_character_gaze(
    scene,
    actors,
    manifest,
    timeline,
    active_speaker_awareness=False
):

    actors = list(actors)

    total = manifest["total_frames"]
    fps = manifest["fps"]

    if len(actors) < 2:
        raise ValueError("Insufficient actors")

    systems = {}
    protected = {}
    baseline = {}
    expected = {}

    scene.frame_set(1)

    # Preserve all existing animation except
    # iris, pupil and eye highlight geometry.

    moving_names = {
        f"{side}_{suffix}"
        for side in ("Left", "Right")
        for suffix in (
            "Eye_Iris",
            "Pupil",
            "Eye_Highlight"
        )
    }

    for actor in actors:

        actor_id = actor["actor_id"]

        protected[actor_id] = (
            list(actor["controllers"])
            + [
                obj
                for name, obj in actor["objects"].items()
                if name not in moving_names
            ]
        )

    print("STAGE 1: BASELINE CAPTURE")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        baseline[frame] = {
            obj.name: matrix_values(obj)
            for objects in protected.values()
            for obj in objects
        }

    scene.frame_set(1)

    print("STAGE 2: GAZE INITIALIZATION")

    for index, actor in enumerate(actors):

        actor_id = actor["actor_id"]

        eyes = [
            actor["face"]["eyes"][side]["controller"]
            for side in ("Left", "Right")
        ]

        original_scales = [
            eye.scale.copy() for eye in eyes
        ]

        try:

            for eye in eyes:
                eye.scale = (1, 1, 1)

            bpy.context.view_layer.update()

            gaze = GazeControllerEngine(
                scene,
                actor["rig"],
                actor["face"],
                actor=actor
            )

            adaptive = AdaptiveGazeLimitsEngine(
                gaze
            )

        finally:

            for eye, scale in zip(
                eyes, original_scales
            ):
                eye.scale = scale

            bpy.context.view_layer.update()

        systems[actor_id] = {
            "gaze": gaze,
            "tracker": WorldSpaceGazeEngine(gaze),
            "adaptive": adaptive,
            "personality": PersonalityGazeEngine(
                actor["profile"].type
            ),
            "transition": GazeTransitionEngine(),
            "phase_offset": index * 0.73
        }

        for controller in gaze.controls.values():

            assert controller["actor_id"] == actor_id

            assert (
                actor["collection"]
                in controller.users_collection
            )

        print("GAZE ACTOR READY:", actor_id)

    if active_speaker_awareness:

        targets = ConversationalAttentionEngine(
            actors, timeline,
            transition_duration=0.35
        )

        stabilizer = AttentionStabilizationEngine(
            maximum_speed=120.0
        )

    else:

        targets = GazeTargetEngine(
            actors, timeline
        )

        stabilizer = None

    attention_checks = 0
    attention_limited_frames = 0
    attention_fallback_frames = 0
    maximum_attention_speed = 0.0

    print("STAGE 3: CONVERSATIONAL GAZE")

    keyframes = 0
    target_checks = 0
    envelope_checks = 0
    speed_checks = 0
    invalid_targets = 0
    limited_targets = 0

    roles = {
        "speaker": 0,
        "listener": 0,
        "idle": 0
    }

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        time = (frame - 1) / fps

        expected[frame] = {}

        for actor in actors:

            actor_id = actor["actor_id"]
            system = systems[actor_id]

            target = targets.evaluate(
                actor_id, time
            )

            if active_speaker_awareness:

                stable = stabilizer.update(
                    actor_id,
                    target["direction"],
                    1.0 / fps
                )

                target["target"] = (
                    target["origin"]
                    + stable["direction"] * 5.0
                )

                assert stable["angular_speed"] <= 120.5

                maximum_attention_speed = max(
                    maximum_attention_speed,
                    stable["angular_speed"]
                )

                attention_checks += 1

                if stable["limited"]:
                    attention_limited_frames += 1

                if target["fallback"]:
                    attention_fallback_frames += 1

            role = target["role"]

            roles[role] += 1

            if role != "idle":

                assert target["target_id"] != actor_id
                target_checks += 1

            tracking = system["tracker"].evaluate(
                target["target"]
            )

            for side, state in tracking.items():

                if not state["valid"]:
                    invalid_targets += 1

                elif state["limited"]:
                    limited_targets += 1

            previous = {
                side: dict(state)
                for side, state in
                system["transition"].states.items()
            }

            result = system["transition"].apply(
                system["tracker"],
                system["adaptive"],
                system["personality"],
                target["target"],
                time,
                1.0 / fps,
                role=role,
                emotion=target["emotion"],
                phase_offset=system["phase_offset"]
            )

            for side, state in result["eyes"].items():

                yaw = state["yaw"]
                pitch = state["pitch"]

                yl = state["yaw_limit"]
                pl = state["pitch_limit"]

                envelope = (
                    (yaw / yl if yl else 0.0) ** 2
                    + (pitch / pl if pl else 0.0) ** 2
                )

                assert envelope <= 1.000001

                envelope_checks += 1

                velocity = math.hypot(
                    yaw - previous[side]["yaw"],
                    pitch - previous[side]["pitch"]
                ) * fps

                maximum_speed = (
                    system["transition"].maximum_speed
                    * result["behaviour"]["motion_speed"]
                )

                assert velocity <= maximum_speed + 0.001

                speed_checks += 1

                controller = (
                    system["gaze"].controls[side]
                )

                expected[frame][controller.name] = (
                    tuple(controller.rotation_euler)
                )

                if not controller.keyframe_insert(
                    data_path="rotation_euler",
                    frame=frame
                ):
                    raise RuntimeError(
                        "Gaze keyframe failed"
                    )

                keyframes += 1

    print("STAGE 4: PLAYBACK VERIFICATION")

    protected_checks = 0
    playback_checks = 0
    maximum_protected_error = 0.0
    maximum_playback_error = 0.0

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        for objects in protected.values():

            for obj in objects:

                actual = matrix_values(obj)
                original = baseline[frame][obj.name]

                error = max(
                    abs(a - b)
                    for a, b in zip(actual, original)
                )

                maximum_protected_error = max(
                    maximum_protected_error,
                    error
                )

                assert error <= TOLERANCE, (
                    f"Protected animation changed: "
                    f"{obj.name}, frame {frame}"
                )

                protected_checks += 1

        for name, rotation in expected[frame].items():

            controller = bpy.data.objects[name]

            error = max(
                abs(a - b)
                for a, b in zip(
                    controller.rotation_euler,
                    rotation
                )
            )

            maximum_playback_error = max(
                maximum_playback_error,
                error
            )

            assert error <= TOLERANCE

            playback_checks += 1

    scene.frame_set(1)

    scene["multi_character_gaze"] = True

    scene["active_speaker_awareness"] = (
        active_speaker_awareness
    )

    return {
        "actors": len(actors),
        "frames": total,
        "actor_frames": total * len(actors),
        "gaze_controllers": len(actors) * 2,
        "gaze_keyframes": keyframes,
        "target_checks": target_checks,
        "envelope_checks": envelope_checks,
        "speed_checks": speed_checks,
        "protected_checks": protected_checks,
        "playback_checks": playback_checks,
        "invalid_targets": invalid_targets,
        "limited_targets": limited_targets,
        "speaker_frames": roles["speaker"],
        "listener_frames": roles["listener"],
        "idle_frames": roles["idle"],
        "maximum_protected_error":
            maximum_protected_error,
        "maximum_playback_error":
            maximum_playback_error,
        "active_speaker_awareness":
            active_speaker_awareness,

        "attention_checks":
            attention_checks,

        "attention_limited_frames":
            attention_limited_frames,

        "attention_fallback_frames":
            attention_fallback_frames,

        "maximum_attention_speed":
            maximum_attention_speed,

        "failed": 0
    }
