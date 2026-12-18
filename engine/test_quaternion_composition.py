import math
import json
import time

from pathlib import Path
from itertools import product
from mathutils import Euler, Quaternion

from quaternion_composition_engine import (
    QuaternionCompositionEngine
)

started = time.perf_counter()

engine = QuaternionCompositionEngine()

TOLERANCE = 0.00001

counts = {
    "suites": 0,
    "quaternion_checks": 0,
    "rotation_limit_checks": 0,
    "composition_checks": 0,
    "secondary_preservation_checks": 0,
    "neutral_checks": 0,
    "determinism_checks": 0,
    "clamped_axes": 0
}

maximum_error = 0.0

def radians(values):

    return tuple(map(math.radians, values))


for base_value, primary_value, idle_value, limit_value in product(
    (-40, -25, -10, -5, 0, 5, 10, 25, 40),
    (-45, -25, -10, 0, 10, 25, 45),
    (-0.6, -0.3, 0, 0.3, 0.6),
    (10, 15, 25, 45)
):

    base = radians((
        base_value * 0.5,
        -base_value * 0.25,
        base_value
    ))

    primary = radians((
        primary_value * 0.2,
        -primary_value * 0.1,
        primary_value
    ))

    secondary = radians((
        idle_value,
        idle_value * 0.5,
        -idle_value * 0.5
    ))

    limits = radians((
        limit_value,
        limit_value,
        limit_value
    ))

    result = engine.compose(
        base, primary, secondary, limits
    )

    duplicate = engine.compose(
        base, primary, secondary, limits
    )

    assert result == duplicate

    counts["determinism_checks"] += 1

    quaternion = Quaternion(result["quaternion"])

    assert all(
        math.isfinite(v) for v in quaternion
    )

    assert abs(
        quaternion.magnitude - 1.0
    ) <= TOLERANCE

    counts["quaternion_checks"] += 1

    base_euler = Euler(base, "XYZ")

    reference = (
        base_euler.to_quaternion()
        @ Euler(secondary, "XYZ").to_quaternion()
    ).to_euler("XYZ", base_euler)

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

        assert (
            lower - TOLERANCE
            <= actual
            <= upper + TOLERANCE
        )

        counts["rotation_limit_checks"] += 1

        expected = (
            original
            + result["primary_offset"][axis]
            + result["secondary_offset"][axis]
        )

        error = abs(actual - expected)

        assert error <= TOLERANCE

        maximum_error = max(maximum_error, error)

        counts["composition_checks"] += 1

        requested = reference[axis] - base_euler[axis]

        expected_secondary = max(
            lower - original,
            min(upper - original, requested)
        )

        assert abs(
            result["secondary_offset"][axis]
            - expected_secondary
        ) <= TOLERANCE

        counts["secondary_preservation_checks"] += 1

        assert abs(
            neutral["rotation"][axis] - original
        ) <= TOLERANCE

        counts["neutral_checks"] += 1

    counts["clamped_axes"] += result["clamped_axes"]

    counts["suites"] += 1


assert counts["suites"] == 1260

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

report = output / "quaternion_composition_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("UNIVERSAL QUATERNION COMPOSITION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print(
    "TOONFORGE QUATERNION COMPOSITION REGRESSION SUCCESS"
)