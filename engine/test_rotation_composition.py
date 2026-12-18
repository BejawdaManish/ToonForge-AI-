import math
import json
import time

from pathlib import Path
from itertools import product

from rotation_composition_engine import (
    RotationCompositionEngine
)

started = time.perf_counter()

engine = RotationCompositionEngine()

counts = {
    "suites": 0,
    "rotation_limit_checks": 0,
    "composition_checks": 0,
    "secondary_preservation_checks": 0,
    "neutral_checks": 0,
    "determinism_checks": 0,
    "clamped_axes": 0
}

maximum_error = 0.0
tolerance = 1e-9

for base_value, primary_value, idle_value, limit_value in product(
    (-40, -25, -10, -5, 0, 5, 10, 25, 40),
    (-45, -25, -10, -5, 0, 5, 10, 25, 45),
    (-0.6, -0.3, 0, 0.3, 0.6),
    (10, 15, 25, 45)
):

    base = tuple(
        math.radians(v)
        for v in (base_value, -base_value, base_value)
    )

    primary = tuple(
        math.radians(v)
        for v in (primary_value, -primary_value, primary_value)
    )

    secondary = tuple(
        math.radians(v)
        for v in (idle_value, -idle_value, idle_value)
    )

    limits = (math.radians(limit_value),) * 3

    result = engine.compose(
        base, primary, secondary, limits
    )

    duplicate = engine.compose(
        base, primary, secondary, limits
    )

    assert result == duplicate

    counts["determinism_checks"] += 1

    neutral = engine.compose(
        base,
        (0.0, 0.0, 0.0),
        (0.0, 0.0, 0.0),
        limits
    )

    for axis in range(3):

        original = base[axis]
        limit = limits[axis]

        lower = min(-limit, original)
        upper = max(limit, original)

        actual = result["rotation"][axis]

        assert math.isfinite(actual)

        assert lower - tolerance <= actual <= upper + tolerance

        counts["rotation_limit_checks"] += 1

        expected = (
            original
            + result["primary_offset"][axis]
            + result["secondary_offset"][axis]
        )

        error = abs(actual - expected)

        assert error <= tolerance

        maximum_error = max(maximum_error, error)

        counts["composition_checks"] += 1

        requested = secondary[axis]

        expected_secondary = max(
            lower - original,
            min(upper - original, requested)
        )

        assert abs(
            result["secondary_offset"][axis]
            - expected_secondary
        ) <= tolerance

        counts["secondary_preservation_checks"] += 1

        assert abs(
            neutral["rotation"][axis] - original
        ) <= tolerance

        counts["neutral_checks"] += 1

    counts["clamped_axes"] += result["clamped_axes"]

    counts["suites"] += 1


assert counts["suites"] == 1620

summary = {
    **counts,

    "total_verified_checks": sum(
        value
        for key, value in counts.items()
        if key.endswith("_checks")
    ),

    "maximum_error": maximum_error,

    "failed": 0,

    "execution_time": round(
        time.perf_counter() - started, 4
    )
}

ROOT = Path(__file__).resolve().parents[1]

output = ROOT / "outputs/body_language/full_body"
output.mkdir(parents=True, exist_ok=True)

report = output / "rotation_composition_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("UNIVERSAL ROTATION COMPOSITION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE ROTATION COMPOSITION REGRESSION SUCCESS")
