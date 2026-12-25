
import math

from locomotion_safety_layout import (
    LocomotionSafetyLayout
)

engine = LocomotionSafetyLayout(0.25)

scenarios = [
    ("safe_spacing", 0.40, 0.0),
    ("athlete_doctor_synthetic", 0.191, 0.059),
    ("exact_boundary", 0.25, 0.0),
    ("touching_bounds", 0.0, 0.25),
    ("overlapping_bounds", -0.20, 0.45),
    ("large_overlap", -1.50, 1.75)
]

passed = 0

for name, gap, expected in scenarios:

    left = {
        1: {
            "minimum_x": -1.0,
            "maximum_x": 0.0
        },
        2: {
            "minimum_x": -1.0,
            "maximum_x": 0.0
        }
    }

    right = {
        1: {
            "minimum_x": 0.50,
            "maximum_x": 1.50
        },
        2: {
            "minimum_x": gap,
            "maximum_x": gap + 1.0
        }
    }

    result = engine.required_offset(left, right)

    assert math.isclose(
        result["required_offset"],
        expected,
        abs_tol=1e-9
    )

    assert (
        result["predicted_corrected_gap"]
        >= 0.25 - 1e-9
    )

    corrected = {
        frame: {
            key: value + result["required_offset"]
            for key, value in bounds.items()
        }
        for frame, bounds in right.items()
    }

    repeated = engine.required_offset(
        left, corrected
    )

    assert repeated["required_offset"] <= 1e-9

    passed += 1

    print(
        name,
        "| OFFSET:",
        round(result["required_offset"], 6),
        "| PASSED"
    )

print("=" * 60)
print("LOCOMOTION SAFETY LAYOUT SUMMARY")
print("=" * 60)
print("TOTAL SCENARIOS:", len(scenarios))
print("PASSED:", passed)
print("FAILED:", len(scenarios) - passed)
print("LOCOMOTION SAFETY LAYOUT SUCCESS")
