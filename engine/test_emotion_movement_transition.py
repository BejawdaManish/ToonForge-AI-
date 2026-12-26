from emotion_movement_transition_engine import (
    EmotionMovementTransitionEngine
)

from emotion_movement_profile_engine import (
    EmotionMovementProfile
)


EMOTIONS = list(
    EmotionMovementProfile.PROFILES
)

FPS_VALUES = (24, 30, 60)

TOLERANCE = 1e-9

scenarios = 0
channel_checks = 0
continuity_checks = 0
repeated_target_checks = 0
interruption_checks = 0

for fps in FPS_VALUES:

    dt = 1.0 / fps

    for first in EMOTIONS:

        for second in EMOTIONS:

            engine = EmotionMovementTransitionEngine(
                duration=0.4
            )

            engine.reset(first)

            start = engine.profile(first)
            target = engine.profile(second)

            engine.set_target(second)

            previous = engine.evaluate(0.0)

            for key in engine.CHANNELS:

                assert abs(
                    previous[key] - start[key]
                ) <= TOLERANCE

                continuity_checks += 1

            for frame in range(fps):

                assert not engine.set_target(second)

                repeated_target_checks += 1

                result = engine.evaluate(dt)

                for key in engine.CHANNELS:

                    minimum = min(
                        start[key], target[key]
                    )

                    maximum = max(
                        start[key], target[key]
                    )

                    assert (
                        minimum - TOLERANCE
                        <= result[key]
                        <= maximum + TOLERANCE
                    )

                    channel_checks += 1

                    if target[key] >= start[key]:

                        assert (
                            result[key]
                            >= previous[key] - TOLERANCE
                        )

                    else:

                        assert (
                            result[key]
                            <= previous[key] + TOLERANCE
                        )

                    continuity_checks += 1

                previous = result

            assert result["completed"]

            for key in engine.CHANNELS:

                assert abs(
                    result[key] - target[key]
                ) <= TOLERANCE

                channel_checks += 1

            scenarios += 1

    print("FPS:", fps)
    print("ALL EMOTION PAIRS: PASSED")


for first in EMOTIONS:

    for second in EMOTIONS:

        for third in EMOTIONS:

            engine = EmotionMovementTransitionEngine()

            engine.reset(first)
            engine.set_target(second)

            before = engine.evaluate(0.15)

            engine.set_target(third)

            after = engine.evaluate(0.0)

            for key in engine.CHANNELS:

                assert abs(
                    before[key] - after[key]
                ) <= TOLERANCE

                interruption_checks += 1

            final = engine.evaluate(1.0)

            expected = engine.profile(third)

            assert final["completed"]

            for key in engine.CHANNELS:

                assert abs(
                    final[key] - expected[key]
                ) <= TOLERANCE

                interruption_checks += 1


invalid_checks = 0

for value in (
    -1.0, 0.0, float("nan"),
    float("inf"), True
):

    try:
        EmotionMovementTransitionEngine(value)
    except ValueError:
        invalid_checks += 1
    else:
        raise AssertionError("Invalid duration accepted")


engine = EmotionMovementTransitionEngine()

for value in (
    -1.0, float("nan"),
    float("inf"), True
):

    try:
        engine.evaluate(value)
    except ValueError:
        invalid_checks += 1
    else:
        raise AssertionError("Invalid time step accepted")


print("=" * 60)
print("EMOTION MOVEMENT TRANSITION SUMMARY")
print("=" * 60)

print("SUPPORTED EMOTIONS:", len(EMOTIONS))
print("FPS CONFIGURATIONS:", len(FPS_VALUES))
print("TRANSITION SCENARIOS:", scenarios)
print("CHANNEL CHECKS:", channel_checks)
print("CONTINUITY CHECKS:", continuity_checks)
print("REPEATED TARGET CHECKS:", repeated_target_checks)
print("INTERRUPTION CHECKS:", interruption_checks)
print("INVALID INPUT CHECKS:", invalid_checks)
print("FAILED: 0")

print("TOONFORGE EMOTION MOVEMENT TRANSITION SUCCESS")
