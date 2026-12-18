import math
import json
import time

from pathlib import Path
from itertools import product
from pelvis_weight_shift_engine import PelvisWeightShiftEngine

started = time.perf_counter()

counts = {
    "suites": 0,
    "frame_checks": 0,
    "location_checks": 0,
    "rotation_checks": 0,
    "weight_checks": 0,
    "determinism_checks": 0,
    "continuity_checks": 0,
    "neutral_checks": 0,
    "reset_checks": 0
}

TOLERANCE = 1e-8

for height, fps, speed, intensity in product(
    (2.0, 3.0, 4.0),
    (24, 30, 60),
    (0.7, 0.85, 0.9, 0.95, 1.0, 1.1, 1.2),
    (0.0, 0.5, 1.0)
):

    dt = 1.0 / fps

    engine = PelvisWeightShiftEngine(
        height, intensity, speed
    )

    duplicate = PelvisWeightShiftEngine(
        height, intensity, speed
    )

    previous_location = (0.0, 0.0, 0.0)
    previous_rotation = (0.0, 0.0, 0.0)

    stages = (
        ("speaker", "happy", 1.0),
        ("listener", "confused", 1.0),
        ("speaker", "angry", 1.0),
        ("listener", "sad", 1.0),
        ("idle", "neutral", 1.0),
        ("idle", "neutral", 0.0)
    )

    for role, emotion, strength in stages:

        duration = 10 if strength == 0 else 4

        for frame in range(fps * duration):

            result = engine.evaluate(
                dt, role, emotion, strength
            )

            comparison = duplicate.evaluate(
                dt, role, emotion, strength
            )

            assert result == comparison
            counts["determinism_checks"] += 1

            location = result["location_offset"]
            rotation = result["rotation_offset"]
            weights = result["weight_distribution"]

            for value, limit in zip(
                location,
                (0.008, 0.003, 0.002)
            ):

                assert math.isfinite(value)
                assert abs(value) <= height * limit + TOLERANCE

                counts["location_checks"] += 1

            for value, limit in zip(
                rotation,
                (1.0, 2.0, 1.5)
            ):

                assert math.isfinite(value)
                assert abs(value) <= math.radians(limit) + TOLERANCE

                counts["rotation_checks"] += 1

            assert abs(sum(weights) - 1.0) <= TOLERANCE

            assert all(
                0.3 - TOLERANCE <= w <= 0.7 + TOLERANCE
                for w in weights
            )

            counts["weight_checks"] += 3

            for current, previous in zip(
                location, previous_location
            ):

                velocity = abs(current - previous) / dt

                assert velocity <= height * 0.04 * speed

                counts["continuity_checks"] += 1

            for current, previous in zip(
                rotation, previous_rotation
            ):

                velocity = abs(
                    math.degrees(current - previous)
                ) / dt

                assert velocity <= 10.0 * speed

                counts["continuity_checks"] += 1

            previous_location = location
            previous_rotation = rotation

            counts["frame_checks"] += 1

    for value in location + rotation:

        assert abs(value) <= 0.0001
        counts["neutral_checks"] += 1

    engine.reset()

    result = engine.evaluate(
        dt, role="idle", strength=0.0
    )

    assert result["weight_distribution"] == (0.5, 0.5)

    assert all(
        value == 0.0
        for value in (
            result["location_offset"]
            + result["rotation_offset"]
        )
    )

    counts["reset_checks"] += 7
    counts["suites"] += 1

    print(
        "PASSED:",
        height, fps, speed, intensity
    )

summary = {
    **counts,
    "total_verified_checks": sum(
        value for key, value in counts.items()
        if key != "suites"
    ),
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

output = (
    Path(__file__).resolve().parents[1]
    / "outputs/body_language"
)

output.mkdir(parents=True, exist_ok=True)

report = output / "pelvis_weight_shift_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("PELVIS WEIGHT SHIFT REGRESSION SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE PELVIS WEIGHT SHIFT SUCCESS")