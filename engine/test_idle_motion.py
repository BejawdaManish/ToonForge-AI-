import math
import json
import time

from pathlib import Path
from itertools import product
from idle_motion_engine import IdleMotionEngine


ROOT = Path(__file__).resolve().parents[1]

started = time.perf_counter()

TOLERANCE = 0.0001

counts = {
    "suites": 0,
    "frame_checks": 0,
    "breathing_checks": 0,
    "rotation_checks": 0,
    "strength_checks": 0,
    "continuity_checks": 0,
    "determinism_checks": 0,
    "neutral_checks": 0,
    "reset_checks": 0
}


def channels(result):

    return (
        (result["breathing_offset"],)
        + result["torso_rotation"]
        + result["left_shoulder_rotation"]
        + result["right_shoulder_rotation"]
    )


for height, fps, speed, intensity in product(
    (2.0, 3.0, 4.0),
    (24, 30, 60),
    (0.7, 0.85, 0.9, 0.95, 1.0, 1.1, 1.2),
    (0.0, 0.5, 1.0)
):

    engine = IdleMotionEngine(
        height,
        intensity,
        speed,
        phase_offset=0.73
    )

    duplicate = IdleMotionEngine(
        height,
        intensity,
        speed,
        phase_offset=0.73
    )

    dt = 1.0 / fps

    previous = (0.0,) * 10

    stages = (
        ("idle", 1.0, 5),
        ("speaker", 1.0, 4),
        ("listener", 1.0, 4),
        ("idle", 1.0, 5),
        ("speaker", 1.0, 4),
        ("idle", 0.0, 12)
    )

    for role, strength, duration in stages:

        for frame in range(fps * duration):

            result = engine.evaluate(
                dt,
                role=role,
                strength=strength
            )

            comparison = duplicate.evaluate(
                dt,
                role=role,
                strength=strength
            )

            assert result == comparison

            counts["determinism_checks"] += 1

            current = channels(result)

            assert all(
                math.isfinite(v) for v in current
            )

            assert abs(
                result["breathing_offset"]
            ) <= height * 0.0015 + TOLERANCE

            counts["breathing_checks"] += 1

            limits = (
                (0.6, 0.4, 0.3)
                + (0.4, 0.3, 0.2)
                + (0.4, 0.3, 0.2)
            )

            for value, limit in zip(
                current[1:], limits
            ):

                assert abs(value) <= (
                    math.radians(limit)
                    + TOLERANCE
                )

                counts["rotation_checks"] += 1

            assert (
                0.0 <= result["strength"]
                <= intensity + TOLERANCE
            )

            counts["strength_checks"] += 1

            # Check smooth movement between frames.

            vertical_speed = abs(
                current[0] - previous[0]
            ) / dt

            assert vertical_speed <= (
                height * 0.005 * speed
                + TOLERANCE
            )

            counts["continuity_checks"] += 1

            for actual, old in zip(
                current[1:], previous[1:]
            ):

                angular_speed = abs(
                    actual - old
                ) / dt

                assert angular_speed <= (
                    math.radians(3.0) * speed
                    + TOLERANCE
                )

                counts["continuity_checks"] += 1

            previous = current

            counts["frame_checks"] += 1

    # Verify return to neutral.

    for value in current:

        assert abs(value) <= TOLERANCE

        counts["neutral_checks"] += 1

    # Verify deterministic reset.

    engine.reset()
    duplicate.reset()

    assert engine.strength == 0.0

    counts["reset_checks"] += 1

    for frame in range(10):

        assert engine.evaluate(dt) == (
            duplicate.evaluate(dt)
        )

        counts["reset_checks"] += 1

    counts["suites"] += 1


assert counts["suites"] == 189

summary = {
    **counts,
    "total_verified_checks": sum(
        value
        for key, value in counts.items()
        if key != "suites"
    ),
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

output = ROOT / "outputs/body_language"
output.mkdir(parents=True, exist_ok=True)

report = output / "idle_motion_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("UNIVERSAL IDLE MOTION REGRESSION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE IDLE MOTION REGRESSION SUCCESS")