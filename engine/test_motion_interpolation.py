import math
import json
import time

from pathlib import Path

from motion_interpolation_engine import (
    MotionInterpolationEngine as Engine
)

started = time.perf_counter()

TOLERANCE = 1e-9

results = []

start_pose = {
    f"Joint_{i}": (0.0, -0.2, 0.1)
    for i in range(6)
}

end_pose = {
    f"Joint_{i}": (0.8, 0.4, -0.3)
    for i in range(6)
}

for method in Engine.METHODS:

    checks = 0

    assert abs(Engine.ease(0, method)) <= TOLERANCE
    assert abs(Engine.ease(1, method) - 1) <= TOLERANCE
    assert Engine.ease(-1, method) == 0
    assert Engine.ease(2, method) == 1

    previous = 0.0

    for i in range(1001):

        t = i / 1000

        weight = Engine.ease(t, method)

        assert math.isfinite(weight)
        assert -TOLERANCE <= weight <= 1 + TOLERANCE
        assert weight >= previous - TOLERANCE

        previous = weight

        scalar = Engine.interpolate(
            -2.0, 4.0, t, method
        )

        assert -2.0 - TOLERANCE <= scalar <= 4.0 + TOLERANCE

        vector = Engine.interpolate_vector(
            (0.0, -0.5, 0.2),
            (1.0, 0.5, -0.2),
            t,
            method
        )

        assert len(vector) == 3
        assert all(math.isfinite(v) for v in vector)

        pose = Engine.interpolate_pose(
            start_pose,
            end_pose,
            t,
            method
        )

        assert len(pose) == 6

        for name, rotation in pose.items():

            for a, b, actual in zip(
                start_pose[name],
                end_pose[name],
                rotation
            ):

                expected = a * (1 - weight) + b * weight

                assert abs(actual - expected) <= TOLERANCE

                assert (
                    min(a, b) - TOLERANCE
                    <= actual
                    <= max(a, b) + TOLERANCE
                )

                checks += 1

    for duration in (0.1, 0.25, 0.5, 1.0):

        assert Engine.transition_weight(
            0, duration, method
        ) == 0

        assert abs(
            Engine.transition_weight(
                duration, duration, method
            ) - 1
        ) <= TOLERANCE

    results.append({
        "method": method,
        "samples": 1001,
        "pose_component_checks": checks,
        "status": "passed"
    })

    print("METHOD:", method)
    print("SAMPLES:", 1001)
    print("POSE COMPONENT CHECKS:", checks)
    print("STATUS: PASSED")

# Invalid input verification.

invalid_tests = [
    lambda: Engine.ease(float("nan")),
    lambda: Engine.ease(float("inf")),
    lambda: Engine.ease(0.5, "unknown"),
    lambda: Engine.interpolate(float("nan"), 1, 0.5),
    lambda: Engine.interpolate_vector((1,), (1, 2), 0.5),
    lambda: Engine.interpolate_vector((), (), 0.5),
    lambda: Engine.interpolate_pose({"A": (0,)}, {"B": (1,)}, 0.5),
    lambda: Engine.transition_weight(0.5, 0),
    lambda: Engine.transition_weight(0.5, -1),
    lambda: Engine.transition_weight(0.5, float("inf"))
]

for test in invalid_tests:

    try:
        test()

    except ValueError:
        pass

    else:
        raise AssertionError("Invalid input accepted")

summary = {
    "methods": len(results),
    "passed": len(results),
    "failed": 0,
    "interpolation_samples": sum(
        r["samples"] for r in results
    ),
    "pose_component_checks": sum(
        r["pose_component_checks"] for r in results
    ),
    "invalid_input_tests": len(invalid_tests),
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

ROOT = Path(__file__).resolve().parents[1]

output = ROOT / "outputs/smooth_transitions"
output.mkdir(parents=True, exist_ok=True)

report = output / "interpolation_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("MOTION INTERPOLATION SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE MOTION INTERPOLATION SUCCESS")
