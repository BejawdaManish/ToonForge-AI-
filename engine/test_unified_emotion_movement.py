from unified_emotion_movement_engine import (
    UnifiedEmotionMovementEngine
)

from personality_emotion_movement_engine import (
    PersonalityEmotionMovementEngine
)


ACTORS = [
    {
        "actor_id": "A",
        "character_id": "athlete_01"
    },
    {
        "actor_id": "B",
        "character_id": "doctor_01"
    },
    {
        "actor_id": "C",
        "character_id": "teacher_01"
    }
]

TIMELINE = [
    {
        "speaker": "A",
        "start": 1.0,
        "end": 3.0,
        "text": "The book is on the table.",
        "emotion": "happy"
    },
    {
        "speaker": "B",
        "start": 2.0,
        "end": 4.0,
        "text": "The book is on the table.",
        "emotion": "sad"
    },
    {
        "speaker": "C",
        "start": 5.0,
        "end": 7.0,
        "text": "The book is on the table.",
        "emotion": "angry"
    },
    {
        "speaker": "A",
        "start": 8.0,
        "end": 10.0,
        "text": "The book is on the table.",
        "emotion": "confused"
    }
]

FPS_VALUES = (24, 30, 60)

CHANNELS = (
    "walking_speed_factor",
    "emotion_walking_multiplier",
    "emotion_arm_swing_multiplier",
    "emotion_torso_motion_multiplier",
    "turning_bias"
)

frame_checks = 0
continuity_checks = 0
isolation_checks = 0
neutral_checks = 0
reset_checks = 0
protection_checks = 0

for fps in FPS_VALUES:

    engine = UnifiedEmotionMovementEngine(
        ACTORS,
        TIMELINE
    )

    isolated = {
        actor["actor_id"]:
            UnifiedEmotionMovementEngine(
                ACTORS,
                TIMELINE
            )
        for actor in ACTORS
    }

    previous = {}
    samples = {}

    for frame in range(12 * fps + 1):

        time = frame / fps

        for actor in ACTORS:

            aid = actor["actor_id"]

            result = engine.evaluate(
                aid,
                time
            )

            independent = isolated[aid].evaluate(
                aid,
                time
            )

            assert result == independent

            isolation_checks += 1

            assert 0.5 <= result["walking_speed_factor"] <= 1.5
            assert -0.25 <= result["turning_bias"] <= 0.25

            if aid in previous:

                for key in CHANNELS:

                    change = abs(
                        result[key]
                        - previous[aid][key]
                    )

                    assert change <= 0.10

                    continuity_checks += 1

            if time == 0.0 or time >= 10.5:

                baseline = engine.profiles[aid].evaluate(
                    "neutral",
                    0.0
                )

                assert (
                    result["walking_speed_factor"]
                    == baseline["walking_speed_factor"]
                )

                assert (
                    result["turning_bias"]
                    == baseline["turning_bias"]
                )

                neutral_checks += 2

            for key in (
                "preserve_segment_duration",
                "preserve_turn_angle",
                "preserve_foot_contact",
                "preserve_dialogue_animation"
            ):

                assert result[key] is True

                protection_checks += 1

            if time in (2.5, 5.5, 8.5):

                samples[(aid, time)] = result

            previous[aid] = result

            frame_checks += 1

    for aid, time, emotion in (
        ("A", 2.5, "happy"),
        ("B", 2.5, "sad"),
        ("C", 5.5, "angry"),
        ("A", 8.5, "confused")
    ):

        result = samples[(aid, time)]

        expected = engine.profiles[aid].evaluate(
            emotion
        )

        assert result["role"] == "speaker"
        assert result["emotion"] == emotion
        assert result["transition_completed"]

        for key in CHANNELS:

            assert abs(
                result[key] - expected[key]
            ) <= 1e-9

    engine.reset()

    fresh = UnifiedEmotionMovementEngine(
        ACTORS,
        TIMELINE
    )

    for actor in ACTORS:

        aid = actor["actor_id"]

        assert (
            engine.evaluate(aid, 0.0)
            == fresh.evaluate(aid, 0.0)
        )

        reset_checks += 1

    print("FPS:", fps)
    print("RESULT: PASSED")


print("=" * 60)
print("UNIFIED EMOTION MOVEMENT SUMMARY")
print("=" * 60)

print("ACTORS:", len(ACTORS))
print("FPS CONFIGURATIONS:", len(FPS_VALUES))
print("ACTOR FRAME CHECKS:", frame_checks)
print("CONTINUITY CHECKS:", continuity_checks)
print("ACTOR ISOLATION CHECKS:", isolation_checks)
print("NEUTRAL COMPATIBILITY CHECKS:", neutral_checks)
print("PROTECTION CHECKS:", protection_checks)
print("RESET CHECKS:", reset_checks)
print("FAILED: 0")

print("TOONFORGE UNIFIED EMOTION MOVEMENT SUCCESS")
