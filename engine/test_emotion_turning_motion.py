import math

from emotion_turning_motion_engine import (
    EmotionTurningMotionEngine
)

from emotion_movement_profile_engine import (
    EmotionMovementProfile
)

from personality_turning_motion_engine import (
    PersonalityTurningMotionEngine
)

from turning_motion_engine import TurningMotionEngine


CHARACTERS = (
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
)

EMOTIONS = tuple(EmotionMovementProfile.PROFILES)

STRENGTHS = (0.0, 0.25, 0.5, 0.75, 1.0)

checks = 0
scenarios = 0
compatibility_checks = 0
max_endpoint_error = 0.0
min_derivative = float("inf")

for character in CHARACTERS:

    for personality_enabled in (False, True):

        for emotion in EMOTIONS:

            for strength in STRENGTHS:

                engine = EmotionTurningMotionEngine(
                    character,
                    emotion,
                    strength,
                    personality_enabled
                )

                assert -0.25 <= engine.bias <= 0.25

                for angle in (-180, -90, 0, 90, 180):

                    turn = TurningMotionEngine(
                        start_heading=0.0,
                        target_heading=angle,
                        duration=4.0,
                        direction="left" if angle >= 0 else "right",
                        personality_motion=engine
                    )

                    previous = -1.0

                    for i in range(101):

                        progress = i / 100.0

                        timing = engine.evaluate(progress)

                        adjusted = timing["adjusted_progress"]
                        derivative = timing["progress_derivative"]

                        assert math.isfinite(adjusted)
                        assert 0.0 <= adjusted <= 1.0
                        assert adjusted >= previous - 1e-12
                        assert derivative > 0.0

                        previous = adjusted

                        min_derivative = min(
                            min_derivative,
                            derivative
                        )

                        sample = turn.evaluate(progress * 4.0)

                        assert math.isfinite(
                            sample["angular_velocity"]
                        )

                        assert math.isfinite(
                            sample["angular_acceleration"]
                        )

                        if angle != 0:
                            assert (
                                sample["angular_velocity"] * angle
                                >= -1e-9
                            )

                        if strength == 0.0 or emotion in (
                            "neutral", "talking"
                        ):

                            baseline = (
                                PersonalityTurningMotionEngine(
                                    character
                                )
                                if personality_enabled
                                else None
                            )

                            expected = (
                                baseline.evaluate(progress)[
                                    "adjusted_progress"
                                ]
                                if baseline is not None
                                else progress
                            )

                            assert abs(adjusted - expected) < 1e-12

                            compatibility_checks += 1

                        checks += 1

                    start = turn.evaluate(0.0)
                    end = turn.evaluate(4.0)

                    endpoint_error = abs(
                        end["rotation_degrees"] - angle
                    )

                    max_endpoint_error = max(
                        max_endpoint_error,
                        endpoint_error
                    )

                    assert endpoint_error < 1e-9
                    assert abs(start["rotation_degrees"]) < 1e-9
                    assert abs(start["angular_velocity"]) < 1e-9
                    assert abs(end["angular_velocity"]) < 1e-9
                    assert abs(start["angular_acceleration"]) < 1e-9
                    assert abs(end["angular_acceleration"]) < 1e-9
                    assert end["completed"]

                    scenarios += 1

    print("PASSED:", character)


print("=" * 60)
print("EMOTION TURNING MOTION SUMMARY")
print("=" * 60)
print("CHARACTERS:", len(CHARACTERS))
print("EMOTIONS:", len(EMOTIONS))
print("STRENGTH_LEVELS:", len(STRENGTHS))
print("SCENARIOS:", scenarios)
print("FRAME_CHECKS:", checks)
print("COMPATIBILITY_CHECKS:", compatibility_checks)
print("MIN_PROGRESS_DERIVATIVE:", min_derivative)
print("MAX_ENDPOINT_ERROR:", max_endpoint_error)
print("FAILED: 0")
print("TOONFORGE EMOTION TURNING MOTION SUCCESS")
