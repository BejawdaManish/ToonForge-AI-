import math

from personality_engine import load_all_profiles

from personality_movement_profile_engine import (
    PersonalityMovementProfile
)

from full_body_gesture_coordinator import (
    FullBodyGestureCoordinator
)

from personality_gesture_coordinator import (
    PersonalityGestureCoordinator
)


profiles = load_all_profiles()

passed = 0
transition_checks = 0
dialogue_checks = 0
legacy_checks = 0
maximum_step = 0.0

for character_id, profile in profiles.items():

    baseline = FullBodyGestureCoordinator()

    legacy = PersonalityGestureCoordinator(
        character_id
    )

    engine = PersonalityGestureCoordinator(
        character_id,
        personality_movement=True
    )

    expected = (
        PersonalityMovementProfile
        .from_character(character_id)
        .evaluate()["transition_duration"]
    )

    assert legacy.transition_duration == 0.35

    assert engine.transition_duration == expected

    for fps in (24, 30, 60):

        weights = {
            frame: (
                0.0
                if frame <= fps
                or 2 * fps <= frame <= 3 * fps
                or frame >= 5 * fps
                else 1.0
            )
            for frame in range(1, 6 * fps + 1)
        }

        original = baseline.smooth_weights(
            weights, fps
        )

        compatible = legacy.smooth_weights(
            weights, fps
        )

        assert original == compatible

        legacy_checks += len(weights)

        result = engine.smooth_weights(
            weights, fps
        )

        previous = None

        # Quintic shaping has a maximum slope of 1.875.

        limit = 1.875 / (
            expected * fps
        )

        for frame, value in result.items():

            assert math.isfinite(value)

            assert 0.0 <= value <= weights[frame]

            if weights[frame] == 0.0:

                assert value == 0.0

                dialogue_checks += 1

            if previous is not None:

                change = abs(value - previous)

                maximum_step = max(
                    maximum_step,
                    change
                )

                assert change <= limit + 1e-9

                transition_checks += 1

            previous = value

        timeline = [
            {
                "speaker": "A",
                "start": 2.0,
                "end": 3.0
            }
        ]

        for frame in range(5 * fps + 1):

            time = frame / fps

            clearance = engine.dialogue_clearance(
                "A",
                time,
                timeline
            )

            assert 0.0 <= clearance <= 1.0

            if 2.0 <= time <= 3.0:

                assert clearance == 0.0

            else:

                distance = min(
                    abs(time - 2.0),
                    abs(time - 3.0)
                )

                expected_clearance = min(
                    1.0,
                    distance / expected
                )

                assert abs(
                    clearance - expected_clearance
                ) <= 1e-9

            dialogue_checks += 1

    for role in ("speaker", "listener", "idle"):

        for mode in ("stand", "walk", "turn"):

            for index in range(101):

                progress = index / 100.0

                result = engine.evaluate(
                    role,
                    mode,
                    progress
                )

                # Transition duration must not alter
                # existing role or channel permissions.

                assert result == baseline.evaluate(
                    role,
                    mode,
                    progress
                )

                if role == "speaker":

                    assert result["arm_weight"] == 0.0
                    assert result["torso_weight"] == 0.0
                    assert result["head_weight"] == 0.0

                assert result["preserve_root"]
                assert result["preserve_pelvis"]
                assert result["preserve_feet"]
                assert result["preserve_facial_animation"]

                dialogue_checks += 1

    passed += 1

    print(
        character_id,
        profile.type,
        "TRANSITION:",
        engine.transition_duration,
        "PASSED"
    )

assert passed == 11

print("=" * 60)
print("PERSONALITY GESTURE TRANSITION SUMMARY")
print("=" * 60)
print("TOTAL CHARACTERS:", len(profiles))
print("FRAME RATES: 24, 30, 60")
print("TRANSITION CHECKS:", transition_checks)
print("DIALOGUE CHECKS:", dialogue_checks)
print("LEGACY COMPATIBILITY CHECKS:", legacy_checks)
print("MAXIMUM WEIGHT CHANGE:", maximum_step)
print("PASSED:", passed)
print("FAILED: 0")
print("TOONFORGE PERSONALITY GESTURE TRANSITION SUCCESS")
