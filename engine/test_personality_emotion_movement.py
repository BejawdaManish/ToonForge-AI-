import math

from personality_emotion_movement_engine import (
    PersonalityEmotionMovementEngine
)

from emotion_movement_profile_engine import (
    EmotionMovementProfile
)


CHARACTERS = [
    "athlete_01",
    "businessman_01",
    "college_student_01",
    "developer_01",
    "doctor_01",
    "gamer_01",
    "scientist_01",
    "student_01",
    "tall_student_01",
    "teacher_01",
    "traveller_01"
]

EMOTIONS = list(
    EmotionMovementProfile.PROFILES
)

SPEEDS = (0.5, 0.75, 1.0, 1.5)

scenarios = 0
neutral_checks = 0
strength_checks = 0
protection_checks = 0
passed = 0

for character in CHARACTERS:

    engine = PersonalityEmotionMovementEngine(
        character
    )

    for speed in SPEEDS:

        baseline = engine.personality.evaluate(
            speed
        )

        neutral = engine.evaluate(
            "neutral",
            1.0,
            speed
        )

        for key in baseline:

            assert neutral[key] == baseline[key]

            neutral_checks += 1

        for emotion in EMOTIONS:

            previous = None

            for index in range(101):

                strength = index / 100.0

                result = engine.evaluate(
                    emotion,
                    strength,
                    speed
                )

                scenarios += 1

                walking = result["walking_speed_factor"]
                turning = result["turning_bias"]

                assert math.isfinite(walking)
                assert math.isfinite(turning)

                assert 0.5 <= walking <= 1.5
                assert -0.25 <= turning <= 0.25

                assert (
                    result["personality"]
                    == baseline["personality"]
                )

                if strength == 0.0:

                    assert (
                        walking
                        == baseline["walking_speed_factor"]
                    )

                    assert (
                        turning
                        == neutral["turning_bias"]
                    )

                    assert (
                        result["emotion_arm_swing_multiplier"]
                        == 1.0
                    )

                    assert (
                        result["emotion_torso_motion_multiplier"]
                        == 1.0
                    )

                    strength_checks += 4

                if previous is not None:

                    assert abs(
                        walking
                        - previous["walking_speed_factor"]
                    ) <= 0.005

                    assert abs(
                        turning
                        - previous["turning_bias"]
                    ) <= 0.005

                    strength_checks += 2

                for key in (
                    "preserve_segment_duration",
                    "preserve_turn_angle",
                    "preserve_foot_contact",
                    "preserve_dialogue_animation"
                ):

                    assert result[key] is True

                    protection_checks += 1

                previous = result

    happy = engine.evaluate("happy")
    neutral = engine.evaluate("neutral")
    sad = engine.evaluate("sad")

    assert (
        happy["walking_speed_factor"]
        >= neutral["walking_speed_factor"]
        >= sad["walking_speed_factor"]
    )

    print("=" * 60)
    print("CHARACTER:", character)
    print("PERSONALITY:", neutral["personality"])
    print("HAPPY SPEED:", happy["walking_speed_factor"])
    print("NEUTRAL SPEED:", neutral["walking_speed_factor"])
    print("SAD SPEED:", sad["walking_speed_factor"])
    print("RESULT: PASSED")

    passed += 1


assert passed == len(CHARACTERS)

print("=" * 60)
print("PERSONALITY EMOTION MOVEMENT SUMMARY")
print("=" * 60)

print("TOTAL CHARACTERS:", len(CHARACTERS))
print("PASSED CHARACTERS:", passed)
print("SUPPORTED EMOTIONS:", len(EMOTIONS))
print("SCENARIOS:", scenarios)
print("NEUTRAL COMPATIBILITY CHECKS:", neutral_checks)
print("STRENGTH CHECKS:", strength_checks)
print("PROTECTION CHECKS:", protection_checks)
print("FAILED: 0")

print("TOONFORGE PERSONALITY EMOTION MOVEMENT SUCCESS")
