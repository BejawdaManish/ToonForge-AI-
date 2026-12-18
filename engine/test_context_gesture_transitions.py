import json
import math
import time

from pathlib import Path

from procedural_hand_gesture_engine import (
    ProceduralHandGestureEngine
)

from context_gesture_transition_engine import (
    ContextGestureTransitionEngine
)

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

library = ProceduralHandGestureEngine

engine = ContextGestureTransitionEngine

start = time.perf_counter()

TOLERANCE = 1e-9

gestures = tuple(library.GESTURES)

limits = {
    f"{side}_{joint}":
        library.LIMITS[joint]
    for side in library.SIDES
    for joint in library.JOINTS
}

transition_tests = 0
pose_samples = 0
rotation_checks = 0
limit_checks = 0
interpolation_checks = 0
endpoint_checks = 0
weight_checks = 0
repeatability_checks = 0
identity_checks = 0
invalid_checks = 0

maximum_error = 0.0

for outgoing_name in gestures:

    for incoming_name in gestures:

        for duration in (
            0.15, 0.30, 0.50
        ):

            previous_weight = -1.0

            for sample in range(61):

                progress = sample / 60

                elapsed = (
                    progress * duration
                )

                outgoing = library.evaluate(
                    outgoing_name,
                    0.40 + elapsed,
                    duration=1.5
                )

                incoming = library.evaluate(
                    incoming_name,
                    0.25 + elapsed,
                    duration=1.5
                )

                result = engine.blend(
                    outgoing,
                    incoming,
                    progress,
                    limits
                )

                pose_samples += 1

                weight = engine.weight(
                    progress
                )

                assert 0 <= weight <= 1

                assert (
                    weight >= previous_weight
                    - TOLERANCE
                )

                weight_checks += 2

                previous_weight = weight

                for name, rotation in (
                    result.items()
                ):

                    for axis in range(3):

                        actual = rotation[axis]

                        a = outgoing[name][axis]
                        b = incoming[name][axis]

                        expected = (
                            a * (1 - weight)
                            + b * weight
                        )

                        error = abs(
                            actual - expected
                        )

                        maximum_error = max(
                            maximum_error,
                            error
                        )

                        assert math.isfinite(
                            actual
                        )

                        rotation_checks += 1

                        assert abs(actual) <= (
                            limits[name]
                            + TOLERANCE
                        )

                        limit_checks += 1

                        assert (
                            error <= TOLERANCE
                        )

                        assert (
                            min(a, b) - TOLERANCE
                            <= actual
                            <= max(a, b) + TOLERANCE
                        )

                        interpolation_checks += 2

                        if sample == 0:

                            assert abs(
                                actual - a
                            ) <= TOLERANCE

                            endpoint_checks += 1

                        elif sample == 60:

                            assert abs(
                                actual - b
                            ) <= TOLERANCE

                            endpoint_checks += 1

                repeated = engine.blend(
                    outgoing,
                    incoming,
                    progress,
                    limits
                )

                assert repeated == result

                repeatability_checks += 1

                identity = engine.blend(
                    outgoing,
                    outgoing,
                    progress,
                    limits
                )

                assert identity == outgoing

                identity_checks += 1

            transition_tests += 1

    print(
        "TRANSITIONS PASSED:",
        outgoing_name
    )


# Check quintic endpoint derivatives.

h = 0.0001

w = engine.weight

derivatives = (
    (w(h) - w(0)) / h,

    (w(1) - w(1 - h)) / h,

    (
        w(2 * h)
        - 2 * w(h)
        + w(0)
    ) / h ** 2,

    (
        w(1)
        - 2 * w(1 - h)
        + w(1 - 2 * h)
    ) / h ** 2
)

for derivative in derivatives:

    assert abs(derivative) < 0.01

derivative_checks = len(derivatives)


# Check progress clamping.

assert w(-1) == 0.0
assert w(2) == 1.0

clamping_checks = 2


pose = library.evaluate(
    "wave",
    0.5
)

INVALID_CASES = [

    lambda: engine.weight(
        float("nan")
    ),

    lambda: engine.weight(
        float("inf")
    ),

    lambda: engine.blend(
        {}, {}, 0.5, {}
    ),

    lambda: engine.blend(
        pose, {}, 0.5, limits
    ),

    lambda: engine.blend(
        pose, pose, 0.5, {}
    ),

    lambda: engine.blend(
        {"joint": (0, 0)},
        {"joint": (0, 0)},
        0.5,
        {"joint": 1.0}
    ),

    lambda: engine.blend(
        {"joint": (0, 0, 0)},
        {"joint": (2, 0, 0)},
        0.5,
        {"joint": 1.0}
    ),

    lambda: engine.blend(
        {"joint": (0, 0, 0)},
        {"joint": (0, 0, 0)},
        0.5,
        {"joint": -1.0}
    )
]

for case in INVALID_CASES:

    try:
        case()

    except ValueError:

        invalid_checks += 1

    else:

        raise AssertionError(
            "Invalid input accepted"
        )


summary = {
    "supported_gestures": len(gestures),

    "gesture_pairs":
        len(gestures) ** 2,

    "transition_durations": 3,

    "transition_tests":
        transition_tests,

    "pose_samples":
        pose_samples,

    "rotation_checks":
        rotation_checks,

    "limit_checks":
        limit_checks,

    "interpolation_checks":
        interpolation_checks,

    "endpoint_checks":
        endpoint_checks,

    "weight_checks":
        weight_checks,

    "repeatability_checks":
        repeatability_checks,

    "identity_checks":
        identity_checks,

    "derivative_checks":
        derivative_checks,

    "clamping_checks":
        clamping_checks,

    "invalid_input_checks":
        invalid_checks,

    "maximum_error":
        maximum_error,

    "total_counted_checks": (
        rotation_checks
        + limit_checks
        + interpolation_checks
        + endpoint_checks
        + weight_checks
        + repeatability_checks
        + identity_checks
        + derivative_checks
        + clamping_checks
        + invalid_checks
    ),

    "failed": 0,

    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

path = (
    OUTPUT
    / "context_gesture_transition_report.json"
)

path.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("CONTEXT GESTURE TRANSITION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE CONTEXT GESTURE TRANSITION SUCCESS")
