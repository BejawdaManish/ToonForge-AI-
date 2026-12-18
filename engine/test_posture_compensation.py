import math
import json
import time

from pathlib import Path

from personality_engine import load_all_profiles

from torso_motion_engine import TorsoMotionEngine

from personality_weight_shift_engine import (
    PersonalityWeightShiftEngine
)

from posture_compensation_engine import (
    PostureCompensationEngine
)

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

start = time.perf_counter()

profiles = load_all_profiles()

engine = PostureCompensationEngine

TOLERANCE = 1e-9

passed = 0
motion_tests = 0
samples = 0
rotation_checks = 0
limit_checks = 0
composition_checks = 0
neutral_checks = 0
scale_checks = 0
limited_samples = 0
stress_tests = 0
invalid_tests = 0

maximum = [0.0, 0.0, 0.0]

for character_id, profile in sorted(
    profiles.items()
):

    print("\nCHARACTER:", character_id)

    shift_engine = PersonalityWeightShiftEngine(
        profile
    )

    intensity = (
        0.4 + 0.6 * profile.gesture_intensity
    )

    for motion in TorsoMotionEngine.MOTIONS:

        for frame in range(120):

            t = frame / 30.0

            base = TorsoMotionEngine.evaluate(
                motion,
                t,
                strength=intensity,
                speed=profile.motion_speed
            )

            for phase in (
                0.0,
                math.pi / 2,
                math.pi
            ):

                shift = shift_engine.evaluate(
                    t,
                    phase_offset=phase
                )

                for strength in (0.0, 0.5, 1.0):

                    result = engine.combine(
                        base,
                        shift["rotation"],
                        strength
                    )

                    samples += 1

                    scale = result[
                        "compensation_scale"
                    ]

                    assert 0 <= scale <= 1

                    scale_checks += 1

                    if result["limited"]:
                        limited_samples += 1

                    for axis in range(3):

                        actual = result[
                            "rotation"
                        ][axis]

                        assert math.isfinite(actual)

                        rotation_checks += 1

                        assert abs(actual) <= (
                            engine.LIMITS[axis]
                            + TOLERANCE
                        )

                        limit_checks += 1

                        expected = (
                            base[axis]
                            + shift["rotation"][axis]
                            * strength
                            * scale
                        )

                        assert abs(
                            actual - expected
                        ) <= TOLERANCE

                        composition_checks += 1

                        maximum[axis] = max(
                            maximum[axis],
                            abs(math.degrees(actual))
                        )

                    if strength == 0:

                        assert all(
                            abs(a - b) <= TOLERANCE
                            for a, b in zip(
                                result["rotation"],
                                base
                            )
                        )

                        neutral_checks += 1

        motion_tests += 1

    passed += 1

    print("STATUS: PASSED")


# Explicit stress tests near rotation limits.

for axis, limit in enumerate(engine.LIMITS):

    for direction in (-1.0, 1.0):

        for fraction in (0.8, 0.9, 1.0):

            base = [0.0, 0.0, 0.0]
            shift = [0.0, 0.0, 0.0]

            base[axis] = (
                direction * limit * fraction
            )

            shift[axis] = (
                direction * limit * 0.5
            )

            result = engine.combine(
                base,
                shift
            )

            assert result["limited"]

            assert abs(
                result["rotation"][axis]
                - direction * limit
            ) <= TOLERANCE

            expected_scale = (
                (1.0 - fraction) / 0.5
            )

            assert abs(
                result["compensation_scale"]
                - expected_scale
            ) <= TOLERANCE

            stress_tests += 1


invalid_cases = [
    lambda: engine.combine(
        (0, 0), (0, 0, 0)
    ),
    lambda: engine.combine(
        (0, 0, 0), (0, 0)
    ),
    lambda: engine.combine(
        (float("nan"), 0, 0), (0, 0, 0)
    ),
    lambda: engine.combine(
        (0, 0, 0), (float("inf"), 0, 0)
    ),
    lambda: engine.combine(
        (0, 0, 0),
        (0, 0, 0),
        strength=float("nan")
    )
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


assert len(profiles) == 11
assert passed == len(profiles)

summary = {
    "characters": len(profiles),
    "passed": passed,
    "failed": 0,
    "motion_tests": motion_tests,
    "pose_samples": samples,
    "rotation_checks": rotation_checks,
    "limit_checks": limit_checks,
    "composition_checks": composition_checks,
    "neutral_checks": neutral_checks,
    "scale_checks": scale_checks,
    "limited_samples": limited_samples,
    "stress_tests": stress_tests,
    "invalid_input_tests": invalid_tests,
    "maximum_rotation_degrees": maximum,
    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

path = OUTPUT / "posture_compensation_report.json"

path.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("POSTURE COMPENSATION SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE POSTURE COMPENSATION SUCCESS")
