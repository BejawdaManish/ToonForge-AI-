import math

from personality_engine import load_all_profiles
from personality_movement_profile_engine import (
    PersonalityMovementProfile
)


def main():

    profiles = load_all_profiles()
    results = {}

    print("=" * 60)
    print("UNIFIED PERSONALITY MOVEMENT PROFILE TEST")
    print("=" * 60)

    for character_id, profile in profiles.items():

        engine = PersonalityMovementProfile(profile)
        result = engine.evaluate()

        assert 0.5 <= result["walking_speed_factor"] <= 1.5

        for key in (
            "arm_swing_scale",
            "torso_motion_scale",
            "weight_shift_scale",
            "turning_motion_scale"
        ):
            assert math.isfinite(result[key])
            assert 0.0 <= result[key] <= 1.0

        assert 0.15 <= result["transition_duration"] <= 0.60

        assert result["preserve_segment_duration"]
        assert result["preserve_turn_angle"]
        assert result["preserve_foot_contact"]
        assert result["preserve_dialogue_animation"]

        for speed in (0.5, 0.75, 1.0, 1.5):
            assert 0.5 <= engine.walking_speed(speed) <= 1.5

        for invalid in (
            -1.0, 0.0, 2.0,
            float("nan"), float("inf"), True
        ):
            try:
                engine.walking_speed(invalid)
            except ValueError:
                pass
            else:
                raise AssertionError("Invalid speed accepted")

        results[profile.type] = result

        print(
            character_id,
            profile.type,
            "SPEED:", round(result["walking_speed_factor"], 4),
            "ARM:", result["arm_swing_scale"],
            "TORSO:", result["torso_motion_scale"],
            "PASSED"
        )

    assert len(profiles) == 11
    assert len(results) == 7

    assert (
        results["energetic"]["walking_speed_factor"]
        > results["friendly"]["walking_speed_factor"]
        > results["calm"]["walking_speed_factor"]
    )

    print("=" * 60)
    print("TOTAL CHARACTERS:", len(profiles))
    print("PERSONALITY TYPES:", len(results))
    print("PASSED:", len(profiles))
    print("FAILED: 0")
    print("=" * 60)
    print("TOONFORGE PERSONALITY MOVEMENT PROFILE SUCCESS")


if __name__ == "__main__":
    main()
