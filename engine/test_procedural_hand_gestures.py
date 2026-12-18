import json
import math
import time

from pathlib import Path

from procedural_hand_gesture_engine import (
    ProceduralHandGestureEngine
)

from context_gesture_mapping_engine import (
    ContextGestureMappingEngine
)

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

engine = ProceduralHandGestureEngine

start = time.perf_counter()

TOLERANCE = 1e-9

expected_gestures = {
    config[0]
    for config in
    ContextGestureMappingEngine.MAPPINGS.values()
}

assert expected_gestures == set(
    engine.GESTURES
)

expected_joints = {
    f"{side}_{joint}"
    for side in engine.SIDES
    for joint in engine.JOINTS
}

passed = 0
gesture_tests = 0
samples = 0
rotation_checks = 0
limit_checks = 0
symmetry_checks = 0
neutral_checks = 0
endpoint_checks = 0
repeatability_checks = 0
movement_checks = 0
invalid_checks = 0

results = []

for gesture in engine.GESTURES:

    print("\nGESTURE:", gesture)

    maximum_rotation = 0.0

    for duration in (0.8, 1.5, 2.5):

        for strength in (
            0.0,
            0.25,
            0.5,
            0.75,
            1.0
        ):

            peak = 0.0

            for sample in range(121):

                t = duration * sample / 120.0

                pose = engine.evaluate(
                    gesture,
                    t,
                    duration,
                    strength
                )

                samples += 1

                assert set(pose) == expected_joints

                for name, rotation in pose.items():

                    joint = name.split("_", 1)[1]

                    limit = engine.LIMITS[joint]

                    assert len(rotation) == 3

                    for value in rotation:

                        assert math.isfinite(value)

                        rotation_checks += 1

                        assert abs(value) <= (
                            limit + TOLERANCE
                        )

                        limit_checks += 1

                        peak = max(
                            peak,
                            abs(value)
                        )

                        maximum_rotation = max(
                            maximum_rotation,
                            abs(math.degrees(value))
                        )

                # Verify mirrored left/right offsets.

                for joint in engine.JOINTS:

                    left = pose[f"Left_{joint}"]
                    right = pose[f"Right_{joint}"]

                    assert abs(
                        left[0] - right[0]
                    ) <= TOLERANCE

                    assert abs(
                        left[1] + right[1]
                    ) <= TOLERANCE

                    assert abs(
                        left[2] + right[2]
                    ) <= TOLERANCE

                    symmetry_checks += 3

                if strength == 0.0:

                    assert all(
                        abs(value) <= TOLERANCE
                        for rotation in pose.values()
                        for value in rotation
                    )

                    neutral_checks += 1

                if sample in (0, 120):

                    assert all(
                        abs(value) <= TOLERANCE
                        for rotation in pose.values()
                        for value in rotation
                    )

                    endpoint_checks += 1

                repeated = engine.evaluate(
                    gesture,
                    t,
                    duration,
                    strength
                )

                assert repeated == pose

                repeatability_checks += 1

            if strength > 0:

                assert peak > 0.001

                movement_checks += 1

            gesture_tests += 1

    passed += 1

    results.append({
        "gesture": gesture,
        "maximum_rotation_degrees":
            maximum_rotation,
        "status": "passed"
    })

    print(
        "MAXIMUM ROTATION:",
        maximum_rotation
    )

    print("STATUS: PASSED")


# Verify gestures return to rest
# after their specified duration.

post_duration_checks = 0

for gesture in engine.GESTURES:

    pose = engine.evaluate(
        gesture,
        t=3.0,
        duration=1.5
    )

    assert all(
        abs(value) <= TOLERANCE
        for rotation in pose.values()
        for value in rotation
    )

    post_duration_checks += 1


# Verify all gestures have distinct
# generated motion signatures.

signatures = set()

for gesture in engine.GESTURES:

    signature = tuple(
        value
        for fraction in (
            0.25, 0.4, 0.6, 0.75
        )
        for rotation in engine.evaluate(
            gesture,
            t=1.5 * fraction,
            duration=1.5
        ).values()
        for value in rotation
    )

    signatures.add(signature)

assert len(signatures) == len(
    engine.GESTURES
)


INVALID_CASES = [

    lambda: engine.evaluate(
        "invalid", 0.5
    ),

    lambda: engine.evaluate(
        "wave", -1.0
    ),

    lambda: engine.evaluate(
        "wave", 0.5, duration=0.0
    ),

    lambda: engine.evaluate(
        "wave", float("nan")
    ),

    lambda: engine.evaluate(
        "wave", 0.5,
        duration=float("inf")
    ),

    lambda: engine.evaluate(
        "wave", 0.5,
        strength=float("nan")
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
    **engine.statistics(),

    "passed": passed,
    "failed": 0,

    "gesture_tests": gesture_tests,
    "pose_samples": samples,

    "rotation_checks": rotation_checks,
    "limit_checks": limit_checks,
    "symmetry_checks": symmetry_checks,

    "neutral_checks": neutral_checks,
    "endpoint_checks": endpoint_checks,

    "repeatability_checks":
        repeatability_checks,

    "movement_checks": movement_checks,

    "post_duration_checks":
        post_duration_checks,

    "distinct_motion_signatures":
        len(signatures),

    "invalid_input_checks":
        invalid_checks,

    "total_counted_checks": (
        rotation_checks
        + limit_checks
        + symmetry_checks
        + neutral_checks
        + endpoint_checks
        + repeatability_checks
        + movement_checks
        + post_duration_checks
        + invalid_checks
    ),

    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

path = OUTPUT / "procedural_hand_gesture_report.json"

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("PROCEDURAL HAND GESTURE SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE PROCEDURAL HAND GESTURE SUCCESS")
