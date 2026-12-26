import math

from emotion_movement_frame_cache import (
    EmotionMovementFrameCache
)

from emotion_walking_speed_engine import (
    EmotionWalkingSpeedEngine
)

from emotion_movement_profile_engine import (
    EmotionMovementProfile
)

from personality_movement_profile_engine import (
    PersonalityMovementProfile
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

EMOTIONS = list(EmotionMovementProfile.PROFILES)

FPS_VALUES = (24, 30, 60)

SPEEDS = (0.5, 0.75, 1.0, 1.5)

MODES = (
    (False, False),
    (True, False),
    (False, True),
    (True, True)
)

scenarios = 0
frame_checks = 0
compatibility_checks = 0
duration_checks = 0
average_checks = 0
passed = 0

for character in CHARACTERS:

    actors = [
        {
            "actor_id": "A",
            "character_id": character
        },
        {
            "actor_id": "B",
            "character_id": "student_01"
        }
    ]

    profile = PersonalityMovementProfile.from_character(
        character
    )

    for fps in FPS_VALUES:

        manifest = {
            "fps": fps,
            "total_frames": 5 * fps + 1
        }

        for emotion in EMOTIONS:

            timeline = [{
                "speaker": "A",
                "start": 0.0,
                "end": 5.0,
                "text": "The book is on the table.",
                "emotion": emotion
            }]

            cache = EmotionMovementFrameCache(
                actors,
                timeline,
                manifest
            )

            engine = EmotionWalkingSpeedEngine(cache)

            start = fps + 1
            end = 4 * fps + 1

            for speed in SPEEDS:

                for personality, emotional in MODES:

                    result = engine.resolve(
                        "A",
                        start,
                        end,
                        speed,
                        personality,
                        emotional
                    )

                    scenarios += 1

                    baseline = (
                        profile.walking_speed(speed)
                        if personality
                        else speed
                    )

                    assert result["duration"] == 3.0

                    assert result["start_frame"] == start
                    assert result["end_frame"] == end

                    assert result["frame_count"] == (
                        end - start + 1
                    )

                    duration_checks += 1

                    assert result["baseline_speed_factor"] == baseline

                    multiplier = (
                        EmotionMovementProfile.evaluate(
                            emotion
                        )["walking_multiplier"]
                        if emotional
                        else 1.0
                    )

                    expected = max(
                        0.5,
                        min(1.5, baseline * multiplier)
                    )

                    assert abs(
                        result["resolved_speed_factor"]
                        - expected
                    ) <= 1e-9

                    average_checks += 1

                    for frame, value in (
                        result["frame_speeds"].items()
                    ):

                        assert start <= frame <= end

                        assert math.isfinite(value)

                        assert 0.5 <= value <= 1.5

                        assert abs(
                            value - expected
                        ) <= 1e-9

                        frame_checks += 1

                    if not emotional:

                        assert (
                            result["resolved_speed_factor"]
                            == baseline
                        )

                        compatibility_checks += 1

                    assert result["preserve_segment_duration"]

    print("CHARACTER:", character)
    print("RESULT: PASSED")

    passed += 1


# Changing emotions inside one walking segment.

timeline = [
    {
        "speaker": "A",
        "start": 0.0,
        "end": 2.0,
        "text": "The book is here.",
        "emotion": "happy"
    },
    {
        "speaker": "A",
        "start": 2.0,
        "end": 5.0,
        "text": "The book is there.",
        "emotion": "sad"
    }
]

cache = EmotionMovementFrameCache(
    [
        {
            "actor_id": "A",
            "character_id": "athlete_01"
        },
        {
            "actor_id": "B",
            "character_id": "student_01"
        }
    ],
    timeline,
    {
        "fps": 30,
        "total_frames": 151
    }
)

engine = EmotionWalkingSpeedEngine(cache)

result = engine.resolve(
    "A",
    31,
    121,
    0.75,
    True,
    True
)

assert (
    result["minimum_speed_factor"]
    < result["resolved_speed_factor"]
    < result["maximum_speed_factor"]
)

samples = list(
    result["frame_speeds"].values()
)

expected_average = math.fsum(
    (a + b) / 2.0
    for a, b in zip(samples, samples[1:])
) / (len(samples) - 1)

assert abs(
    result["resolved_speed_factor"]
    - expected_average
) <= 1e-9

maximum_change = max(
    abs(a - b)
    for a, b in zip(samples, samples[1:])
)

assert maximum_change <= 0.10

invalid_checks = 0

for start, end in (
    (0, 100),
    (100, 100),
    (120, 100),
    (1, 152),
    (True, 100),
    (1, 100.5)
):

    try:
        engine.resolve("A", start, end)
    except ValueError:
        invalid_checks += 1
    else:
        raise AssertionError("Invalid frame range accepted")

for flag in ("true", 1, None):

    for personality, emotional in (
        (flag, False),
        (False, flag)
    ):

        try:
            engine.resolve(
                "A", 31, 121,
                0.75, personality, emotional
            )
        except ValueError:
            invalid_checks += 1
        else:
            raise AssertionError("Invalid flag accepted")


print("=" * 60)
print("EMOTION WALKING SPEED SUMMARY")
print("=" * 60)

print("TOTAL CHARACTERS:", len(CHARACTERS))
print("PASSED CHARACTERS:", passed)
print("SUPPORTED EMOTIONS:", len(EMOTIONS))
print("FPS CONFIGURATIONS:", len(FPS_VALUES))
print("MOVEMENT MODES:", len(MODES))
print("SCENARIOS:", scenarios)
print("FRAME SPEED CHECKS:", frame_checks)
print("COMPATIBILITY CHECKS:", compatibility_checks)
print("DURATION CHECKS:", duration_checks)
print("AVERAGE SPEED CHECKS:", average_checks)

print("DYNAMIC EMOTION MINIMUM:",
      result["minimum_speed_factor"])

print("DYNAMIC EMOTION MAXIMUM:",
      result["maximum_speed_factor"])

print("DYNAMIC EMOTION AVERAGE:",
      result["resolved_speed_factor"])

print("MAXIMUM FRAME SPEED CHANGE:", maximum_change)
print("INVALID INPUT CHECKS:", invalid_checks)
print("FAILED: 0")

print("TOONFORGE EMOTION WALKING SPEED SUCCESS")
