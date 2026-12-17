import math
import json
import time

from pathlib import Path
from gesture_motion_profile import (
    GestureMotionProfile as Engine
)

started = time.perf_counter()

TOLERANCE = 1e-8

VELOCITY_LIMIT = 4.0
ACCELERATION_LIMIT = 30.0
JERK_LIMIT = 400.0

results = []

distances = (
    0.0,
    0.1,
    0.25,
    0.5,
    1.0,
    1.5,
    2.0
)

for distance in distances:

    for direction in (-1, 1):

        start = 0.0
        end = distance * direction

        duration = Engine.required_duration(
            end - start,
            max_velocity=VELOCITY_LIMIT,
            max_acceleration=ACCELERATION_LIMIT,
            max_jerk=JERK_LIMIT
        )

        peaks = Engine.peak_metrics(
            end - start,
            duration
        )

        assert peaks["velocity"] <= (
            VELOCITY_LIMIT + TOLERANCE
        )

        assert peaks["acceleration"] <= (
            ACCELERATION_LIMIT + TOLERANCE
        )

        assert peaks["jerk"] <= (
            JERK_LIMIT + TOLERANCE
        )

        initial = Engine.evaluate(
            start, end, 0, duration
        )

        final = Engine.evaluate(
            start, end, duration, duration
        )

        assert abs(
            initial["position"] - start
        ) <= TOLERANCE

        assert abs(
            final["position"] - end
        ) <= TOLERANCE

        for state in (initial, final):

            assert abs(
                state["velocity"]
            ) <= TOLERANCE

            assert abs(
                state["acceleration"]
            ) <= TOLERANCE

        previous = start

        checks = 0

        for i in range(1001):

            t = i / 1000

            state = Engine.evaluate(
                start,
                end,
                t * duration,
                duration
            )

            assert all(
                math.isfinite(v)
                for v in state.values()
            )

            assert (
                min(start, end) - TOLERANCE
                <= state["position"]
                <= max(start, end) + TOLERANCE
            )

            assert abs(state["velocity"]) <= (
                VELOCITY_LIMIT + TOLERANCE
            )

            assert abs(state["acceleration"]) <= (
                ACCELERATION_LIMIT + TOLERANCE
            )

            assert abs(state["jerk"]) <= (
                JERK_LIMIT + TOLERANCE
            )

            assert (
                direction
                * (state["position"] - previous)
                >= -TOLERANCE
            )

            assert (
                direction * state["velocity"]
                >= -TOLERANCE
            )

            if t < 0.5:

                assert (
                    direction * state["acceleration"]
                    >= -TOLERANCE
                )

            elif t > 0.5:

                assert (
                    direction * state["acceleration"]
                    <= TOLERANCE
                )

            else:

                assert abs(
                    state["acceleration"]
                ) <= TOLERANCE

            previous = state["position"]

            checks += 8

        for elapsed in (-0.1, duration + 0.1):

            state = Engine.evaluate(
                start, end, elapsed, duration
            )

            assert state["velocity"] == 0
            assert state["acceleration"] == 0
            assert state["jerk"] == 0

        results.append({
            "distance": distance,
            "direction": direction,
            "duration": duration,
            "samples": 1001,
            "motion_checks": checks,
            "peaks": peaks,
            "status": "passed"
        })

        print(
            "DISTANCE:", distance,
            "DIRECTION:", direction,
            "DURATION:", round(duration, 4),
            "STATUS: PASSED"
        )

invalid_tests = [
    lambda: Engine.required_duration(float("nan")),
    lambda: Engine.required_duration(1, max_velocity=0),
    lambda: Engine.required_duration(1, max_acceleration=-1),
    lambda: Engine.required_duration(1, max_jerk=0),
    lambda: Engine.required_duration(1, minimum_duration=0),
    lambda: Engine.evaluate(0, 1, 0.5, 0),
    lambda: Engine.evaluate(0, 1, float("nan"), 1),
    lambda: Engine.peak_metrics(1, -1)
]

for test in invalid_tests:

    try:
        test()
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid input accepted")

summary = {
    "total_tests": len(results),
    "passed": len(results),
    "failed": 0,
    "motion_samples": sum(
        r["samples"] for r in results
    ),
    "motion_checks": sum(
        r["motion_checks"] for r in results
    ),
    "invalid_input_tests": len(invalid_tests),
    "maximum_velocity": max(
        r["peaks"]["velocity"] for r in results
    ),
    "maximum_acceleration": max(
        r["peaks"]["acceleration"] for r in results
    ),
    "maximum_jerk": max(
        r["peaks"]["jerk"] for r in results
    ),
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

ROOT = Path(__file__).resolve().parents[1]

output = ROOT / "outputs/smooth_transitions"
output.mkdir(parents=True, exist_ok=True)

report = output / "gesture_motion_profile_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("GESTURE MOTION PROFILE SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE GESTURE MOTION PROFILE SUCCESS")
