import random

from emotion_movement_frame_cache import (
    EmotionMovementFrameCache
)

from unified_emotion_movement_engine import (
    UnifiedEmotionMovementEngine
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
    }
]

FPS_VALUES = (24, 30, 60)

SPEEDS = (0.5, 0.75, 1.0, 1.5)

CHANNELS = (
    "walking_speed_factor",
    "emotion_walking_multiplier",
    "emotion_arm_swing_multiplier",
    "emotion_torso_motion_multiplier",
    "turning_bias"
)

rng = random.Random(42)

cached_frames = 0
reference_checks = 0
random_access_checks = 0
speed_checks = 0
opt_out_checks = 0
mutation_checks = 0
rebuild_checks = 0

for fps in FPS_VALUES:

    manifest = {
        "fps": fps,
        "total_frames": 9 * fps + 1
    }

    cache = EmotionMovementFrameCache(
        ACTORS,
        TIMELINE,
        manifest
    )

    reference = UnifiedEmotionMovementEngine(
        ACTORS,
        TIMELINE
    )

    expected = {}

    for frame in range(
        1,
        manifest["total_frames"] + 1
    ):

        time = (frame - 1) / fps

        for actor in ACTORS:

            aid = actor["actor_id"]

            expected[(aid, frame)] = (
                reference.evaluate(aid, time)
            )

            result = cache.evaluate(aid, frame)

            for key in CHANNELS:

                assert abs(
                    result[key]
                    - expected[(aid, frame)][key]
                ) <= 1e-9

                reference_checks += 1

            cached_frames += 1

    requests = list(expected)

    rng.shuffle(requests)

    for aid, frame in requests:

        result = cache.evaluate(aid, frame)

        original = expected[(aid, frame)]

        for key in CHANNELS:

            assert result[key] == original[key]

            random_access_checks += 1

        profile = cache.engine.profiles[aid]

        for speed in SPEEDS:

            personalized = cache.evaluate(
                aid,
                frame,
                speed,
                True
            )

            baseline = profile.evaluate(
                "neutral",
                0.0,
                speed
            )

            expected_speed = profile.clamp(
                baseline["walking_speed_factor"]
                * original["emotion_walking_multiplier"],
                0.5,
                1.5
            )

            assert abs(
                personalized["walking_speed_factor"]
                - expected_speed
            ) <= 1e-9

            speed_checks += 1

            emotional_only = cache.evaluate(
                aid,
                frame,
                speed,
                False
            )

            expected_speed = profile.clamp(
                speed
                * original["emotion_walking_multiplier"],
                0.5,
                1.5
            )

            assert abs(
                emotional_only["walking_speed_factor"]
                - expected_speed
            ) <= 1e-9

            assert (
                emotional_only["turning_bias"]
                == original["emotion_turning_bias"]
            )

            opt_out_checks += 2

        result["walking_speed_factor"] = -999

        assert (
            cache.evaluate(aid, frame)["walking_speed_factor"]
            == original["walking_speed_factor"]
        )

        mutation_checks += 1

    cache.build()

    for aid, frame in requests:

        result = cache.evaluate(aid, frame)

        for key in CHANNELS:

            assert result[key] == expected[(aid, frame)][key]

            rebuild_checks += 1

    print("FPS:", fps)
    print("CACHE:", cache.statistics())
    print("RESULT: PASSED")


invalid_checks = 0

for aid, frame in (
    ("unknown", 1),
    ("A", 0),
    ("A", -1),
    ("A", 1.5),
    ("A", True),
    ("A", cache.total_frames + 1)
):

    try:
        cache.evaluate(aid, frame)
    except ValueError:
        invalid_checks += 1
    else:
        raise AssertionError("Invalid frame request accepted")


for speed in (
    -1.0, 0.0, 2.0,
    float("nan"), float("inf"), True
):

    try:
        cache.evaluate("A", 1, speed)
    except ValueError:
        invalid_checks += 1
    else:
        raise AssertionError("Invalid speed accepted")


for flag in ("true", 1, None):

    try:
        cache.evaluate("A", 1, 0.75, flag)
    except ValueError:
        invalid_checks += 1
    else:
        raise AssertionError("Invalid personality flag accepted")


print("=" * 60)
print("EMOTION MOVEMENT FRAME CACHE SUMMARY")
print("=" * 60)

print("ACTORS:", len(ACTORS))
print("FPS CONFIGURATIONS:", len(FPS_VALUES))
print("CACHED ACTOR FRAMES:", cached_frames)
print("REFERENCE CHECKS:", reference_checks)
print("RANDOM ACCESS CHECKS:", random_access_checks)
print("CUSTOM SPEED CHECKS:", speed_checks)
print("PERSONALITY OPT OUT CHECKS:", opt_out_checks)
print("MUTATION PROTECTION CHECKS:", mutation_checks)
print("DETERMINISTIC REBUILD CHECKS:", rebuild_checks)
print("INVALID INPUT CHECKS:", invalid_checks)
print("FAILED: 0")

print("TOONFORGE EMOTION MOVEMENT FRAME CACHE SUCCESS")
