import json
import math
import time

from pathlib import Path

from asymmetric_gesture_engine import (
    AsymmetricGestureEngine
)

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

start = time.perf_counter()

engine = AsymmetricGestureEngine

sides = {
    f"{side}_{joint}": side
    for side in engine.SIDES
    for joint in (
        "Shoulder",
        "Elbow",
        "Wrist"
    )
}

rest = {
    name: (0.0, 0.15, 0.05)
    for name in sides
}

tolerance = 1e-9

style_tests = 0
pose_samples = 0
rotation_checks = 0
transition_tests = 0
transition_checks = 0
invalid_tests = 0

for style, expected in engine.STYLES.items():

    expected_weights = dict(
        zip(engine.SIDES, expected)
    )

    for frame in range(120):

        t = frame / 30.0

        gesture = {
            name: (
                math.sin(t) * 0.5,
                math.cos(t) * 0.6,
                math.sin(t * 2) * 0.2
            )
            for name in sides
        }

        for strength in (
            0.0, 0.25, 0.5, 0.75, 1.0
        ):

            pose = engine.apply(
                rest,
                gesture,
                sides,
                style=style,
                strength=strength
            )

            pose_samples += 1

            for name in sides:

                weight = (
                    expected_weights[sides[name]]
                    * strength
                )

                for axis in range(3):

                    expected_value = (
                        rest[name][axis]
                        + (
                            gesture[name][axis]
                            - rest[name][axis]
                        ) * weight
                    )

                    assert abs(
                        pose[name][axis]
                        - expected_value
                    ) <= tolerance

                    rotation_checks += 1

    style_tests += 1

    print("STYLE PASSED:", style)


for outgoing in engine.STYLES:

    for incoming in engine.STYLES:

        if outgoing == incoming:
            continue

        previous = engine.get_weights(outgoing)

        for sample in range(101):

            progress = sample / 100

            weights = engine.blend_weights(
                outgoing,
                incoming,
                progress
            )

            for side in engine.SIDES:

                assert 0 <= weights[side] <= 1

                assert abs(
                    weights[side] - previous[side]
                ) <= 0.019

                transition_checks += 2

            previous = weights

        assert all(
            abs(
                previous[side]
                - engine.get_weights(incoming)[side]
            ) <= tolerance
            for side in engine.SIDES
        )

        transition_tests += 1


invalid_cases = [
    lambda: engine.get_weights("invalid"),
    lambda: engine.blend_weights(
        "balanced", "left_only", float("nan")
    ),
    lambda: engine.apply({}, {}, {}),
    lambda: engine.apply(
        rest, rest, sides, strength=float("inf")
    ),
    lambda: engine.apply(
        rest, rest, sides,
        weights={"Left": -1, "Right": 1}
    ),
    lambda: engine.apply(
        rest, {}, sides
    )
]

for case in invalid_cases:

    try:
        case()
    except ValueError:
        invalid_tests += 1
    else:
        raise AssertionError(
            "Invalid input was accepted"
        )


summary = {
    "styles": len(engine.STYLES),
    "style_tests": style_tests,
    "pose_samples": pose_samples,
    "rotation_checks": rotation_checks,
    "transition_tests": transition_tests,
    "transition_checks": transition_checks,
    "invalid_input_tests": invalid_tests,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

path = OUTPUT / "asymmetric_gesture_report.json"

path.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("ASYMMETRIC GESTURE ENGINE SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", path)
print("TOONFORGE ASYMMETRIC GESTURE SUCCESS")
