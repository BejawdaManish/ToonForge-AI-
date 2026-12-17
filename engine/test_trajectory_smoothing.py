import math
import json
import time

from pathlib import Path

from personality_engine import load_all_profiles
from trajectory_smoothing_engine import (
    TrajectorySmoothingEngine
)
from motion_analysis_engine import analyze_motion

started = time.perf_counter()

profiles = load_all_profiles()

assert len(profiles) == 11

results = []
checks = 0

for character_id, profile in sorted(profiles.items()):

    engine = TrajectorySmoothingEngine(
        fps=30,
        motion_speed=profile.motion_speed
    )

    assert abs(sum(engine.kernel) - 1.0) < 1e-10

    constant = [(0.2, -0.3, 0.4)] * 180

    filtered_constant = engine.smooth_track(
        constant
    )

    for sample in filtered_constant:

        for actual, expected in zip(
            sample, constant[0]
        ):

            assert abs(actual - expected) < 1e-10

            checks += 1

    samples = []

    for frame in range(180):

        t = frame / 30

        amplitude = (
            0.05 if frame < 30
            else 0.8 if frame < 90
            else 0.4 if frame < 120
            else 0.05
        )

        samples.append((
            amplitude * math.sin(
                t * 4 * profile.motion_speed
            ),
            amplitude * math.cos(
                t * 3 * profile.motion_speed
            ),
            amplitude * math.sin(t * 2)
        ))

    filtered = engine.smooth_track(samples)

    assert len(filtered) == len(samples)

    for axis in range(3):

        minimum = min(s[axis] for s in samples)
        maximum = max(s[axis] for s in samples)

        for sample in filtered:

            assert math.isfinite(sample[axis])

            assert minimum - 1e-10 <= (
                sample[axis]
            ) <= maximum + 1e-10

            checks += 2

    baseline = analyze_motion(samples, 30)
    smooth = analyze_motion(filtered, 30)

    comparison = {}

    for metric in (
        "velocity",
        "acceleration",
        "jerk"
    ):

        before = baseline[metric]["maximum"]
        after = smooth[metric]["maximum"]

        reduction = (
            100 * (before - after) / before
        )

        comparison[metric] = {
            "baseline": before,
            "smooth": after,
            "reduction_percent": reduction
        }

        assert after < before, (
            character_id, metric, before, after
        )

        checks += 1

    results.append({
        "character": character_id,
        "personality": profile.type,
        "settings": engine.statistics(),
        "comparison": comparison,
        "status": "passed"
    })

    print("\nCHARACTER:", character_id)
    print("PERSONALITY:", profile.type)

    for metric, values in comparison.items():

        print(
            metric.upper(),
            "REDUCTION:",
            round(values["reduction_percent"], 2),
            "%"
        )

    print("STATUS: PASSED")

summary = {
    "characters": len(profiles),
    "passed": len(results),
    "failed": 0,
    "numerical_checks": checks,
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

for metric in (
    "velocity",
    "acceleration",
    "jerk"
):

    summary[f"minimum_{metric}_reduction"] = min(
        r["comparison"][metric]["reduction_percent"]
        for r in results
    )

    summary[f"average_{metric}_reduction"] = sum(
        r["comparison"][metric]["reduction_percent"]
        for r in results
    ) / len(results)

output = (
    Path(__file__).resolve().parents[1]
    / "outputs/smooth_transitions"
)

output.mkdir(parents=True, exist_ok=True)

report = output / "trajectory_smoothing_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("TRAJECTORY SMOOTHING SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE TRAJECTORY SMOOTHING SUCCESS")
