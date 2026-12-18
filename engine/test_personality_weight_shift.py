import json
import math
import time

from pathlib import Path

from personality_engine import load_all_profiles

from weight_shift_engine import WeightShiftEngine

from personality_weight_shift_engine import (
    PersonalityWeightShiftEngine
)

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

start = time.perf_counter()

profiles = load_all_profiles()

TOLERANCE = 1e-9

passed = 0
samples = 0
balance_checks = 0
rotation_checks = 0
neutral_checks = 0
repeatability_checks = 0
periodicity_checks = 0
phase_checks = 0
disabled_checks = 0

results = []

for character_id, profile in sorted(
    profiles.items()
):

    print("\n" + "=" * 60)
    print("CHARACTER:", character_id)

    engine = PersonalityWeightShiftEngine(
        profile
    )

    stats = engine.statistics()

    print("PERSONALITY:", profile.type)
    print("INTENSITY:", engine.intensity)
    print("EFFECTIVE PERIOD:",
          stats["effective_period"])

    maximum_lean = 0.0
    maximum_twist = 0.0

    for frame in range(360):

        t = frame / 30.0

        for strength in (
            0.0, 0.25, 0.5, 0.75, 1.0
        ):

            for phase in (
                0.0,
                math.pi / 2,
                math.pi
            ):

                pose = engine.evaluate(
                    t,
                    strength,
                    phase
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

                assert all(
                    math.isfinite(v)
                    for v in rotation
                )

                assert rotation[0] == 0.0

                lean = abs(
                    math.degrees(rotation[1])
                )

                twist = abs(
                    math.degrees(rotation[2])
                )

                assert lean <= (
                    stats["maximum_lean_degrees"]
                    + TOLERANCE
                )

                assert twist <= (
                    stats["maximum_twist_degrees"]
                    + TOLERANCE
                )

                rotation_checks += 6

                maximum_lean = max(
                    maximum_lean,
                    lean
                )

                maximum_twist = max(
                    maximum_twist,
                    twist
                )

                repeated = engine.evaluate(
                    t,
                    strength,
                    phase
                )

                assert repeated == pose

                repeatability_checks += 1

                repeated_cycle = engine.evaluate(
                    t + stats["effective_period"],
                    strength,
                    phase
                )

                assert abs(
                    repeated_cycle["bias"]
                    - pose["bias"]
                ) <= TOLERANCE

                periodicity_checks += 1

                opposite = engine.evaluate(
                    t,
                    strength,
                    phase + math.pi
                )

                assert abs(
                    opposite["bias"] + pose["bias"]
                ) <= TOLERANCE

                phase_checks += 1

                if strength == 0:

                    assert pose["bias"] == 0.0
                    assert left == 0.5
                    assert right == 0.5

                    assert rotation == (
                        0.0, 0.0, 0.0
                    )

                    neutral_checks += 1

    # Test disabled gestures without modifying
    # the original personality configuration.

    class DisabledProfile:

        type = profile.type
        motion_speed = profile.motion_speed

        def enabled(self, feature):
            return False

    disabled = PersonalityWeightShiftEngine(
        DisabledProfile()
    )

    for t in (0.0, 1.0, 3.0, 6.0):

        pose = disabled.evaluate(
            t,
            strength=1.0,
            phase_offset=math.pi / 2
        )

        assert pose["bias"] == 0.0
        assert pose["rotation"] == (0.0, 0.0, 0.0)

        disabled_checks += 1

    results.append({
        "character": character_id,
        **stats,
        "observed_maximum_lean": maximum_lean,
        "observed_maximum_twist": maximum_twist,
        "status": "passed"
    })

    passed += 1

    print("MAXIMUM LEAN:", maximum_lean)
    print("MAXIMUM TWIST:", maximum_twist)
    print("STATUS: PASSED")

assert len(profiles) == 11
assert passed == len(profiles)

summary = {
    "characters": len(profiles),
    "passed": passed,
    "failed": 0,
    "personality_types": len(
        PersonalityWeightShiftEngine.SETTINGS
    ),
    "pose_samples": samples,
    "balance_checks": balance_checks,
    "rotation_checks": rotation_checks,
    "neutral_checks": neutral_checks,
    "repeatability_checks": repeatability_checks,
    "periodicity_checks": periodicity_checks,
    "phase_checks": phase_checks,
    "disabled_checks": disabled_checks,
    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

path = OUTPUT / "personality_weight_shift_report.json"

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("PERSONALITY WEIGHT SHIFT SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE PERSONALITY WEIGHT SHIFT SUCCESS")
