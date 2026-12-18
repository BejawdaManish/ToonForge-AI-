import math
import json
import time

from pathlib import Path

from orientation_solver_engine import OrientationSolverEngine
from orientation_transition_engine import OrientationTransitionEngine


ROOT = Path(__file__).resolve().parents[1]

solver = OrientationSolverEngine()

started = time.perf_counter()

counts = {
    "suites": 0,
    "frame_checks": 0,
    "rotation_checks": 0,
    "speed_checks": 0,
    "continuity_checks": 0,
    "deterministic_checks": 0,
    "convergence_checks": 0,
    "reset_checks": 0,
    "invalid_input_checks": 0
}

maximum_speed_ratio = 0.0
maximum_frame_change = 0.0

fps_values = (24, 30, 60)

motion_speeds = (
    0.7, 0.85, 0.9, 0.95,
    1.0, 1.1, 1.2
)

directions = (
    (0, -1, 0),
    (1, -1, 0),
    (-1, -1, 0),
    (1, 0, 0),
    (-1, 0, 0),
    (0, -1, 1),
    (0, -1, -1),
    (0, -1, 0)
)

for fps in fps_values:

    for speed in motion_speeds:

        engine = OrientationTransitionEngine()
        duplicate = OrientationTransitionEngine()

        dt = 1.0 / fps

        for direction in directions:

            target = solver.evaluate(direction)

            for frame in range(fps * 6):

                previous = dict(engine.states)

                result = engine.update(
                    target, dt, speed
                )

                repeated = duplicate.update(
                    target, dt, speed
                )

                counts["frame_checks"] += 1

                assert result == repeated

                counts["deterministic_checks"] += 1

                for key in engine.CHANNELS:

                    value = result[key]

                    assert math.isfinite(value)

                    assert abs(value) <= (
                        engine.LIMITS[key] + 1e-8
                    )

                    counts["rotation_checks"] += 1

                    velocity = abs(
                        result["velocities"][key]
                    )

                    limit = engine.SPEEDS[key] * speed

                    assert velocity <= limit + 1e-8

                    counts["speed_checks"] += 1

                    change = abs(
                        value - previous[key]
                    )

                    assert change <= limit * dt + 1e-8

                    counts["continuity_checks"] += 1

                    maximum_speed_ratio = max(
                        maximum_speed_ratio,
                        velocity / limit
                    )

                    maximum_frame_change = max(
                        maximum_frame_change,
                        change
                    )

            for key in engine.CHANNELS:

                assert abs(
                    engine.states[key] - target[key]
                ) <= 0.01

                counts["convergence_checks"] += 1

        engine.reset()

        for key in engine.CHANNELS:

            assert engine.states[key] == 0.0

            counts["reset_checks"] += 1

        counts["suites"] += 1


# Invalid input validation.

engine = OrientationTransitionEngine()

target = solver.evaluate((1, -1, 0))

invalid_cases = (
    (target, 0, 1),
    (target, -1, 1),
    (target, float("nan"), 1),
    (target, 1/30, 0),
    (target, 1/30, -1),
    (target, 1/30, float("inf")),
    (
        {**target, "head_yaw": float("nan")},
        1/30,
        1
    )
)

for desired, dt, speed in invalid_cases:

    try:

        engine.update(desired, dt, speed)

    except ValueError:

        counts["invalid_input_checks"] += 1

    else:

        raise AssertionError("Invalid input accepted")


summary = {
    **counts,

    "total_verified_checks": sum(
        value for key, value in counts.items()
        if key != "suites"
    ),

    "maximum_speed_ratio": maximum_speed_ratio,

    "maximum_frame_change": maximum_frame_change,

    "failed": 0,

    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

output = ROOT / "outputs/body_orientation"

output.mkdir(parents=True, exist_ok=True)

report = output / "orientation_transition_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("ORIENTATION TRANSITION VALIDATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE ORIENTATION TRANSITION SUCCESS")