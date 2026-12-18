import bpy
import math
import json
import time

from pathlib import Path
from mathutils import Vector

from world_space_orientation_engine import (
    WorldSpaceOrientationEngine
)


ROOT = Path(__file__).resolve().parents[1]

started = time.perf_counter()

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene


def create_controller(name, location, parent=None):

    obj = bpy.data.objects.new(name, None)

    scene.collection.objects.link(obj)

    obj.parent = parent
    obj.location = location
    obj.rotation_mode = "XYZ"

    return obj


root = create_controller(
    "Test_Root", (0, 0, 0)
)

torso = create_controller(
    "Test_Torso", (0, 0, 1), root
)

head = create_controller(
    "Test_Head", (0, 0, 1.5), torso
)

rig = {
    "root": root,
    "head": head,
    "torso": torso
}

engine = WorldSpaceOrientationEngine(rig)

counts = {
    "root_pose_tests": 0,
    "direction_checks": 0,
    "target_checks": 0,
    "rotation_checks": 0,
    "protected_checks": 0,
    "deterministic_checks": 0,
    "invalid_input_checks": 0
}

maximum_direction_error = 0.0
maximum_rotation_error = 0.0

directions = (
    (0, -1, 0),
    (1, -1, 0),
    (-1, -1, 0),
    (1, 0, 0),
    (-1, 0, 0),
    (0, -1, 1),
    (0, -1, -1),
    (1, -1, 1),
    (-1, -1, -1)
)

strengths = (0.0, 0.25, 0.5, 0.75, 1.0)

channels = (
    "head_yaw",
    "head_pitch",
    "torso_yaw",
    "torso_pitch"
)

for yaw in range(-180, 181, 15):

    for pitch in (-20, 0, 20):

        for roll in (-15, 0, 15):

            root.rotation_euler = (
                math.radians(pitch),
                math.radians(roll),
                math.radians(yaw)
            )

            root.location = (2, -3, 1)

            bpy.context.view_layer.update()

            counts["root_pose_tests"] += 1

            rotation = root.matrix_world.to_quaternion()

            baseline = {
                obj.name: obj.matrix_world.copy()
                for obj in (root, torso, head)
            }

            for direction in directions:

                local = Vector(direction).normalized()

                world = rotation @ local

                origin = head.matrix_world.translation.copy()

                target = origin + world * 5.0

                for strength in strengths:

                    result = engine.evaluate_direction(
                        world, strength
                    )

                    target_result = engine.evaluate_target(
                        target, strength
                    )

                    expected = engine.solver.evaluate(
                        local, strength
                    )

                    error = (
                        Vector(result["local_direction"])
                        - local
                    ).length

                    assert error <= 0.00001

                    maximum_direction_error = max(
                        maximum_direction_error,
                        error
                    )

                    counts["direction_checks"] += 1

                    assert abs(
                        target_result["distance"] - 5.0
                    ) <= 0.00001

                    counts["target_checks"] += 1

                    for key in channels:

                        error = max(
                            abs(result[key] - expected[key]),
                            abs(target_result[key] - expected[key])
                        )

                        assert error <= 0.001

                        maximum_rotation_error = max(
                            maximum_rotation_error,
                            error
                        )

                        counts["rotation_checks"] += 1

                    assert result == engine.evaluate_direction(
                        world, strength
                    )

                    counts["deterministic_checks"] += 1

                    for obj in (root, torso, head):

                        error = max(
                            abs(
                                obj.matrix_world[r][c]
                                - baseline[obj.name][r][c]
                            )
                            for r in range(4)
                            for c in range(4)
                        )

                        assert error <= 0.000001

                        counts["protected_checks"] += 1


invalid = (
    (0, 0, 0),
    (1, 2),
    (1, 2, 3, 4),
    (float("nan"), 0, 0),
    (float("inf"), 0, 0)
)

for direction in invalid:

    try:

        engine.evaluate_direction(direction)

    except ValueError:

        counts["invalid_input_checks"] += 1

    else:

        raise AssertionError("Invalid direction accepted")


summary = {
    **counts,

    "total_verified_checks": sum(counts.values()),

    "maximum_direction_error": maximum_direction_error,

    "maximum_rotation_error": maximum_rotation_error,

    "failed": 0,

    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

output = ROOT / "outputs/body_orientation"

output.mkdir(parents=True, exist_ok=True)

report = output / "world_space_orientation_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("WORLD SPACE ORIENTATION VALIDATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE WORLD SPACE ORIENTATION SUCCESS")