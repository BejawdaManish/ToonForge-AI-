import math
import json
import time

from pathlib import Path
from orientation_solver_engine import OrientationSolverEngine


ROOT = Path(__file__).resolve().parents[1]

engine = OrientationSolverEngine()

started = time.perf_counter()

counts = {
    "direction_tests": 0,
    "limit_checks": 0,
    "distribution_checks": 0,
    "deterministic_checks": 0,
    "neutral_checks": 0,
    "invalid_input_checks": 0
}

maximum_yaw_residual = 0.0
maximum_pitch_residual = 0.0

strengths = (0.0, 0.25, 0.5, 0.75, 1.0)

for yaw in range(-180, 181, 5):

    for pitch in range(-85, 86, 5):

        y = math.radians(yaw)
        p = math.radians(pitch)

        direction = (
            math.sin(y) * math.cos(p),
            -math.cos(y) * math.cos(p),
            math.sin(p)
        )

        for strength in strengths:

            result = engine.evaluate(
                direction,
                strength
            )

            counts["direction_tests"] += 1

            limits = (
                ("head_yaw", 45.0),
                ("head_pitch", 15.0),
                ("torso_yaw", 25.0),
                ("torso_pitch", 5.0)
            )

            for key, limit in limits:

                assert math.isfinite(result[key])

                assert abs(result[key]) <= limit + 1e-8

                counts["limit_checks"] += 1

            combined_yaw = (
                result["head_yaw"]
                + result["torso_yaw"]
                + result["residual_yaw"]
            )

            combined_pitch = (
                result["head_pitch"]
                + result["torso_pitch"]
                + result["residual_pitch"]
            )

            assert abs(
                combined_yaw
                - result["target_yaw"] * strength
            ) <= 1e-8

            assert abs(
                combined_pitch
                - result["target_pitch"] * strength
            ) <= 1e-8

            counts["distribution_checks"] += 2

            assert result == engine.evaluate(
                direction,
                strength
            )

            counts["deterministic_checks"] += 1

            if strength == 0.0:

                assert all(
                    abs(result[key]) <= 1e-8
                    for key, _ in limits
                )

                counts["neutral_checks"] += 1

            maximum_yaw_residual = max(
                maximum_yaw_residual,
                abs(result["residual_yaw"])
            )

            maximum_pitch_residual = max(
                maximum_pitch_residual,
                abs(result["residual_pitch"])
            )


# Cardinal direction verification.

cases = (
    ((0, -1, 0), 0, 0),
    ((1, 0, 0), 90, 0),
    ((-1, 0, 0), -90, 0),
    ((0, -1, 1), 0, 45),
    ((0, -1, -1), 0, -45),
    ((0, 0, 1), 0, 90),
    ((0, 0, -1), 0, -90)
)

for direction, yaw, pitch in cases:

    result = engine.evaluate(direction)

    assert abs(result["target_yaw"] - yaw) <= 1e-8

    assert abs(result["target_pitch"] - pitch) <= 1e-8


# Invalid input verification.

invalid = (
    ((0, 0, 0), 1.0),
    ((1, 2), 1.0),
    ((1, 2, 3, 4), 1.0),
    ((float("nan"), 0, 0), 1.0),
    ((float("inf"), 0, 0), 1.0),
    ((0, -1, 0), float("nan"))
)

for direction, strength in invalid:

    try:

        engine.evaluate(direction, strength)

    except ValueError:

        counts["invalid_input_checks"] += 1

    else:

        raise AssertionError("Invalid input accepted")


summary = {
    **counts,
    "cardinal_direction_tests": len(cases),
    "total_verified_checks": sum(counts.values()) + 2 * len(cases),
    "maximum_yaw_residual": maximum_yaw_residual,
    "maximum_pitch_residual": maximum_pitch_residual,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

output = ROOT / "outputs/body_orientation"

output.mkdir(parents=True, exist_ok=True)

report = output / "orientation_solver_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("ORIENTATION SOLVER VALIDATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE ORIENTATION SOLVER SUCCESS")
