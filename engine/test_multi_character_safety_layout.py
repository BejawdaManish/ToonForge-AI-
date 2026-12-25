
import math

from multi_character_safety_layout import (
    MultiCharacterSafetyLayout
)

from locomotion_safety_layout import (
    LocomotionSafetyLayout
)

engine = MultiCharacterSafetyLayout(0.25)
validator = LocomotionSafetyLayout(0.25)


def bounds(x):

    return {
        frame: {
            "minimum_x": x + movement,
            "maximum_x": x + movement + 1.0
        }
        for frame, movement in enumerate(
            (0.0, 0.1, 0.2, 0.1, 0.0),
            1
        )
    }


scenarios = [
    ("safe_pair", [0.0, 1.4]),
    ("unsafe_pair", [0.0, 1.191]),
    ("overlapping_pair", [0.0, 0.8]),
    ("safe_triple", [0.0, 1.4, 2.8]),
    ("unsafe_triple", [0.0, 1.1, 2.2]),
    ("overlapping_triple", [0.0, 0.7, 1.4]),
    ("four_actors", [0.0, 0.8, 1.9, 2.7]),
    ("single_actor", [0.0])
]

passed = 0
pair_checks = 0
frame_checks = 0

for name, positions in scenarios:

    order = [
        chr(65 + i)
        for i in range(len(positions))
    ]

    trajectories = {
        aid: bounds(x)
        for aid, x in zip(order, positions)
    }

    result = engine.calculate(
        trajectories,
        order
    )

    offsets = result["offsets"]

    corrected = {
        aid: {
            frame: {
                key: value + offsets[aid]
                for key, value in data.items()
            }
            for frame, data in frames.items()
        }
        for aid, frames in trajectories.items()
    }

    for i, left in enumerate(order):

        for right in order[i + 1:]:

            verification = validator.required_offset(
                corrected[left],
                corrected[right]
            )

            assert (
                verification["minimum_original_gap"]
                >= 0.25 - 1e-9
            )

            pair_checks += 1

            frame_checks += verification[
                "frame_checks"
            ]

    repeated = engine.calculate(
        corrected,
        order
    )

    assert all(
        abs(value) <= 1e-9
        for value in repeated["offsets"].values()
    )

    assert math.isclose(
        min(offsets.values())
        + max(offsets.values()),
        0.0,
        abs_tol=1e-9
    )

    if name.startswith("safe") or name == "single_actor":

        assert not result["correction_required"]

    else:

        assert result["correction_required"]

    passed += 1

    print(
        name,
        "| OFFSETS:",
        {
            aid: round(value, 6)
            for aid, value in offsets.items()
        },
        "| PASSED"
    )

print("=" * 60)
print("MULTI CHARACTER SAFETY LAYOUT SUMMARY")
print("=" * 60)

print("TOTAL SCENARIOS:", len(scenarios))
print("PASSED:", passed)
print("PAIR CHECKS:", pair_checks)
print("FRAME CHECKS:", frame_checks)
print("REPEATED CORRECTION: PASSED")
print("FAILED:", len(scenarios) - passed)

print("MULTI CHARACTER SAFETY LAYOUT SUCCESS")
