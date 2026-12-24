import bpy

from production_locomotion_coordinator import (
    ProductionLocomotionCoordinator
)

from production_walking_engine import (
    ProductionWalkingEngine
)

from walking_foot_transition_engine import (
    WalkingFootTransitionEngine
)


TOLERANCE = 0.0001


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


def animate_production_locomotion(
    scene,
    actors,
    manifest,
    timeline,
    instructions
):

    coordinator = ProductionLocomotionCoordinator(
        actors,
        manifest,
        instructions
    )

    walking_actors = coordinator.walking_actors()

    total_frames = int(manifest["total_frames"])
    fps = float(manifest["fps"])

    scene.frame_set(1)
    bpy.context.view_layer.update()

    engines = {}
    transitions = {}
    baselines = {}
    protected = {}
    expected = {}

    report = {
        **coordinator.statistics(),
        "frames": total_frames,
        "actor_frames": 0,
        "walking_frames": 0,
        "standing_frames": 0,
        "transition_frames": 0,
        "keyframes": 0,
        "protected_checks": 0,
        "playback_checks": 0,
        "maximum_target_error": 0.0,
        "maximum_penetration": 0.0,
        "maximum_protected_error": 0.0,
        "maximum_playback_error": 0.0,
        "maximum_pelvis_offset": 0.0,
        "distances": {},
        "failed": 0
    }

    # Initialize from the actual production pose.

    for actor in walking_actors:

        aid = actor["actor_id"]

        instruction = coordinator.scheduler.instructions[aid]

        engine = ProductionWalkingEngine(
            actor,
            speed_factor=instruction["speed_factor"]
        )

        engines[aid] = engine

        transitions[aid] = WalkingFootTransitionEngine(
            engine
        )

        baselines[aid] = {}
        protected[aid] = {}
        expected[aid] = {}

    # Capture original animation before writing new keys.

    for frame in range(1, total_frames + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        for actor in walking_actors:

            aid = actor["actor_id"]
            engine = engines[aid]

            baselines[aid][frame] = (
                engine.capture_baseline()
            )

            protected[aid][frame] = {
                obj.name: obj.matrix_basis.copy()
                for obj in actor["collection"].objects
                if obj not in engine.controllers
            }

    # Generate locomotion.

    for frame in range(1, total_frames + 1):

        scene.frame_set(frame)

        for actor in walking_actors:

            aid = actor["actor_id"]

            engine = engines[aid]

            engine.restore_baseline(
                baselines[aid][frame]
            )

            state = coordinator.evaluate(
                aid,
                frame,
                gesture_active=True
            )

            data = engine.evaluate(
                state["gait_time"]
            )

            feet = transitions[aid].evaluate(
                data,
                state
            )

            weight = state["pelvis_weight"]

            root_target = engine.root_rest.copy()

            root_target.translation += (
                data["root_offset"]
            )

            engine.root.matrix_world = root_target

            bpy.context.view_layer.update()

            body = data["body"]

            for obj in (
                engine.pelvis.upper_pelvis,
                engine.pelvis.lower_pelvis
            ):

                from mathutils import Vector

                obj.location += (
                    engine.pelvis.local_offset(
                        obj,
                        Vector(body["translation"]) * weight
                    )
                )

                obj.rotation_euler.y += (
                    body["rotation"][1] * weight
                )

                obj.rotation_euler.z += (
                    body["rotation"][2] * weight
                )

            bpy.context.view_layer.update()

            result = engine.pelvis.apply(
                feet["targets"],
                engine.pelvis.capture_baseline(),
                dt=1.0 / fps,
                immediate=True
            )

            if not result["all_targets_reached"]:

                raise RuntimeError(
                    f"Unreachable target: {aid}, {frame}"
                )

            report["maximum_target_error"] = max(
                report["maximum_target_error"],
                result["maximum_target_error"]
            )

            report["maximum_pelvis_offset"] = max(
                report["maximum_pelvis_offset"],
                result["offset_magnitude"]
            )

            for side in engine.SIDES:

                clearance = engine.sole_clearance(side)

                penetration = max(0.0, -clearance)

                report["maximum_penetration"] = max(
                    report["maximum_penetration"],
                    penetration
                )

                if penetration > TOLERANCE:

                    raise RuntimeError(
                        f"Ground penetration: {aid}, {frame}"
                    )

                if abs(
                    clearance - feet["clearances"][side]
                ) > TOLERANCE:

                    raise RuntimeError(
                        "Foot clearance mismatch"
                    )

                if result["legs"][side]["rotation_error"] > 0.001:

                    raise RuntimeError(
                        "Foot rotation mismatch"
                    )

            # Preserve existing arm and torso channels.

            for obj in (
                engine.rig["torso"],
                *engine.rig["arms"].values(),
                *engine.rig["elbows"].values()
            ):

                error = matrix_error(
                    obj.matrix_basis,
                    baselines[aid][frame][obj.name]
                )

                if error > TOLERANCE:

                    raise RuntimeError(
                        "Dialogue gesture modified"
                    )

            for name, original in protected[aid][frame].items():

                error = matrix_error(
                    bpy.data.objects[name].matrix_basis,
                    original
                )

                report["maximum_protected_error"] = max(
                    report["maximum_protected_error"],
                    error
                )

                report["protected_checks"] += 1

                if error > TOLERANCE:

                    raise RuntimeError(
                        f"Protected controller modified: {name}"
                    )

            # Key only root, pelvis and leg controllers.
            # Existing upper-body animation remains intact.

            modified = [
                engine.root,
                engine.pelvis.upper_pelvis,
                engine.pelvis.lower_pelvis,
                *[
                    obj
                    for joints in engine.pelvis.ik.joints.values()
                    for obj in joints.values()
                ]
            ]

            expected[aid][frame] = {}

            for obj in modified:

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
                            "Locomotion keyframe failed"
                        )

                    report["keyframes"] += 1

                expected[aid][frame][obj.name] = (
                    obj.matrix_basis.copy()
                )

            report["actor_frames"] += 1

            if state["standing"]:

                report["standing_frames"] += 1

            else:

                report["walking_frames"] += 1

                if state["state"] in (
                    "accelerating",
                    "decelerating"
                ):

                    report["transition_frames"] += 1

            report["distances"][aid] = (
                data["root_offset"].length
            )

        if frame % 60 == 0:

            print(
                "PRODUCTION LOCOMOTION FRAME:",
                frame,
                "/",
                total_frames
            )

    # Verify generated playback.

    for frame in range(1, total_frames + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        for aid, engine in engines.items():

            for name, target in expected[aid][frame].items():

                error = matrix_error(
                    bpy.data.objects[name].matrix_basis,
                    target
                )

                report["maximum_playback_error"] = max(
                    report["maximum_playback_error"],
                    error
                )

                report["playback_checks"] += 1

                if error > TOLERANCE:

                    raise RuntimeError(
                        "Locomotion playback mismatch"
                    )

            for side in engine.SIDES:

                if engine.sole_clearance(side) < -TOLERANCE:

                    raise RuntimeError(
                        "Playback ground penetration"
                    )

    scene.frame_set(1)
    bpy.context.view_layer.update()

    scene["production_locomotion"] = True

    print("=" * 60)
    print("PRODUCTION LOCOMOTION SUMMARY")
    print("=" * 60)

    for key, value in report.items():

        print(key.upper(), ":", value)

    print("PRODUCTION LOCOMOTION SUCCESS")

    return report
