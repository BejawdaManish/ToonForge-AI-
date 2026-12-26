import bpy
import math

from active_speaker_engine import ActiveSpeakerEngine
from full_body_gesture_coordinator import (
    FullBodyGestureCoordinator
)

from mathutils import Vector

from production_movement_coordinator import (
    ProductionMovementCoordinator
)

from contact_preserving_walking_engine import (
    ContactPreservingWalkingEngine
)

from production_turning_engine import (
    ProductionTurningEngine
)


TOLERANCE = 0.0001


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


def capture(controllers):

    return {
        obj.name: obj.matrix_basis.copy()
        for obj in controllers
    }


def restore(controllers, matrices):

    for obj in controllers:

        obj.matrix_basis = matrices[obj.name].copy()

    bpy.context.view_layer.update()


def capture_shape_keys(actor):

    values = {}

    for obj in actor["collection"].objects:

        if obj.type != "MESH":
            continue

        shape_keys = getattr(
            obj.data,
            "shape_keys",
            None
        )

        if shape_keys is None:
            continue

        for key in shape_keys.key_blocks:

            values[(obj.name, key.name)] = float(
                key.value
            )

    return values


def heading(root):

    forward = root.matrix_world.to_3x3() @ Vector(
        (0.0, -1.0, 0.0)
    )

    return math.degrees(
        math.atan2(forward.x, -forward.y)
    )


from emotional_contact_walking_engine import (
    EmotionalContactWalkingEngine
)


def animate_production_movement(
    scene,
    actors,
    manifest,
    timeline,
    instructions
):

    actors = list(actors)

    coordinator = ProductionMovementCoordinator(
        actors,
        manifest,
        instructions,
        timeline=timeline
    )

    total_frames = int(manifest["total_frames"])
    fps = float(manifest["fps"])

    speaker_engine = ActiveSpeakerEngine(
        [actor["actor_id"] for actor in actors],
        timeline
    )

    original_timing = (
        scene.frame_start,
        scene.frame_end,
        scene.render.fps,
        scene.render.fps_base
    )

    report = {
        **coordinator.statistics(),
        "walking_actors": len(coordinator.moving_actors()),
        "actor_frames": 0,
        "speaker_frames": 0,
        "listener_frames": 0,
        "idle_frames": 0,
        "speaking_movement_frames": 0,
        "listening_movement_frames": 0,
        "idle_movement_frames": 0,
        "dialogue_guard_checks": 0,
        "gesture_conflict_checks": 0,
        "gesture_clamped_axes": 0,
        "gesture_transition_checks": 0,
        "maximum_gesture_weight_change": 0.0,
        "arm_overlay_frames": 0,
        "torso_overlay_frames": 0,
        "turning_torso_overlay_frames": 0,
        "turning_torso_protection_checks": 0,
        "maximum_turning_torso_degrees": 0.0,
        "head_overlay_frames": 0,
        "head_overlay_keyframes": 0,
        "head_overlay_playback_checks": 0,
        "head_dialogue_protection_checks": 0,
        "maximum_head_overlay_degrees": 0.0,
        "maximum_head_overlay_error": 0.0,
        "torso_overlay_keyframes": 0,
        "torso_overlay_playback_checks": 0,
        "maximum_torso_overlay_degrees": 0.0,
        "maximum_torso_overlay_error": 0.0,
        "arm_overlay_keyframes": 0,
        "arm_overlay_playback_checks": 0,
        "arm_overlay_speaker_checks": 0,
        "arm_overlay_protected_checks": 0,
        "maximum_arm_overlay_degrees": 0.0,
        "maximum_arm_overlay_error": 0.0,
        "shape_key_checks": 0,
        "shape_key_actor_frames": 0,
        "maximum_shape_key_error": 0.0,
        "walking_frames": 0,
        "turning_frames": 0,
        "standing_frames": 0,
        "boundary_checks": 0,
        "protected_checks": 0,
        "playback_checks": 0,
        "keyframes": 0,
        "maximum_target_error": 0.0,
        "maximum_penetration": 0.0,
        "maximum_boundary_error": 0.0,
        "maximum_protected_error": 0.0,
        "maximum_playback_error": 0.0,
        "maximum_heading_error": 0.0,
        "distances": {},
        "final_headings": {},
        "failed": 0
    }

    actor_data = {}

    scene.frame_set(1)
    bpy.context.view_layer.update()

    for actor in coordinator.moving_actors():

        aid = actor["actor_id"]

        initial = ContactPreservingWalkingEngine(
            actor,
            duration=4.0
        )

        modified = [
            initial.root,
            initial.pelvis.upper_pelvis,
            initial.pelvis.lower_pelvis,
            *[
                obj
                for joints in initial.pelvis.ik.joints.values()
                for obj in joints.values()
            ]
        ]

        controllers = list(initial.controllers)

        head = actor["rig"]["head"]

        if head not in controllers:
            controllers.append(head)

        protected = [
            obj
            for obj in actor["collection"].objects
            if obj not in modified
        ]

        actor_data[aid] = {
            "actor": actor,
            "initial": initial,
            "modified": modified,
            "controllers": controllers,
            "protected": protected,
            "original": {},
            "expected": {},
            "protected_frames": {},
            "clearances": {},
            "arm_samples": {}
        }

    shape_key_baselines = {}

    # Capture existing animation before inserting movement keys.

    for frame in range(1, total_frames + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        shape_key_baselines[frame] = {
            actor["actor_id"]: capture_shape_keys(actor)
            for actor in actors
        }

        for data in actor_data.values():

            data["original"][frame] = capture(
                data["controllers"]
            )

            data["protected_frames"][frame] = capture(
                data["protected"]
            )

    # Generate physical movement independently for each actor.

    for aid, data in actor_data.items():

        scene.frame_set(1)
        bpy.context.view_layer.update()

        actor = data["actor"]
        initial = data["initial"]
        root = initial.root

        modified = data["modified"]
        controllers = data["controllers"]

        restore(
            controllers,
            data["original"][1]
        )

        initial.apply(
            0.0,
            arm_weight=0.0
        )

        ground = initial.ground_height

        expected_heading = heading(root)

        distance = 0.0

        previous_rotations = {}

        schedule = coordinator.scheduler.schedules[aid]

        for segment_index, segment in enumerate(schedule):

            mode = segment["mode"]
            start = segment["start_frame"]
            end = segment["end_frame"]

            baseline = capture(controllers)

            root_start = root.matrix_world.translation.copy()

            engine = None
            standing_engine = None

            previous_mode = (
                schedule[segment_index - 1]["mode"]
                if segment_index > 0
                else None
            )

            next_mode = (
                schedule[segment_index + 1]["mode"]
                if segment_index + 1 < len(schedule)
                else None
            )

            if mode == "stand":

                import os

                if os.getenv(
                    "TOONFORGE_FULL_BODY_COORDINATION", "0"
                ) == "1":

                    from physical_standing_coordination_engine import (
                        PhysicalStandingCoordinationEngine
                    )

                    from personality_standing_engine import (
                        resolve_standing_profile
                    )

                    profile = resolve_standing_profile(
                        actor["character_id"]
                    )

                    standing_engine = (
                        PhysicalStandingCoordinationEngine(
                            actor,
                            profile["personality"]
                        )
                    )

            if mode == "walk":

                if segment.get("emotion_movement", False):

                    speed_plan = coordinator.emotional_walking_plan(
                        aid,
                        start,
                        end
                    )

                    if speed_plan is None:
                        raise RuntimeError(
                            "Missing emotional walking speed plan"
                        )

                    engine = EmotionalContactWalkingEngine(
                        actor,
                        speed_plan,
                        fps,
                        ground_height=ground
                    )

                else:

                    engine = ContactPreservingWalkingEngine(
                        actor,
                        duration=segment["duration"],
                        speed_factor=segment["speed_factor"],
                        ground_height=ground
                    )

            elif mode == "turn":

                turning_plan = None

                if segment.get("emotion_movement", False):

                    turning_plan = coordinator.emotional_turning_plan(
                        aid,
                        start,
                        end
                    )

                    if turning_plan is None:

                        raise RuntimeError(
                            "Missing emotional turning plan"
                        )

                    if abs(
                        turning_plan["duration"]
                        - segment["duration"]
                    ) > 1e-9:

                        raise RuntimeError(
                            "Emotional turning duration mismatch"
                        )

                    report["emotional_turning_segments"] = (
                        report.get(
                            "emotional_turning_segments", 0
                        ) + 1
                    )

                    report["emotional_turning_planned_frames"] = (
                        report.get(
                            "emotional_turning_planned_frames", 0
                        ) + end - start + 1
                    )

                    report["dynamic_emotional_turning_planned_frames"] = (
                        report.get(
                            "dynamic_emotional_turning_planned_frames", 0
                        ) + turning_plan["dynamic_frames"]
                    )

                engine = ProductionTurningEngine(
                    actor,
                    angle=segment["angle"],
                    duration=segment["duration"],
                    ground_height=ground,
                    personality_movement=segment.get(
                        "personality_movement", False
                    ),
                    emotional_clock=(
                        turning_plan["clock"]
                        if turning_plan is not None
                        else None
                    ),
                    emotional_upper_body=(
                        turning_plan["upper_body"]
                        if turning_plan is not None
                        else None
                    )
                )

                expected_heading += segment["angle"]

            print(
                "PRODUCTION MOVEMENT:",
                aid,
                mode.upper(),
                start,
                "->",
                end
            )

            for frame in range(start, end + 1):

                elapsed = (frame - start) / fps

                if mode == "walk":

                    result = engine.apply(
                        elapsed,
                        dt=1.0 / fps,
                        arm_weight=0.0
                    )

                elif mode == "turn":

                    result = engine.apply(
                        elapsed,
                        dt=1.0 / fps,
                        head_weight=0.0,
                        torso_weight=0.0
                    )

                else:

                    restore(controllers, baseline)

                    result = None

                    if standing_engine is not None:

                        dialogue_state = speaker_engine.evaluate_actor(
                            aid,
                            (frame - 1) / fps
                        )

                        posture_profile = None

                        from emotional_animation_config import (
                            EmotionalAnimationConfig
                        )

                        if EmotionalAnimationConfig().enabled("posture"):

                            if coordinator.emotion_cache is None:

                                from emotion_movement_frame_cache import (
                                    EmotionMovementFrameCache
                                )

                                coordinator.emotion_cache = (
                                    EmotionMovementFrameCache(
                                        actors,
                                        timeline,
                                        manifest
                                    )
                                )

                            emotional_state = coordinator.evaluate_emotion(
                                aid,
                                frame
                            )

                            posture_profile = emotional_state[
                                "emotion_posture_profile"
                            ]

                        standing_result = standing_engine.apply(
                            elapsed=elapsed,
                            duration=(end - start) / fps,
                            dt=1.0 / fps,
                            previous_mode=previous_mode,
                            next_mode=next_mode,
                            role=dialogue_state["role"],
                            emotion_profile=posture_profile
                        )

                        report["physical_standing_frames"] = (
                            report.get(
                                "physical_standing_frames", 0
                            ) + 1
                        )

                        report["active_physical_standing_frames"] = (
                            report.get(
                                "active_physical_standing_frames", 0
                            ) + int(standing_result["active"])
                        )

                        report["maximum_standing_target_error"] = max(
                            report.get(
                                "maximum_standing_target_error", 0.0
                            ),
                            standing_result["maximum_target_error"]
                        )

                        report["maximum_standing_pelvis_displacement"] = max(
                            report.get(
                                "maximum_standing_pelvis_displacement", 0.0
                            ),
                            standing_result["pelvis_displacement"]
                        )

                if result is not None:

                    report["maximum_target_error"] = max(
                        report["maximum_target_error"],
                        result["maximum_target_error"]
                    )

                    report["maximum_penetration"] = max(
                        report["maximum_penetration"],
                        result["maximum_penetration"]
                    )

                if mode == "walk":

                    walking = engine.evaluate(elapsed)

                    data["arm_samples"][frame] = {
                        "arms": walking["arms"]["arms"],
                        "torso_twist": walking["arms"][
                            "torso_twist_radians"
                        ],
                        "progress": (
                            (frame - start) / (end - start)
                        )
                    }

                if mode == "turn":

                    turning = engine.evaluate(elapsed)

                    data.setdefault("turn_samples", {})[frame] = {
                        "yaw": turning["head"][
                            "head_yaw_radians"
                        ],
                        "pitch": turning["head"][
                            "head_pitch_radians"
                        ],
                        "torso_twist": turning["body"][
                            "torso_twist_radians"
                        ],
                        "progress": (
                            (frame - start) / (end - start)
                        )
                    }

                current = capture(modified)

                if frame in data["expected"]:

                    error = max(
                        matrix_error(
                            current[name],
                            data["expected"][frame][name]
                        )
                        for name in current
                    )

                    report["maximum_boundary_error"] = max(
                        report["maximum_boundary_error"],
                        error
                    )

                    report["boundary_checks"] += 1

                    if error > TOLERANCE:

                        raise RuntimeError(
                            f"Movement boundary mismatch: "
                            f"{aid}, {frame}, {error}"
                        )

                for obj in modified:

                    if obj.name in previous_rotations:

                        obj.rotation_euler.make_compatible(
                            previous_rotations[obj.name]
                        )

                    previous_rotations[obj.name] = (
                        obj.rotation_euler.copy()
                    )

                    for channel in (
                        "location",
                        "rotation_euler",
                        "scale"
                    ):

                        if not obj.keyframe_insert(
                            data_path=channel,
                            frame=frame
                        ):

                            raise RuntimeError(
                                "Movement keyframe failed"
                            )

                        report["keyframes"] += 1

                bpy.context.view_layer.update()

                data["expected"][frame] = capture(modified)

                data["clearances"][frame] = {
                    side: initial.sole_clearance(side)
                    for side in initial.SIDES
                }

            heading_error = abs(
                (
                    heading(root)
                    - expected_heading
                    + 180.0
                ) % 360.0 - 180.0
            )

            report["maximum_heading_error"] = max(
                report["maximum_heading_error"],
                heading_error
            )

            if heading_error > 0.001:

                raise RuntimeError(
                    f"Heading mismatch: {aid}"
                )

            if mode == "walk":

                distance += (
                    root.matrix_world.translation
                    - root_start
                ).length

        if len(data["expected"]) != total_frames:

            raise RuntimeError(
                f"Incomplete movement timeline: {aid}"
            )

        report["distances"][aid] = distance

        report["final_headings"][aid] = heading(root)

    # Verify actual playback and preserved animation channels.

    for frame in range(1, total_frames + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        for actor in actors:

            aid = actor["actor_id"]

            original_shapes = shape_key_baselines[frame][aid]

            current_shapes = capture_shape_keys(actor)

            if current_shapes.keys() != original_shapes.keys():

                raise RuntimeError(
                    f"Shape key structure changed: {aid}"
                )

            if current_shapes:

                report["shape_key_actor_frames"] += 1

            for key, original_value in original_shapes.items():

                error = abs(
                    current_shapes[key] - original_value
                )

                report["maximum_shape_key_error"] = max(
                    report["maximum_shape_key_error"],
                    error
                )

                report["shape_key_checks"] += 1

                if error > TOLERANCE:

                    raise RuntimeError(
                        f"Shape key animation modified: "
                        f"{aid}, {frame}, {key}, {error}"
                    )

        for aid, data in actor_data.items():

            dialogue = speaker_engine.evaluate_actor(
                aid,
                (frame - 1) / fps
            )

            role = dialogue["role"]

            state = coordinator.evaluate(
                aid,
                frame,
                speaking=role == "speaker",
                gesture_active=True
            )

            report[f"{role}_frames"] += 1

            if state["moving"]:

                movement_role = {
                    "speaker": "speaking",
                    "listener": "listening",
                    "idle": "idle"
                }[role]

                report[
                    f"{movement_role}_movement_frames"
                ] += 1

            for channel in (
                "arm_weight",
                "head_weight",
                "torso_weight"
            ):

                if state[channel] != 0.0:

                    raise RuntimeError(
                        f"Dialogue guard mismatch: "
                        f"{aid}, {frame}, {channel}"
                    )

                report["dialogue_guard_checks"] += 1

            report["actor_frames"] += 1

            if state["mode"] == "walk" and state["moving"]:

                report["walking_frames"] += 1

            elif state["mode"] == "turn" and state["moving"]:

                report["turning_frames"] += 1

            else:

                report["standing_frames"] += 1

            for obj in data["modified"]:

                error = matrix_error(
                    obj.matrix_basis,
                    data["expected"][frame][obj.name]
                )

                report["maximum_playback_error"] = max(
                    report["maximum_playback_error"],
                    error
                )

                report["playback_checks"] += 1

                if error > TOLERANCE:

                    raise RuntimeError(
                        f"Movement playback mismatch: "
                        f"{aid}, {frame}, {obj.name}, {error}"
                    )

            for obj in data["protected"]:

                error = matrix_error(
                    obj.matrix_basis,
                    data["protected_frames"][frame][obj.name]
                )

                report["maximum_protected_error"] = max(
                    report["maximum_protected_error"],
                    error
                )

                report["protected_checks"] += 1

                if error > TOLERANCE:

                    raise RuntimeError(
                        f"Protected animation modified: "
                        f"{aid}, {frame}, {obj.name}, {error}"
                    )

            initial = data["initial"]

            for side in initial.SIDES:

                clearance = initial.sole_clearance(side)

                penetration = max(0.0, -clearance)

                report["maximum_penetration"] = max(
                    report["maximum_penetration"],
                    penetration
                )

                if penetration > TOLERANCE:

                    raise RuntimeError(
                        f"Ground penetration: "
                        f"{aid}, {frame}, {side}"
                    )

                if abs(
                    clearance
                    - data["clearances"][frame][side]
                ) > TOLERANCE:

                    raise RuntimeError(
                        f"Foot clearance playback mismatch: "
                        f"{aid}, {frame}, {side}"
                    )

    # Apply additive arm animation only after the
    # original physical movement verification.

    gesture_engine = FullBodyGestureCoordinator()

    from segment_gesture_coordinator import (
        SegmentGestureCoordinator
    )

    segment_gesture_engines = {
        aid: SegmentGestureCoordinator(
            data["actor"]["character_id"]
        )
        for aid, data in actor_data.items()
    }

    gesture_segments = {
        aid: {
            frame: coordinator.scheduler.evaluate(
                aid, frame
            )
            for frame in range(1, total_frames + 1)
        }
        for aid in actor_data
    }

    overlay_data = {}

    for aid, data in actor_data.items():

        rig = data["actor"]["rig"]

        arms = [
            obj
            for side in ("Left", "Right")
            for obj in (
                rig["arms"][side],
                rig["elbows"][side]
            )
        ]

        overlay_data[aid] = {
            "arms": arms,
            "torso": rig["torso"],
            "head": rig["head"],
            "head_original": {},
            "head_expected": {},
            "torso_original": {},
            "torso_expected": {},
            "original": {},
            "expected": {},
            "protected": [
                obj
                for obj in data["actor"]["collection"].objects
                if obj not in arms
                and obj != rig["torso"]
                and obj != rig["head"]
            ],
            "protected_frames": {}
        }

    # Capture the complete baseline before inserting
    # any additional animation keys.

    for frame in range(1, total_frames + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        for overlay in overlay_data.values():

            overlay["head_original"][frame] = (
                overlay["head"].rotation_euler.copy()
            )

            overlay["torso_original"][frame] = (
                overlay["torso"].rotation_euler.copy()
            )

            overlay["original"][frame] = {
                obj.name: obj.rotation_euler.copy()
                for obj in overlay["arms"]
            }

            overlay["protected_frames"][frame] = capture(
                overlay["protected"]
            )

    for aid, overlay in overlay_data.items():

        data = actor_data[aid]
        rig = data["actor"]["rig"]

        weights = {}

        segment_engine = segment_gesture_engines[aid]
        frame_segments = gesture_segments[aid]

        for frame in range(1, total_frames + 1):

            time = (frame - 1) / fps

            role = speaker_engine.evaluate_actor(
                aid, time
            )["role"]

            gesture_engine = segment_gesture_engines[
                aid
            ].resolve(
                gesture_segments[aid][frame]
            )

            sample = data["arm_samples"].get(frame)

            weight = 0.0

            if sample is not None:

                original = overlay["original"][frame]

                rest = overlay["original"][1]

                activity = max(
                    abs(
                        original[obj.name][axis]
                        - rest[obj.name][axis]
                    )
                    for obj in overlay["arms"]
                    for axis in range(3)
                )

                activity = min(
                    1.0,
                    activity / math.radians(20.0)
                )

                clearance = gesture_engine.dialogue_clearance(
                    aid,
                    time,
                    speaker_engine.timeline
                )

                weight = gesture_engine.evaluate(
                    role,
                    "walk",
                    sample["progress"],
                    gesture_activity=activity,
                    dialogue_clearance=clearance
                )["arm_weight"]

            weights[frame] = weight

        smoothed_weights = segment_engine.smooth_weights(
            weights,
            frame_segments,
            fps
        )

        for frame in range(1, total_frames + 1):

            scene.frame_set(frame)
            bpy.context.view_layer.update()

            weight = smoothed_weights[frame]

            assert 0.0 <= weight <= weights[frame]

            report["gesture_transition_checks"] += 1

            if frame > 1:

                change = abs(
                    weight - smoothed_weights[frame - 1]
                )

                report["maximum_gesture_weight_change"] = max(
                    report["maximum_gesture_weight_change"],
                    change
                )

            gesture_engine = segment_gesture_engines[
                aid
            ].resolve(
                gesture_segments[aid][frame]
            )

            sample = data["arm_samples"].get(frame)

            arm_emotion_multiplier = 1.0
            torso_emotion_multiplier = 1.0

            emotion_segment = gesture_segments[aid][frame]

            if (
                sample is not None
                and emotion_segment["mode"] == "walk"
                and emotion_segment.get("emotion_movement", False)
            ):

                emotion_state = coordinator.evaluate_emotion(
                    aid,
                    frame,
                    base_speed=emotion_segment["base_speed_factor"],
                    personality_movement=emotion_segment.get(
                        "personality_movement", False
                    )
                )

                arm_emotion_multiplier = emotion_state[
                    "emotion_arm_swing_multiplier"
                ]

                torso_emotion_multiplier = emotion_state[
                    "emotion_torso_motion_multiplier"
                ]

                assert 0.65 <= arm_emotion_multiplier <= 1.15 + 1e-9
                assert 0.70 <= torso_emotion_multiplier <= 1.15 + 1e-9

                report["emotional_overlay_frames"] = (
                    report.get("emotional_overlay_frames", 0) + 1
                )

                if (
                    abs(arm_emotion_multiplier - 1.0) > 1e-9
                    or abs(torso_emotion_multiplier - 1.0) > 1e-9
                ):

                    report["dynamic_emotional_overlay_frames"] = (
                        report.get(
                            "dynamic_emotional_overlay_frames", 0
                        ) + 1
                    )

            role = speaker_engine.evaluate_actor(
                aid,
                (frame - 1) / fps
            )["role"]

            if role == "speaker":

                assert weight == 0.0

                report["arm_overlay_speaker_checks"] += 1

            if weight > 0.0:

                report["arm_overlay_frames"] += 1

            for side in ("Left", "Right"):

                shoulder = rig["arms"][side]
                elbow = rig["elbows"][side]

                for obj, channel in (
                    (shoulder, "shoulder_pitch_radians"),
                    (elbow, "elbow_flexion_radians")
                ):

                    original = overlay["original"][frame][
                        obj.name
                    ].copy()

                    delta = 0.0

                    if sample is not None:

                        delta = (
                            -sample["arms"][side][channel]
                            * weight
                            * arm_emotion_multiplier
                        )

                    joint = (
                        "shoulder"
                        if obj == shoulder
                        else "elbow"
                    )

                    resolved = gesture_engine.resolve_overlay(
                        joint,
                        original,
                        (delta, 0.0, 0.0)
                    )

                    delta = resolved["primary_offset"][0]

                    original.x += delta

                    report["gesture_conflict_checks"] += 1

                    report["gesture_clamped_axes"] += (
                        resolved["clamped_axes"]
                    )

                    obj.rotation_euler = original

                    if not obj.keyframe_insert(
                        data_path="rotation_euler",
                        index=0,
                        frame=frame
                    ):

                        raise RuntimeError(
                            "Arm overlay keyframe failed"
                        )

                    report["arm_overlay_keyframes"] += 1

                    report["maximum_arm_overlay_degrees"] = max(
                        report["maximum_arm_overlay_degrees"],
                        abs(math.degrees(delta))
                    )

            bpy.context.view_layer.update()

            torso = overlay["torso"]

            torso_rotation = (
                overlay["torso_original"][frame].copy()
            )

            torso_delta = 0.0

            if sample is not None:

                torso_delta = (
                    sample["torso_twist"]
                    * weight
                    * 0.4
                    * torso_emotion_multiplier
                )

            if role == "speaker":

                assert torso_delta == 0.0

            turn_sample = data.get("turn_samples", {}).get(frame)

            if turn_sample is not None:

                torso_delta = 0.0

                if role == "idle":

                    clearance = 1.0
                    time = (frame - 1) / fps

                    for line in speaker_engine.timeline:

                        start_time = float(line["start"])
                        end_time = float(line["end"])

                        if start_time <= time <= end_time:
                            clearance = 0.0
                            break

                        distance = min(
                            abs(time - start_time),
                            abs(time - end_time)
                        )

                        clearance = min(
                            clearance,
                            distance / gesture_engine.transition_duration
                        )

                    turn_weight = gesture_engine.evaluate(
                        role,
                        "turn",
                        turn_sample["progress"],
                        dialogue_clearance=clearance
                    )["torso_weight"]

                    torso_delta = (
                        turn_sample["torso_twist"] * turn_weight
                    )

                else:

                    report["turning_torso_protection_checks"] += 1

            resolved = gesture_engine.resolve_overlay(
                "torso",
                torso_rotation,
                (0.0, 0.0, torso_delta)
            )

            torso_delta = resolved["primary_offset"][2]

            if turn_sample is not None:

                if role != "idle":
                    assert torso_delta == 0.0

                if abs(torso_delta) > 1e-8:

                    report["turning_torso_overlay_frames"] += 1

                report["maximum_turning_torso_degrees"] = max(
                    report["maximum_turning_torso_degrees"],
                    abs(math.degrees(torso_delta))
                )


            torso_rotation.z += torso_delta

            report["gesture_conflict_checks"] += 1

            report["gesture_clamped_axes"] += (
                resolved["clamped_axes"]
            )

            torso.rotation_euler = torso_rotation

            if not torso.keyframe_insert(
                data_path="rotation_euler",
                index=2,
                frame=frame
            ):

                raise RuntimeError(
                    "Torso overlay keyframe failed"
                )

            report["torso_overlay_keyframes"] += 1

            if abs(torso_delta) > 1e-8:

                report["torso_overlay_frames"] += 1

            report["maximum_torso_overlay_degrees"] = max(
                report["maximum_torso_overlay_degrees"],
                abs(math.degrees(torso_delta))
            )

            bpy.context.view_layer.update()

            head = overlay["head"]

            head_rotation = (
                overlay["head_original"][frame].copy()
            )

            gesture_engine = segment_gesture_engines[aid].resolve(gesture_segments[aid][frame])

            turn = data.get("turn_samples", {}).get(frame)

            yaw_delta = 0.0
            pitch_delta = 0.0

            if turn is not None and role == "idle":

                time = (frame - 1) / fps

                clearance = 1.0

                for line in speaker_engine.timeline:

                    start_time = float(line["start"])
                    end_time = float(line["end"])

                    if start_time <= time <= end_time:

                        clearance = 0.0
                        break

                    distance = min(
                        abs(time - start_time),
                        abs(time - end_time)
                    )

                    clearance = min(
                        clearance,
                        distance / gesture_engine.transition_duration
                    )

                head_weight = gesture_engine.evaluate(
                    role,
                    "turn",
                    turn["progress"],
                    dialogue_clearance=clearance
                )["head_weight"]

                yaw_delta = max(
                    -math.radians(10.0),
                    min(
                        math.radians(10.0),
                        turn["yaw"] * head_weight
                    )
                )

                pitch_delta = turn["pitch"] * head_weight

            if role != "idle":

                assert yaw_delta == 0.0
                assert pitch_delta == 0.0

                report["head_dialogue_protection_checks"] += 1

            resolved = gesture_engine.resolve_overlay(
                "head",
                head_rotation,
                (pitch_delta, 0.0, yaw_delta)
            )

            pitch_delta = resolved["primary_offset"][0]
            yaw_delta = resolved["primary_offset"][2]

            head_rotation.z += yaw_delta
            head_rotation.x += pitch_delta

            report["gesture_conflict_checks"] += 1

            report["gesture_clamped_axes"] += (
                resolved["clamped_axes"]
            )

            head.rotation_euler = head_rotation

            for axis in (0, 2):

                if not head.keyframe_insert(
                    data_path="rotation_euler",
                    index=axis,
                    frame=frame
                ):

                    raise RuntimeError(
                        "Head overlay keyframe failed"
                    )

                report["head_overlay_keyframes"] += 1

            magnitude = math.hypot(
                yaw_delta, pitch_delta
            )

            if magnitude > 1e-8:

                report["head_overlay_frames"] += 1

            report["maximum_head_overlay_degrees"] = max(
                report["maximum_head_overlay_degrees"],
                math.degrees(magnitude)
            )

            bpy.context.view_layer.update()

            overlay["head_expected"][frame] = (
                head.matrix_basis.copy()
            )

            overlay["torso_expected"][frame] = (
                torso.matrix_basis.copy()
            )

            overlay["expected"][frame] = capture(
                overlay["arms"]
            )

    # Verify the additive overlay and ensure that
    # all non-arm local transforms remain unchanged.

    for frame in range(1, total_frames + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        for aid, overlay in overlay_data.items():

            head_error = matrix_error(
                overlay["head"].matrix_basis,
                overlay["head_expected"][frame]
            )

            report["maximum_head_overlay_error"] = max(
                report["maximum_head_overlay_error"],
                head_error
            )

            report["head_overlay_playback_checks"] += 1

            if head_error > TOLERANCE:

                raise RuntimeError(
                    f"Head overlay playback mismatch: "
                    f"{aid}, {frame}, {head_error}"
                )

            torso_error = matrix_error(
                overlay["torso"].matrix_basis,
                overlay["torso_expected"][frame]
            )

            report["maximum_torso_overlay_error"] = max(
                report["maximum_torso_overlay_error"],
                torso_error
            )

            report["torso_overlay_playback_checks"] += 1

            if torso_error > TOLERANCE:

                raise RuntimeError(
                    f"Torso overlay playback mismatch: "
                    f"{aid}, {frame}, {torso_error}"
                )

            for obj in overlay["arms"]:

                error = matrix_error(
                    obj.matrix_basis,
                    overlay["expected"][frame][obj.name]
                )

                report["maximum_arm_overlay_error"] = max(
                    report["maximum_arm_overlay_error"],
                    error
                )

                report["arm_overlay_playback_checks"] += 1

                if error > TOLERANCE:

                    raise RuntimeError(
                        f"Arm overlay playback mismatch: "
                        f"{aid}, {frame}, {obj.name}"
                    )

            for obj in overlay["protected"]:

                error = matrix_error(
                    obj.matrix_basis,
                    overlay["protected_frames"][frame][obj.name]
                )

                report["arm_overlay_protected_checks"] += 1

                if error > TOLERANCE:

                    raise RuntimeError(
                        f"Arm overlay modified protected object: "
                        f"{aid}, {frame}, {obj.name}"
                    )

        for actor in actors:

            original = shape_key_baselines[frame][
                actor["actor_id"]
            ]

            current = capture_shape_keys(actor)

            if current.keys() != original.keys():

                raise RuntimeError(
                    "Arm overlay changed shape key structure"
                )

            for key in original:

                if abs(current[key] - original[key]) > TOLERANCE:

                    raise RuntimeError(
                        "Arm overlay changed shape key animation"
                    )

    if original_timing != (
        scene.frame_start,
        scene.frame_end,
        scene.render.fps,
        scene.render.fps_base
    ):

        raise RuntimeError("Production timing modified")

    scene.frame_set(1)
    bpy.context.view_layer.update()

    scene["production_movement"] = True
    scene["production_locomotion"] = True

    print("=" * 60)
    print("PRODUCTION MOVEMENT SUMMARY")
    print("=" * 60)

    for key, value in report.items():

        print(key.upper(), ":", value)

    print("TOONFORGE PRODUCTION MOVEMENT SUCCESS")

    return report
