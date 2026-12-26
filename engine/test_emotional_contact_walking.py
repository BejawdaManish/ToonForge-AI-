import sys
import math
import bpy

sys.path.insert(0, "engine")

from multi_character_loader import load_character

from full_body_assembly_engine import assemble_full_body

from body_controller_engine import build_body_controllers

from emotional_contact_walking_engine import (
    EmotionalContactWalkingEngine
)


FPS = 30

DURATION = 4.0

INTERVALS = int(FPS * DURATION)

TOLERANCE = 0.0001

SCENARIOS = (
    ("constant_neutral", 0.0),
    ("fast_to_slow", 1.0),
    ("slow_to_fast", -1.0)
)

total_frames = 0
total_support_checks = 0
total_placement_checks = 0

maximum_target_error = 0.0
maximum_penetration = 0.0
maximum_support_drift = 0.0
maximum_endpoint_error = 0.0

for name, direction in SCENARIOS:

    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene

    actor = load_character(
        scene,
        "A",
        "college_student_01"
    )

    assemble_full_body(scene, actor)

    build_body_controllers(
        scene,
        actor["rig"],
        actor=actor
    )

    bpy.context.view_layer.update()

    speeds = {
        index + 1: (
            0.75
            + direction * 0.15
            * math.cos(
                math.pi * index / INTERVALS
            )
        )
        for index in range(INTERVALS + 1)
    }

    values = list(speeds.values())

    resolved_speed = math.fsum(
        (a + b) / 2.0
        for a, b in zip(values, values[1:])
    ) / INTERVALS

    plan = {
        "actor_id": "A",
        "duration": DURATION,
        "emotion_movement": True,
        "resolved_speed_factor": resolved_speed,
        "frame_speeds": speeds
    }

    engine = EmotionalContactWalkingEngine(
        actor,
        plan,
        FPS
    )

    placements = [
        dict(item)
        for item in engine.placements
    ]

    previous = {}

    previous_gait = 0.0

    initial_root = None

    scenario_drift = 0.0

    maximum_gait_difference = 0.0

    for frame in range(INTERVALS + 1):

        elapsed = frame / FPS

        result = engine.apply(
            elapsed,
            dt=1.0 / FPS
        )

        data = engine.evaluate(elapsed)

        transition = data["transition"]

        gait = transition["gait_time"]

        assert gait >= previous_gait - 1e-9

        previous_gait = gait

        maximum_gait_difference = max(
            maximum_gait_difference,
            abs(
                gait
                - transition["original_gait_time"]
            )
        )

        assert engine.placements == placements

        total_placement_checks += 1

        maximum_target_error = max(
            maximum_target_error,
            result["maximum_target_error"]
        )

        maximum_penetration = max(
            maximum_penetration,
            result["maximum_penetration"]
        )

        planted_count = 0

        for side in engine.SIDES:

            foot = data["walking"]["feet"][side]

            planted = foot["planted"]

            ankle = engine.pelvis.ik.joints[side]["Ankle"]

            position = (
                ankle.matrix_world.translation.copy()
            )

            if planted:

                planted_count += 1

                if (
                    side in previous
                    and previous[side]["planted"]
                ):

                    drift = (
                        position
                        - previous[side]["position"]
                    ).length

                    scenario_drift = max(
                        scenario_drift,
                        drift
                    )

                    assert drift <= TOLERANCE

                    total_support_checks += 1

            previous[side] = {
                "position": position,
                "planted": planted
            }

        assert planted_count >= 1

        root_position = (
            engine.root.matrix_world.translation.copy()
        )

        if frame == 0:

            initial_root = root_position.copy()

        if frame in (0, INTERVALS):

            assert planted_count == 2

            assert transition["standing"]

            assert data["body"]["translation"] == (
                0.0, 0.0, 0.0
            )

        if frame == INTERVALS:

            displacement = (
                root_position - initial_root
            )

            expected = (
                engine.forward * engine.distance
            )

            endpoint_error = (
                displacement - expected
            ).length

            maximum_endpoint_error = max(
                maximum_endpoint_error,
                endpoint_error
            )

            assert endpoint_error <= TOLERANCE

        total_frames += 1

    maximum_support_drift = max(
        maximum_support_drift,
        scenario_drift
    )

    if direction == 0.0:

        assert maximum_gait_difference == 0.0

    else:

        assert maximum_gait_difference > 0.01

    print("SCENARIO:", name)
    print("RESOLVED SPEED:", resolved_speed)
    print("DISTANCE:", engine.distance)
    print("STEP COUNT:", engine.step_count)
    print("MAXIMUM GAIT DIFFERENCE:", maximum_gait_difference)
    print("MAXIMUM SUPPORT DRIFT:", scenario_drift)
    print("RESULT: PASSED")


assert maximum_target_error <= TOLERANCE

assert maximum_penetration <= TOLERANCE

print("=" * 60)
print("EMOTIONAL CONTACT WALKING SUMMARY")
print("=" * 60)

print("SCENARIOS:", len(SCENARIOS))
print("FRAME CHECKS:", total_frames)
print("SUPPORT CHECKS:", total_support_checks)
print("FIXED PLACEMENT CHECKS:", total_placement_checks)
print("MAXIMUM TARGET ERROR:", maximum_target_error)
print("MAXIMUM PENETRATION:", maximum_penetration)
print("MAXIMUM SUPPORT DRIFT:", maximum_support_drift)
print("MAXIMUM ENDPOINT ERROR:", maximum_endpoint_error)
print("FAILED: 0")

print("TOONFORGE EMOTIONAL CONTACT WALKING SUCCESS")
