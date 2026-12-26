import math

from emotion_movement_profile_engine import (
    EmotionMovementProfile
)


engine = EmotionMovementProfile

checks = 0
scenarios = 0
failed = 0

for emotion in engine.PROFILES:

    previous = None

    for index in range(101):

        strength = index / 100.0

        result = engine.evaluate(
            emotion,
            strength
        )

        scenarios += 1

        assert result["emotion"] == emotion
        assert result["strength"] == strength

        for key in (
            "walking_multiplier",
            "arm_swing_multiplier",
            "torso_motion_multiplier"
        ):

            value = result[key]

            assert math.isfinite(value)
            assert 0.5 <= value <= 1.5

            if strength == 0.0:
                assert value == 1.0

            if previous is not None:
                assert abs(
                    value - previous[key]
                ) <= 0.005

            checks += 1

        assert -0.25 <= result["turning_bias"] <= 0.25

        if strength == 0.0:
            assert result["turning_bias"] == 0.0

        if previous is not None:
            assert abs(
                result["turning_bias"]
                - previous["turning_bias"]
            ) <= 0.005

        for key in (
            "preserve_segment_duration",
            "preserve_turn_angle",
            "preserve_foot_contact",
            "preserve_dialogue_animation"
        ):
            assert result[key] is True
            checks += 1

        previous = result

    print("EMOTION:", emotion)
    print("PROFILE:", engine.evaluate(emotion))
    print("RESULT: PASSED")


invalid_checks = 0

for emotion in ("unknown", "", None, True, 123):

    try:
        engine.evaluate(emotion)
    except ValueError:
        invalid_checks += 1
    else:
        raise AssertionError("Invalid emotion accepted")


for strength in (
    -1.0, 1.1, float("nan"),
    float("inf"), True
):

    try:
        engine.evaluate("happy", strength)
    except ValueError:
        invalid_checks += 1
    else:
        raise AssertionError("Invalid strength accepted")


assert engine.evaluate(" HAPPY ") == engine.evaluate("happy")

neutral = engine.evaluate("neutral")
talking = engine.evaluate("talking")

for key in (
    "walking_multiplier",
    "arm_swing_multiplier",
    "torso_motion_multiplier",
    "turning_bias"
):
    assert neutral[key] == talking[key]


assert (
    engine.evaluate("happy")["walking_multiplier"]
    > neutral["walking_multiplier"]
    > engine.evaluate("sad")["walking_multiplier"]
)

print("=" * 60)
print("EMOTION MOVEMENT PROFILE SUMMARY")
print("=" * 60)

print("SUPPORTED EMOTIONS:", len(engine.PROFILES))
print("SCENARIOS:", scenarios)
print("PROFILE CHECKS:", checks)
print("INVALID INPUT CHECKS:", invalid_checks)
print("FAILED:", failed)

print("TOONFORGE EMOTION MOVEMENT PROFILE SUCCESS")
