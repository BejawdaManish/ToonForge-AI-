import sys
import math
import bpy

from mathutils import Vector, Matrix

sys.path.insert(0, "engine")

from multi_character_loader import load_character
from full_body_assembly_engine import assemble_full_body
from body_controller_engine import build_body_controllers
from heading_aware_walking_engine import HeadingAwareWalkingEngine

headings = [0, 45, 90, 180, 270]

passed = 0
frame_checks = 0

maximum_target_error = 0.0
maximum_penetration = 0.0
maximum_direction_error = 0.0

for heading in headings:

    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene

    actor = load_character(
        scene,
        "A",
        "college_student_01"
    )

    assemble_full_body(scene, actor)

    rig = actor["rig"]

    build_body_controllers(
        scene,
        rig,
        actor=actor
    )

    root = rig["root"]

    original = root.matrix_world.copy()

    rotation = Matrix.Rotation(
        math.radians(heading),
        4,
        "Z"
    )

    rotated = rotation @ original
    rotated.translation = original.translation.copy()

    root.matrix_world = rotated

    bpy.context.view_layer.update()

    engine = HeadingAwareWalkingEngine(actor)

    start = root.matrix_world.translation.copy()

    expected_direction = Vector((
        math.sin(math.radians(heading)),
        -math.cos(math.radians(heading)),
        0.0
    ))

    for frame in range(91):

        result = engine.apply(frame / 30.0)

        maximum_target_error = max(
            maximum_target_error,
            result["maximum_target_error"]
        )

        maximum_penetration = max(
            maximum_penetration,
            result["maximum_penetration"]
        )

        displacement = (
            root.matrix_world.translation - start
        )

        if displacement.length > 0.0001:

            actual_direction = displacement.normalized()

            error = (
                actual_direction - expected_direction
            ).length

            maximum_direction_error = max(
                maximum_direction_error,
                error
            )

            assert error <= 0.0001

        assert result["maximum_target_error"] <= 0.0001
        assert result["maximum_penetration"] <= 0.0001

        frame_checks += 1

    distance = (
        root.matrix_world.translation - start
    ).length

    assert distance > 0.0

    passed += 1

    print(
        f"PASS | HEADING={heading} | "
        f"DISTANCE={distance:.6f}"
    )

print("=" * 60)
print("HEADING AWARE WALKING SUMMARY")
print("=" * 60)
print("TOTAL_TESTS:", len(headings))
print("PASSED:", passed)
print("FRAME_CHECKS:", frame_checks)
print("MAXIMUM_TARGET_ERROR:", maximum_target_error)
print("MAXIMUM_PENETRATION:", maximum_penetration)
print("MAXIMUM_DIRECTION_ERROR:", maximum_direction_error)
print("FAILED:", len(headings) - passed)
print("TOONFORGE HEADING AWARE WALKING SUCCESS")
