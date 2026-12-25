from personality_engine import load_all_profiles

from personality_movement_profile_engine import (
    PersonalityMovementProfile
)

from segment_gesture_coordinator import (
    SegmentGestureCoordinator
)


profiles = load_all_profiles()

passed = 0
checks = 0

for character_id, profile in profiles.items():

    coordinator = SegmentGestureCoordinator(
        character_id
    )

    expected = (
        PersonalityMovementProfile
        .from_character(character_id)
        .evaluate()["transition_duration"]
    )

    for mode in ("walk", "turn"):

        for enabled in (
            False, True, False, True, False
        ):

            segment = {
                "mode": mode,
                "personality_movement": enabled
            }

            engine = coordinator.resolve(segment)

            assert engine.transition_duration == (
                expected if enabled else 0.35
            )

            for role in (
                "speaker", "listener", "idle"
            ):

                result = engine.evaluate(
                    role,
                    mode,
                    0.5
                )

                baseline = coordinator.legacy.evaluate(
                    role,
                    mode,
                    0.5
                )

                assert result == baseline

                if role == "speaker":

                    assert result["arm_weight"] == 0.0
                    assert result["torso_weight"] == 0.0
                    assert result["head_weight"] == 0.0

                checks += 1

    assert coordinator.resolve(
        {"mode": "stand"}
    ).transition_duration == 0.35

    for invalid in ("true", 1, None):

        try:

            coordinator.resolve({
                "mode": "walk",
                "personality_movement": invalid
            })

        except ValueError:
            pass

        else:
            raise AssertionError(
                "Invalid flag accepted"
            )

    passed += 1

    print(
        character_id,
        profile.type,
        "LEGACY:", 0.35,
        "PERSONALITY:", expected,
        "PASSED"
    )

assert passed == 11

print("=" * 60)
print("SEGMENT GESTURE ISOLATION SUMMARY")
print("=" * 60)
print("TOTAL CHARACTERS:", len(profiles))
print("SEGMENT ROLE CHECKS:", checks)
print("PASSED:", passed)
print("FAILED: 0")
print("TOONFORGE SEGMENT GESTURE ISOLATION SUCCESS")
