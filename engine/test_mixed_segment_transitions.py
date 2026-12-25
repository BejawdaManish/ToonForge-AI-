import math

from personality_engine import load_all_profiles

from segment_gesture_coordinator import (
    SegmentGestureCoordinator
)


profiles = load_all_profiles()

passed = 0
frame_checks = 0
boundary_checks = 0
legacy_checks = 0
personality_checks = 0
protected_checks = 0
maximum_change = 0.0

for character_id, profile in profiles.items():

    engine = SegmentGestureCoordinator(
        character_id
    )

    for fps in (24, 30, 60):

        weights = {}
        segments = {}

        for frame in range(1, 8 * fps + 1):

            time = (frame - 1) / fps

            enabled = (
                2.0 <= time < 4.0
                or 6.0 <= time
            )

            segments[frame] = {
                "mode": "walk",
                "personality_movement": enabled
            }

            weights[frame] = (
                0.0
                if time < 0.5
                or 1.5 <= time < 2.5
                or 3.5 <= time < 4.5
                or 5.5 <= time < 6.5
                or time >= 7.5
                else 1.0
            )

        legacy_segments = {
            frame: {
                "mode": "walk",
                "personality_movement": False
            }
            for frame in weights
        }

        personality_segments = {
            frame: {
                "mode": "walk",
                "personality_movement": True
            }
            for frame in weights
        }

        legacy_result = engine.smooth_weights(
            weights,
            legacy_segments,
            fps
        )

        assert legacy_result == (
            engine.legacy.smooth_weights(
                weights, fps
            )
        )

        legacy_checks += len(weights)

        personality_result = engine.smooth_weights(
            weights,
            personality_segments,
            fps
        )

        personalized = engine.resolve({
            "personality_movement": True
        })

        assert personality_result == (
            personalized.smooth_weights(
                weights, fps
            )
        )

        personality_checks += len(weights)

        result = engine.smooth_weights(
            weights,
            segments,
            fps
        )

        previous = None

        for frame, value in result.items():

            assert math.isfinite(value)

            assert 0.0 <= value <= weights[frame]

            if weights[frame] == 0.0:

                assert value == 0.0

                protected_checks += 1

            if previous is not None:

                duration = max(
                    engine.resolve(
                        segments[frame - 1]
                    ).transition_duration,
                    engine.resolve(
                        segments[frame]
                    ).transition_duration
                )

                limit = 1.875 / (
                    duration * fps
                )

                change = abs(value - previous)

                assert change <= limit + 1e-9

                maximum_change = max(
                    maximum_change,
                    change
                )

                if (
                    segments[frame]
                    != segments[frame - 1]
                ):

                    boundary_checks += 1

            previous = value
            frame_checks += 1

    passed += 1

    print(
        character_id,
        profile.type,
        "PASSED"
    )

assert passed == 11

print("=" * 60)
print("MIXED SEGMENT TRANSITION SUMMARY")
print("=" * 60)
print("TOTAL CHARACTERS:", len(profiles))
print("FRAME RATES: 24, 30, 60")
print("FRAME CHECKS:", frame_checks)
print("BOUNDARY CHECKS:", boundary_checks)
print("LEGACY CHECKS:", legacy_checks)
print("PERSONALITY CHECKS:", personality_checks)
print("PROTECTED CHECKS:", protected_checks)
print("MAXIMUM WEIGHT CHANGE:", maximum_change)
print("PASSED:", passed)
print("FAILED: 0")
print("TOONFORGE MIXED SEGMENT TRANSITION SUCCESS")
