import sys
import math
import json
import time

from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from personality_engine import load_all_profiles

from personality_movement_timing_engine import (
    PersonalityMovementTimingEngine
)

start = time.perf_counter()

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

profiles = load_all_profiles()

assert len(profiles) == 11

durations = (
    0.3, 0.8, 1.5, 2.5, 4.0
)

strengths = (
    0.0, 0.25, 0.5, 0.75, 1.0
)

roles = ("speaker", "listener")

counts = {
    "timing_tests": 0,
    "timing_samples": 0,
    "duration_checks": 0,
    "transition_checks": 0,
    "progress_checks": 0,
    "envelope_checks": 0,
    "phase_checks": 0,
    "neutral_checks": 0,
    "endpoint_checks": 0,
    "repeatability_checks": 0,
    "monotonicity_checks": 0,
    "continuity_checks": 0,
    "completion_checks": 0,
    "disabled_checks": 0,
    "invalid_checks": 0
}

results = []

for character_id, profile in profiles.items():

    print("\nCHARACTER:", character_id)
    print("PERSONALITY:", profile.type)

    engine = PersonalityMovementTimingEngine(
        profile
    )

    for base_duration in durations:

        for role in roles:

            for strength in strengths:

                counts["timing_tests"] += 1

                schedule = engine.schedule(
                    base_duration,
                    role,
                    strength
                )

                duration = schedule["duration"]

                transition = schedule[
                    "transition_duration"
                ]

                assert math.isclose(
                    duration,
                    base_duration / profile.motion_speed,
                    abs_tol=1e-12
                )

                counts["duration_checks"] += 1

                assert (
                    0.0 < transition
                    <= duration * 0.25
                )

                counts["transition_checks"] += 1

                previous_progress = 0.0

                for sample in range(121):

                    t = duration * sample / 120

                    if sample == 120:

                        t = duration

                    result = engine.evaluate(
                        t,
                        base_duration,
                        role,
                        strength
                    )

                    counts["timing_samples"] += 1

                    progress = result["progress"]
                    envelope = result["envelope"]

                    assert 0.0 <= progress <= 1.0

                    counts["progress_checks"] += 1

                    assert math.isfinite(envelope)

                    assert 0.0 <= envelope <= 1.0 + 1e-9

                    counts["envelope_checks"] += 1

                    assert result["phase"] in (
                        "entry",
                        "active",
                        "exit",
                        "complete"
                    )

                    counts["phase_checks"] += 1

                    assert (
                        progress
                        >= previous_progress - 1e-9
                    )

                    counts[
                        "monotonicity_checks"
                    ] += 1

                    previous_progress = progress

                    if strength == 0.0:

                        assert envelope == 0.0

                        counts["neutral_checks"] += 1

                    if sample in (0, 120):

                        assert abs(envelope) < 1e-9

                        counts["endpoint_checks"] += 1

                    assert result == engine.evaluate(
                        t,
                        base_duration,
                        role,
                        strength
                    )

                    counts[
                        "repeatability_checks"
                    ] += 1


                epsilon = min(
                    transition * 0.0001,
                    0.000001
                )

                for boundary in (
                    transition,
                    duration - transition
                ):

                    before = engine.evaluate(
                        boundary - epsilon,
                        base_duration,
                        role,
                        strength
                    )["envelope"]

                    after = engine.evaluate(
                        boundary + epsilon,
                        base_duration,
                        role,
                        strength
                    )["envelope"]

                    assert abs(
                        before - after
                    ) < 1e-6

                    counts["continuity_checks"] += 1


                completed = engine.evaluate(
                    duration + 0.5,
                    base_duration,
                    role,
                    strength
                )

                assert completed["completed"]
                assert completed["progress"] == 1.0
                assert completed["envelope"] == 0.0
                assert completed["phase"] == "complete"

                counts["completion_checks"] += 4


    for gestures, reactions, role in (
        (False, True, "speaker"),
        (False, True, "listener"),
        (True, False, "listener")
    ):

        disabled_profile = SimpleNamespace(
            type=profile.type,
            motion_speed=profile.motion_speed,
            enabled=lambda feature: {
                "gestures": gestures,
                "listener_reactions": reactions
            }.get(feature, True)
        )

        disabled_engine = (
            PersonalityMovementTimingEngine(
                disabled_profile
            )
        )

        schedule = disabled_engine.schedule(
            1.5,
            role
        )

        for sample in range(31):

            t = (
                schedule["duration"]
                * sample / 30
            )

            result = disabled_engine.evaluate(
                t,
                1.5,
                role
            )

            assert result["envelope"] == 0.0

            counts["disabled_checks"] += 1


    results.append({
        "character": character_id,
        "personality": profile.type,
        "default_schedule": engine.schedule(),
        "statistics": engine.statistics(),
        "status": "passed"
    })

    print("DEFAULT SCHEDULE:", engine.schedule())
    print("STATUS: PASSED")


invalid_tests = (
    lambda: engine.schedule(0),
    lambda: engine.schedule(-1),
    lambda: engine.schedule(float("nan")),
    lambda: engine.schedule(float("inf")),
    lambda: engine.evaluate(-1),
    lambda: engine.evaluate(float("nan")),
    lambda: engine.evaluate(float("inf")),
    lambda: engine.schedule(1.5, "unknown"),
    lambda: engine.schedule(
        strength=float("nan")
    )
)

for test in invalid_tests:

    try:

        test()

    except ValueError:

        counts["invalid_checks"] += 1

    else:

        raise AssertionError(
            "Invalid timing input accepted"
        )


summary = {
    "characters": len(profiles),
    "passed": len(results),
    "failed": 0,
    "supported_personalities": 7,
    "supported_roles": len(roles),
    "supported_phases": 4,
    **counts,
    "total_counted_checks": sum(counts.values()),
    "execution_time": round(
        time.perf_counter() - start,
        3
    )
}

path = (
    OUTPUT
    / "personality_movement_timing_report.json"
)

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("PERSONALITY MOVEMENT TIMING SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE PERSONALITY MOVEMENT TIMING SUCCESS")
