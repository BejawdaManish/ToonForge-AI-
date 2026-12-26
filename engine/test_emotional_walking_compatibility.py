import sys
import bpy

sys.path.insert(0, "engine")

from multi_character_loader import load_character
from full_body_assembly_engine import assemble_full_body
from body_controller_engine import build_body_controllers

from contact_preserving_walking_engine import (
    ContactPreservingWalkingEngine
)

from emotional_contact_walking_engine import (
    EmotionalContactWalkingEngine
)


CHARACTERS = (
    "athlete_01",
    "businessman_01",
    "college_student_01",
    "developer_01",
    "doctor_01",
    "gamer_01",
    "scientist_01",
    "student_01",
    "tall_student_01",
    "teacher_01",
    "traveller_01"
)

FPS = 30
DURATION = 4.0
INTERVALS = int(FPS * DURATION)

SPEEDS = (0.5, 0.75, 1.0, 1.5)

TOLERANCE = 0.0001

frame_checks = 0
target_checks = 0
transition_checks = 0
body_checks = 0
arm_checks = 0
placement_checks = 0
scenarios = 0
passed = 0

maximum_root_error = 0.0
maximum_target_error = 0.0

for character in CHARACTERS:

    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene

    actor = load_character(
        scene,
        "A",
        character
    )

    assemble_full_body(scene, actor)

    build_body_controllers(
        scene,
        actor["rig"],
        actor=actor
    )

    bpy.context.view_layer.update()

    for speed in SPEEDS:

        legacy = ContactPreservingWalkingEngine(
            actor,
            duration=DURATION,
            speed_factor=speed
        )

        plan = {
            "actor_id": "A",
            "duration": DURATION,
            "emotion_movement": True,
            "resolved_speed_factor": speed,
            "frame_speeds": {
                frame + 1: speed
                for frame in range(INTERVALS + 1)
            }
        }

        emotional = EmotionalContactWalkingEngine(
            actor,
            plan,
            FPS
        )

        assert legacy.distance == emotional.distance

        assert legacy.step_count == emotional.step_count

        assert legacy.placements == emotional.placements

        placement_checks += 1

        for frame in range(INTERVALS + 1):

            elapsed = frame / FPS

            expected = legacy.evaluate(elapsed)

            result = emotional.evaluate(elapsed)

            root_error = (
                expected["root_offset"]
                - result["root_offset"]
            ).length

            maximum_root_error = max(
                maximum_root_error,
                root_error
            )

            assert root_error <= TOLERANCE

            for side in legacy.SIDES:

                expected_target = expected["targets"][side]

                actual_target = result["targets"][side]

                error = max(
                    abs(
                        expected_target[row][column]
                        - actual_target[row][column]
                    )
                    for row in range(4)
                    for column in range(4)
                )

                maximum_target_error = max(
                    maximum_target_error,
                    error
                )

                assert error <= TOLERANCE

                assert (
                    expected["walking"]["feet"][side]
                    == result["walking"]["feet"][side]
                )

                target_checks += 1

            for key, value in (
                expected["transition"].items()
            ):

                assert result["transition"][key] == value

                transition_checks += 1

            assert expected["body"] == result["body"]

            body_checks += 1

            assert expected["arms"] == result["arms"]

            assert (
                expected["arm_coordination"]
                == result["arm_coordination"]
            )

            arm_checks += 1

            frame_checks += 1

        scenarios += 1

        print(
            "CHARACTER:", character,
            "SPEED:", speed,
            "COMPATIBILITY: PASSED"
        )

    passed += 1


print("=" * 60)
print("EMOTIONAL WALKING COMPATIBILITY SUMMARY")
print("=" * 60)

print("TOTAL CHARACTERS:", len(CHARACTERS))
print("PASSED CHARACTERS:", passed)
print("SPEED CONFIGURATIONS:", len(SPEEDS))
print("SCENARIOS:", scenarios)
print("FRAME CHECKS:", frame_checks)
print("FOOT TARGET CHECKS:", target_checks)
print("TRANSITION CHECKS:", transition_checks)
print("BODY CHECKS:", body_checks)
print("ARM CHECKS:", arm_checks)
print("PLACEMENT CHECKS:", placement_checks)
print("MAXIMUM ROOT ERROR:", maximum_root_error)
print("MAXIMUM TARGET ERROR:", maximum_target_error)
print("FAILED: 0")

print("TOONFORGE EMOTIONAL WALKING COMPATIBILITY SUCCESS")
