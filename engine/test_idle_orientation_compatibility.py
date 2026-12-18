import sys
import math
import json
import time

from pathlib import Path
from itertools import product

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))

from orientation_overlay_engine import OrientationOverlayEngine

started = time.perf_counter()

counts = {
    "suites": 0,
    "baseline_checks": 0,
    "additive_checks": 0,
    "limit_checks": 0,
    "neutral_checks": 0,
    "clamped_axes": 0
}

maximum_error = 0.0

limits = OrientationOverlayEngine.TORSO_LIMITS

for baseline, idle, orientation in product(
    (-30, -25, -10, -5, 0, 5, 10, 25, 30),
    (-0.6, -0.3, 0, 0.3, 0.6),
    (-25, -10, -5, 0, 5, 10, 25)
):

    base = tuple(
        math.radians(baseline + idle)
        for _ in range(3)
    )

    offset = tuple(
        math.radians(orientation)
        for _ in range(3)
    )

    result = OrientationOverlayEngine.blend(
        base, offset, limits
    )

    neutral = OrientationOverlayEngine.blend(
        base, (0.0, 0.0, 0.0), limits
    )

    for original, addition, actual, limit, zero in zip(
        base, offset, result, limits, neutral
    ):

        limit = math.radians(limit)

        lower = min(-limit, original)
        upper = max(limit, original)

        expected = max(
            lower,
            min(upper, original + addition)
        )

        error = abs(actual - expected)

        assert error <= 1e-8

        maximum_error = max(maximum_error, error)

        counts["baseline_checks"] += 1

        assert lower - 1e-8 <= actual <= upper + 1e-8

        counts["limit_checks"] += 1

        assert abs(zero - original) <= 1e-8

        counts["neutral_checks"] += 1

        if lower <= original + addition <= upper:

            assert abs(
                actual - original - addition
            ) <= 1e-8

            counts["additive_checks"] += 1

        else:

            counts["clamped_axes"] += 1

    counts["suites"] += 1

assert counts["suites"] == 315

summary = {
    **counts,
    "maximum_error": maximum_error,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

output = ROOT / "outputs/body_language"
output.mkdir(parents=True, exist_ok=True)

report = output / "idle_orientation_compatibility_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("IDLE ORIENTATION COMPATIBILITY SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE IDLE ORIENTATION COMPATIBILITY SUCCESS")