import bpy
import math

from active_speaker_engine import ActiveSpeakerEngine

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
        instructions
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
            "clearances": {}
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

        for segment in schedule:

            mode = segment["mode"]
            start = segment["start_frame"]
            end = segment["end_frame"]

            baseline = capture(controllers)

            root_start = root.matrix_world.translation.copy()

            engine = None

            if mode == "walk":

                engine = ContactPreservingWalkingEngine(
                    actor,
                    duration=segment["duration"],
                    speed_factor=segment["speed_factor"],
                    ground_height=ground
                )

            elif mode == "turn":

                engine = ProductionTurningEngine(
                    actor,
                    angle=segment["angle"],
                    duration=segment["duration"],
                    ground_height=ground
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

                if result is not None:

                    report["maximum_target_error"] = max(
                        report["maximum_target_error"],
                        result["maximum_target_error"]
                    )

                    report["maximum_penetration"] = max(
                        report["maximum_penetration"],
                        result["maximum_penetration"]
                    )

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
