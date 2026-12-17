import math
import json
import time

from pathlib import Path

from smooth_gesture_blend_engine import (
    SmoothGestureBlendEngine
)

from gesture_motion_profile import (
    GestureMotionProfile
)

started = time.perf_counter()

engine = SmoothGestureBlendEngine()

TOLERANCE = 1e-8

results = []

names = (
    "Left_Shoulder",
    "Right_Shoulder",
    "Left_Elbow",
    "Right_Elbow",
    "Left_Wrist",
    "Right_Wrist"
)

for amplitude in (
    0.0, 0.1, 0.25, 0.5,
    0.75, 1.0, 1.25
):

    for direction in (-1, 1):

        start_pose = {
            name: (0.0, 0.0, 0.0)
            for name in names
        }

        end_pose = {
            name: (
                direction * amplitude,
                -direction * amplitude * 0.5,
                amplitude * 0.25
            )
            for name in names
        }

        duration = engine.required_duration(
            start_pose,
            end_pose
        )

        checks = 0

        for i in range(1001):

            elapsed = duration * i / 1000

            state = engine.blend(
                start_pose,
                end_pose,
                elapsed,
                duration
            )

            assert abs(
                state["incoming_weight"]
                + state["outgoing_weight"] - 1.0
            ) <= TOLERANCE

            for name in names:

                for a, b, actual in zip(
                    start_pose[name],
                    end_pose[name],
                    state["pose"][name]
                ):

                    reference = (
                        GestureMotionProfile.evaluate(
                            a, b, elapsed, duration
                        )
                    )

                    assert abs(
                        actual - reference["position"]
                    ) <= TOLERANCE

                    assert math.isfinite(actual)

                    assert (
                        min(a, b) - TOLERANCE
                        <= actual
                        <= max(a, b) + TOLERANCE
                    )

                    assert abs(
                        reference["velocity"]
                    ) <= 4.0 + TOLERANCE

                    assert abs(
                        reference["acceleration"]
                    ) <= 30.0 + TOLERANCE

                    assert abs(
                        reference["jerk"]
                    ) <= 400.0 + TOLERANCE

                    checks += 6

        initial = engine.blend(
            start_pose, end_pose, 0, duration
        )

        final = engine.blend(
            start_pose, end_pose, duration, duration
        )

        assert initial["pose"] == start_pose
        assert final["pose"] == end_pose
        assert final["completed"]

        results.append({
            "amplitude": amplitude,
            "direction": direction,
            "duration": duration,
            "samples": 1001,
            "checks": checks
        })

        print(
            "AMPLITUDE:", amplitude,
            "DIRECTION:", direction,
            "STATUS: PASSED"
        )

# Moving gesture crossfade tests.

moving_checks = 0

for i in range(1001):

    t = i / 1000

    outgoing = {
        name: (
            0.3 * math.sin(t * 4 + index),
            0.2 * math.cos(t * 3),
            0.1 * math.sin(t * 2)
        )
        for index, name in enumerate(names)
    }

    incoming = {
        name: (
            0.4 * math.cos(t * 3 + index),
            0.3 * math.sin(t * 2),
            -0.15 * math.cos(t)
        )
        for index, name in enumerate(names)
    }

    state = engine.blend(
        outgoing,
        incoming,
        t,
        1.0
    )

    for name in names:

        for a, b, actual in zip(
            outgoing[name],
            incoming[name],
            state["pose"][name]
        ):

            assert math.isfinite(actual)

            assert (
                min(a, b) - TOLERANCE
                <= actual
                <= max(a, b) + TOLERANCE
            )

            expected = (
                a * state["outgoing_weight"]
                + b * state["incoming_weight"]
            )

            assert abs(
                actual - expected
            ) <= TOLERANCE

            moving_checks += 3

    if i == 0:
        assert state["pose"] == outgoing

    if i == 1000:
        assert state["pose"] == incoming

print("MOVING GESTURE CROSSFADE: PASSED")

invalid_tests = [
    lambda: engine.required_duration({}, {}),
    lambda: engine.required_duration(
        {"A": (0, 0, 0)},
        {"B": (0, 0, 0)}
    ),
    lambda: engine.required_duration(
        {"A": (0, 0)},
        {"A": (0, 0)}
    ),
    lambda: engine.required_duration(
        {"A": (float("nan"), 0, 0)},
        {"A": (0, 0, 0)}
    ),
    lambda: engine.blend(
        {"A": (0, 0, 0)},
        {"A": (1, 0, 0)},
        0.5, 0
    ),
    lambda: SmoothGestureBlendEngine(
        max_velocity=-1
    )
]

for test in invalid_tests:

    try:
        test()
    except ValueError:
        pass
    else:
        raise AssertionError(
            "Invalid input accepted"
        )

summary = {
    "static_transition_tests": len(results),
    "moving_transition_tests": 1,
    "passed": len(results) + 1,
    "failed": 0,
    "static_samples": sum(
        r["samples"] for r in results
    ),
    "static_motion_checks": sum(
        r["checks"] for r in results
    ),
    "moving_samples": 1001,
    "moving_checks": moving_checks,
    "invalid_input_tests": len(invalid_tests),
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

ROOT = Path(__file__).resolve().parents[1]

output = ROOT / "outputs/smooth_transitions"
output.mkdir(parents=True, exist_ok=True)

report = output / "smooth_gesture_blend_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("SMOOTH GESTURE BLEND SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE SMOOTH GESTURE BLEND SUCCESS")
