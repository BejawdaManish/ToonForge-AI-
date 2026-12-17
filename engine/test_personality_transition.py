import math
import json
import time

from pathlib import Path

from personality_engine import load_all_profiles

from personality_transition_engine import (
    PersonalityTransitionEngine
)

from gesture_motion_profile import (
    GestureMotionProfile
)

started = time.perf_counter()

TOLERANCE = 1e-8

profiles = load_all_profiles()

assert len(profiles) == 11

results = []

names = (
    "Left_Shoulder",
    "Right_Shoulder",
    "Left_Elbow",
    "Right_Elbow",
    "Left_Wrist",
    "Right_Wrist"
)

for character_id, profile in sorted(
    profiles.items()
):

    engine = PersonalityTransitionEngine(
        profile
    )

    character_results = []

    for amplitude in (
        0.0, 0.1, 0.25, 0.5,
        0.75, 1.0, 1.25
    ):

        for direction in (-1, 1):

            outgoing = {
                name: (0.0, 0.0, 0.0)
                for name in names
            }

            incoming = {
                name: (
                    direction * amplitude,
                    -direction * amplitude * 0.5,
                    amplitude * 0.25
                )
                for name in names
            }

            safe_duration = (
                engine.blender.required_duration(
                    outgoing,
                    incoming
                )
            )

            duration = engine.required_duration(
                outgoing,
                incoming
            )

            expected_duration = max(
                safe_duration,
                safe_duration / profile.motion_speed,
                0.35 / profile.motion_speed
            )

            assert abs(
                duration - expected_duration
            ) <= TOLERANCE

            assert duration >= safe_duration

            checks = 0

            for i in range(101):

                elapsed = duration * i / 100

                state = engine.blend(
                    outgoing,
                    incoming,
                    elapsed,
                    duration
                )

                for name in names:

                    for a, b, actual in zip(
                        outgoing[name],
                        incoming[name],
                        state["pose"][name]
                    ):

                        reference = (
                            GestureMotionProfile.evaluate(
                                a, b, elapsed, duration
                            )
                        )

                        assert math.isfinite(actual)

                        assert abs(
                            actual - reference["position"]
                        ) <= TOLERANCE

                        assert abs(
                            reference["velocity"]
                        ) <= 4.0 + TOLERANCE

                        assert abs(
                            reference["acceleration"]
                        ) <= 30.0 + TOLERANCE

                        assert abs(
                            reference["jerk"]
                        ) <= 400.0 + TOLERANCE

                        checks += 5

                if i == 0:
                    assert all(abs(a-b) <= TOLERANCE for name in names for a,b in zip(state["pose"][name], outgoing[name]))

                if i == 100:
                    assert all(abs(a-b) <= TOLERANCE for name in names for a,b in zip(state["pose"][name], incoming[name]))

            result = {
                "character": character_id,
                "personality": profile.type,
                "motion_speed": profile.motion_speed,
                "amplitude": amplitude,
                "direction": direction,
                "safe_duration": safe_duration,
                "duration": duration,
                "samples": 101,
                "checks": checks,
                "status": "passed"
            }

            character_results.append(result)
            results.append(result)

    print("\nCHARACTER:", character_id)
    print("PERSONALITY:", profile.type)
    print("MOTION SPEED:", profile.motion_speed)
    print("TRANSITION TESTS:", len(character_results))
    print("STATUS: PASSED")

# Verify relative personality timing.

outgoing = {
    "Joint": (0.0, 0.0, 0.0)
}

incoming = {
    "Joint": (0.5, 0.0, 0.0)
}

timings = {}

for character_id, profile in profiles.items():

    engine = PersonalityTransitionEngine(
        profile
    )

    timings[character_id] = (
        engine.required_duration(
            outgoing,
            incoming
        )
    )

assert timings["gamer_01"] < timings["doctor_01"]

ordered = sorted(
    profiles.items(),
    key=lambda item: item[1].motion_speed
)

timing_checks = 0

for previous, current in zip(
    ordered, ordered[1:]
):

    assert (
        timings[previous[0]] + TOLERANCE
        >= timings[current[0]]
    )

    timing_checks += 1

print("\nPERSONALITY TIMING COMPARISON")

for character_id, duration in sorted(
    timings.items(),
    key=lambda item: item[1]
):

    print(
        character_id,
        round(duration, 6),
        "seconds"
    )

# Invalid configuration tests.

profile = profiles["gamer_01"]

invalid_tests = [
    lambda: PersonalityTransitionEngine(
        profile, preferred_duration=0
    ),
    lambda: PersonalityTransitionEngine(
        profile, preferred_duration=-1
    ),
    lambda: PersonalityTransitionEngine(
        profile, preferred_duration=float("nan")
    ),
    lambda: PersonalityTransitionEngine(
        profile, max_velocity=0
    ),
    lambda: PersonalityTransitionEngine(
        profile, max_acceleration=-1
    ),
    lambda: PersonalityTransitionEngine(
        profile, max_jerk=0
    )
]

for test in invalid_tests:

    try:
        test()
    except ValueError:
        pass
    else:
        raise AssertionError(
            "Invalid configuration accepted"
        )

summary = {
    "characters": len(profiles),
    "personality_types": len({
        profile.type
        for profile in profiles.values()
    }),
    "total_tests": len(results),
    "passed": len(results),
    "failed": 0,
    "transition_samples": sum(
        r["samples"] for r in results
    ),
    "motion_checks": sum(
        r["checks"] for r in results
    ),
    "personality_timing_checks": timing_checks,
    "invalid_input_tests": len(invalid_tests),
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

ROOT = Path(__file__).resolve().parents[1]

output = ROOT / "outputs/smooth_transitions"
output.mkdir(parents=True, exist_ok=True)

report = output / "personality_transition_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "personality_timings": timings,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("PERSONALITY TRANSITION SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE PERSONALITY TRANSITION SUCCESS")
