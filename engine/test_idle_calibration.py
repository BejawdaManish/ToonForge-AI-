import bpy
import sys
import math
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))

from multi_character_loader import load_character
from multi_character_controller_engine import build_actor_controllers
from body_controller_engine import build_body_controllers
from idle_calibration_engine import IdleCalibrationEngine

started = time.perf_counter()

TOLERANCE = 0.0001

counts = {
    "characters": 0,
    "passed": 0,
    "dimension_checks": 0,
    "breathing_limit_checks": 0,
    "rotation_limit_checks": 0,
    "determinism_checks": 0,
    "protected_checks": 0,
    "root_invariance_checks": 0
}

maximum_error = 0.0
results = {}

templates = sorted(
    (ROOT / "assets/characters/templates").glob("*.blend")
)

assert len(templates) == 11


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


for path in templates:

    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene

    actor = load_character(scene, "A", path.stem)

    build_actor_controllers(scene, actor)

    rig = actor["rig"]

    build_body_controllers(scene, rig, actor)

    bpy.context.view_layer.update()

    baseline = {
        obj.name: obj.matrix_world.copy()
        for obj in actor["collection"].objects
    }

    engine = IdleCalibrationEngine(rig, actor)

    result = engine.measure()

    assert result == engine.measure()

    counts["determinism_checks"] += 1

    dimensions = (
        "body_height",
        "torso_width",
        "torso_depth",
        "torso_height",
        "shoulder_width"
    )

    for key in dimensions:

        value = result[key]

        assert math.isfinite(value)
        assert value > 0.0001

        counts["dimension_checks"] += 1

    breathing = result["breathing_limit"]

    assert math.isfinite(breathing)
    assert breathing > 0

    for limit in (
        result["body_height"] * 0.0015,
        result["torso_height"] * 0.005,
        result["torso_depth"] * 0.01
    ):

        assert breathing <= limit + TOLERANCE

        counts["breathing_limit_checks"] += 1

    for key, limits in (
        ("torso_rotation_limits", (0.6, 0.4, 0.3)),
        ("shoulder_rotation_limits", (0.4, 0.3, 0.2))
    ):

        assert len(result[key]) == 3

        for actual, expected in zip(
            result[key], limits
        ):

            assert math.isfinite(actual)
            assert actual > 0

            assert abs(
                actual - math.radians(expected)
            ) <= TOLERANCE

            counts["rotation_limit_checks"] += 1

    # Verify calibration does not modify geometry.

    for obj in actor["collection"].objects:

        error = matrix_error(
            baseline[obj.name],
            obj.matrix_world
        )

        assert error <= TOLERANCE

        maximum_error = max(maximum_error, error)

        counts["protected_checks"] += 1

    # Verify root-relative measurement invariance.

    root = rig["root"]

    original_location = root.location.copy()
    original_rotation = root.rotation_euler.copy()
    original_scale = root.scale.copy()

    for yaw in (-90, 0, 90):

        root.location = original_location
        root.location.x += 2.5
        root.location.y -= 1.5

        root.rotation_euler = original_rotation
        root.rotation_euler.z += math.radians(yaw)

        root.scale = original_scale * 1.25

        bpy.context.view_layer.update()

        transformed = engine.measure()

        for key in (*dimensions, "breathing_limit"):

            assert abs(
                transformed[key] - result[key]
            ) <= TOLERANCE, (
                f"Calibration mismatch: "
                f"{path.stem}, {key}, yaw={yaw}"
            )

            counts["root_invariance_checks"] += 1

    root.location = original_location
    root.rotation_euler = original_rotation
    root.scale = original_scale

    bpy.context.view_layer.update()

    for obj in actor["collection"].objects:

        error = matrix_error(
            baseline[obj.name],
            obj.matrix_world
        )

        assert error <= TOLERANCE

        maximum_error = max(maximum_error, error)

        counts["protected_checks"] += 1

    results[path.stem] = result

    counts["characters"] += 1
    counts["passed"] += 1

    print(
        "PASSED:", path.stem,
        "| HEIGHT:", round(result["body_height"], 4),
        "| SHOULDER:", round(result["shoulder_width"], 4),
        "| BREATHING:", round(breathing, 6)
    )

assert counts["characters"] == 11
assert counts["passed"] == 11

summary = {
    **counts,
    "total_verified_checks": sum(
        value
        for key, value in counts.items()
        if key not in ("characters", "passed")
    ),
    "maximum_error": maximum_error,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

output = ROOT / "outputs/body_language"
output.mkdir(parents=True, exist_ok=True)

report = output / "idle_calibration_report.json"

report.write_text(
    json.dumps(
        {
            "summary": summary,
            "characters": results
        },
        indent=4
    ),
    encoding="utf-8"
)

print("=" * 60)
print("UNIVERSAL IDLE CALIBRATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE IDLE CALIBRATION SUCCESS")