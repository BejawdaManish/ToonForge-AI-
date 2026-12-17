import math
import json

from pathlib import Path

from universal_head_motion_library import (
    MOTIONS,
    evaluate_motion,
    blend_motion
)

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/universal_head_motion"

OUTPUT.mkdir(parents=True, exist_ok=True)

FPS = 30
FRAMES = 120

names = [
    name for name in MOTIONS
    if name != "neutral"
]

results = []

motion_checks = 0
intensity_checks = 0
blend_checks = 0


def equal(a, b):

    return all(
        abs(x - y) < 0.000001
        for x, y in zip(a, b)
    )


for name in names:

    maximum = [0.0, 0.0, 0.0]

    for frame in range(FRAMES):

        t = frame / FPS

        normal = evaluate_motion(name, t)

        assert len(normal) == 3

        assert all(
            math.isfinite(v)
            for v in normal
        )

        motion_checks += 1

        for axis, value in enumerate(normal):

            maximum[axis] = max(
                maximum[axis],
                abs(value)
            )

        for intensity in (0.0, 0.5, 1.0, 1.5, 2.0):

            actual = evaluate_motion(
                name, t, intensity
            )

            expected = tuple(
                v * intensity
                for v in normal
            )

            assert equal(actual, expected)

            intensity_checks += 1

        base = evaluate_motion("idle", t)

        assert equal(
            blend_motion(name, t, t, 0.0),
            base
        )

        assert equal(
            blend_motion(name, t, t, 1.0),
            normal
        )

        midpoint = blend_motion(
            name, t, t, 0.5
        )

        expected_midpoint = tuple(
            (a + b) / 2
            for a, b in zip(base, normal)
        )

        assert equal(
            midpoint,
            expected_midpoint
        )

        blend_checks += 3

    assert max(maximum) > 0.0001

    results.append({
        "motion": name,
        "frames": FRAMES,
        "maximum_rotation_degrees": maximum,
        "status": "passed"
    })

    print(
        "MOTION:", name,
        "| FRAMES:", FRAMES,
        "| MAX ROTATION:",
        [round(v, 3) for v in maximum],
        "| PASSED"
    )

report = OUTPUT / "motion_library_report.json"

report.write_text(
    json.dumps(results, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("TOONFORGE HEAD MOTION LIBRARY SUMMARY")
print("=" * 60)

print("TOTAL MOTIONS:", len(names))
print("PASSED:", len(results))
print("FAILED: 0")
print("MOTION CHECKS:", motion_checks)
print("INTENSITY CHECKS:", intensity_checks)
print("BLEND CHECKS:", blend_checks)

print(
    "TOTAL CHECKS:",
    motion_checks + intensity_checks + blend_checks
)

print("REPORT:", report)
print("TOONFORGE HEAD MOTION LIBRARY VALIDATION SUCCESS")
