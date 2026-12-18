import math
import json
import time

from pathlib import Path
from weight_shift_engine import WeightShiftEngine

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

engine = WeightShiftEngine

start = time.perf_counter()

samples = 0
balance_checks = 0
rotation_checks = 0
neutral_checks = 0
transition_tests = 0
transition_checks = 0
invalid_tests = 0

maximum_lean = 0.0
maximum_twist = 0.0

TOLERANCE = 1e-9

for frame in range(360):

    t = frame / 30.0

    for strength in (0.0, 0.25, 0.5, 0.75, 1.0):

        for speed in (0.7, 1.0, 1.2):

            for period in (4.0, 6.0, 8.0):

                pose = engine.evaluate(
                    t,
                    strength,
                    speed,
                    period
                )

                samples += 1

                left = pose["left_weight"]
                right = pose["right_weight"]

                assert 0 <= left <= 1
                assert 0 <= right <= 1

                assert abs(
                    left + right - 1.0
                ) <= TOLERANCE

                balance_checks += 3

                rotation = pose["rotation"]

                for value in rotation:

                    assert math.isfinite(value)

                    rotation_checks += 1

                lean = abs(
                    math.degrees(rotation[1])
                )

                twist = abs(
                    math.degrees(rotation[2])
                )

                assert lean <= (
                    engine.MAX_LEAN + TOLERANCE
                )

                assert twist <= (
                    engine.MAX_TWIST + TOLERANCE
                )

                rotation_checks += 2

                maximum_lean = max(
                    maximum_lean,
                    lean
                )

                maximum_twist = max(
                    maximum_twist,
                    twist
                )

                if strength == 0:

                    assert pose["bias"] == 0
                    assert left == 0.5
                    assert right == 0.5

                    assert rotation == (
                        0.0, 0.0, 0.0
                    )

                    neutral_checks += 1


for outgoing in engine.STYLES:

    for incoming in engine.STYLES:

        if outgoing == incoming:
            continue

        previous = engine.STYLES[outgoing]

        for sample in range(101):

            progress = sample / 100.0

            pose = engine.transition(
                outgoing,
                incoming,
                progress
            )

            bias = pose["bias"]

            assert -1.0 <= bias <= 1.0

            assert abs(
                bias - previous
            ) <= 0.038

            assert abs(
                pose["left_weight"]
                + pose["right_weight"]
                - 1.0
            ) <= TOLERANCE

            previous = bias

            transition_checks += 3

        assert abs(
            previous - engine.STYLES[incoming]
        ) <= TOLERANCE

        transition_tests += 1


invalid_cases = [
    lambda: engine.evaluate(-1),
    lambda: engine.evaluate(1, speed=0),
    lambda: engine.evaluate(1, period=0),
    lambda: engine.evaluate(float("nan")),
    lambda: engine.from_bias(float("inf")),
    lambda: engine.transition("invalid", "left", 0.5),
    lambda: engine.transition("left", "right", float("nan"))
]

for case in invalid_cases:

    try:
        case()
    except ValueError:
        invalid_tests += 1
    else:
        raise AssertionError(
            "Invalid input accepted"
        )


summary = {
    "styles": len(engine.STYLES),
    "pose_samples": samples,
    "balance_checks": balance_checks,
    "rotation_checks": rotation_checks,
    "neutral_checks": neutral_checks,
    "transition_tests": transition_tests,
    "transition_checks": transition_checks,
    "invalid_input_tests": invalid_tests,
    "maximum_lean_degrees": maximum_lean,
    "maximum_twist_degrees": maximum_twist,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

path = OUTPUT / "weight_shift_report.json"

path.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("WEIGHT SHIFT ENGINE SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE WEIGHT SHIFT SUCCESS")
