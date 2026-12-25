import math

from personality_engine import load_all_profiles

from personality_movement_profile_engine import (
    PersonalityMovementProfile
)

from personality_turning_motion_engine import (
    PersonalityTurningMotionEngine
)

from turning_motion_engine import TurningMotionEngine

from turning_foot_placement_engine import (
    TurningFootPlacementEngine
)

from turning_body_coordination_engine import (
    TurningBodyCoordinationEngine
)


def main():

    profiles = load_all_profiles()

    passed = 0
    scaling_checks = 0
    protected_checks = 0
    invalid_checks = 0
    maximum_error = 0.0

    protected_keys = (
        "motion",
        "feet",
        "support_side",
        "support_weight",
        "pelvis_translation",
        "pelvis_heading_degrees",
        "pelvis_heading_radians",
        "pelvis_tilt_degrees",
        "pelvis_tilt_radians",
        "left_weight",
        "right_weight",
        "velocity_weight",
        "double_support"
    )

    for character_id, profile in profiles.items():

        movement = PersonalityMovementProfile.from_character(
            character_id
        )

        strength = movement.evaluate()[
            "turning_motion_scale"
        ]

        for angle in (-180, -90, -45, 45, 90, 180):

            motion = TurningMotionEngine(
                start_heading=0.0,
                target_heading=angle,
                duration=4.0,
                direction="left" if angle > 0 else "right",
                personality_motion=PersonalityTurningMotionEngine(
                    character_id
                )
            )

            feet = TurningFootPlacementEngine(
                motion,
                stance_width=0.5,
                lift_height=0.08,
                maximum_step_angle=45.0
            )

            legacy = TurningBodyCoordinationEngine(feet)

            enabled = TurningBodyCoordinationEngine(
                feet,
                personality_torso_strength=strength
            )

            disabled = TurningBodyCoordinationEngine(
                feet,
                personality_torso_strength=0.0
            )

            for frame in range(121):

                elapsed = frame / 30.0

                before = legacy.evaluate(elapsed)
                after = enabled.evaluate(elapsed)
                off = disabled.evaluate(elapsed)

                expected = (
                    before["torso_twist_degrees"]
                    * strength
                )

                error = abs(
                    after["torso_twist_degrees"]
                    - expected
                )

                assert error <= 1e-9

                assert abs(
                    after["torso_twist_degrees"]
                ) <= 12.0

                assert off["torso_twist_degrees"] == 0.0

                assert math.isclose(
                    after["torso_heading_degrees"],
                    after["pelvis_heading_degrees"]
                    + after["torso_twist_degrees"],
                    abs_tol=1e-9
                )

                assert math.isclose(
                    after["torso_twist_radians"],
                    math.radians(
                        after["torso_twist_degrees"]
                    ),
                    abs_tol=1e-9
                )

                for key in protected_keys:

                    assert after[key] == before[key]
                    assert off[key] == before[key]

                    protected_checks += 2

                if frame in (0, 120):

                    assert abs(
                        after["torso_twist_degrees"]
                    ) <= 1e-9

                maximum_error = max(
                    maximum_error,
                    error
                )

                scaling_checks += 1

        for invalid in (
            -0.1,
            1.1,
            float("nan"),
            float("inf"),
            True
        ):

            try:

                TurningBodyCoordinationEngine(
                    feet,
                    personality_torso_strength=invalid
                )

            except ValueError:

                invalid_checks += 1

            else:

                raise AssertionError(
                    "Invalid torso strength accepted"
                )

        passed += 1

        print(
            character_id,
            profile.type,
            "TORSO STRENGTH:",
            round(strength, 4),
            "PASSED"
        )

    assert passed == 11

    print("=" * 60)
    print("TOTAL CHARACTERS:", len(profiles))
    print("TURNING SCENARIOS:", len(profiles) * 6)
    print("TORSO SCALING CHECKS:", scaling_checks)
    print("PROTECTED CHECKS:", protected_checks)
    print("INVALID PARAMETER CHECKS:", invalid_checks)
    print("MAXIMUM SCALING ERROR:", maximum_error)
    print("PASSED:", passed)
    print("FAILED: 0")
    print("TOONFORGE PERSONALITY TORSO COORDINATION SUCCESS")


if __name__ == "__main__":
    main()
