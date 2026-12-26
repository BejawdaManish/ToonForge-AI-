import random

from personality_engine import load_all_profiles

from production_movement_coordinator import (
    ProductionMovementCoordinator
)

from emotion_movement_frame_cache import (
    EmotionMovementFrameCache
)


profiles = load_all_profiles()

FPS_VALUES = (24, 30, 60)

EMOTIONS = (
    "neutral",
    "happy",
    "sad",
    "angry",
    "confused",
    "surprised",
    "talking"
)

rng = random.Random(42)

scenarios = 0
cache_checks = 0
legacy_checks = 0
isolation_checks = 0
random_checks = 0
missing_timeline_checks = 0

for character in profiles:

    actors = [
        {
            "actor_id": "A",
            "character_id": character,
            "full_body_assembled": True
        },
        {
            "actor_id": "B",
            "character_id": "doctor_01",
            "full_body_assembled": True
        }
    ]

    for fps in FPS_VALUES:

        manifest = {
            "total_frames": 5 * fps + 1,
            "fps": fps
        }

        instruction = {
            "actor_id": "A",
            "mode": "walk",
            "start_frame": 1,
            "end_frame": 5 * fps + 1,
            "speed_factor": 0.75
        }

        for emotion in EMOTIONS:

            timeline = [
                {
                    "speaker": "A",
                    "start": 0.0,
                    "end": 2.0,
                    "text": "The book is on the table.",
                    "emotion": emotion
                },
                {
                    "speaker": "B",
                    "start": 2.0,
                    "end": 4.0,
                    "text": "The book is on the table.",
                    "emotion": "sad"
                }
            ]

            reference = EmotionMovementFrameCache(
                actors,
                timeline,
                manifest
            )

            for personality in (False, True):

                legacy = ProductionMovementCoordinator(
                    actors,
                    manifest,
                    [{
                        **instruction,
                        "personality_movement": personality
                    }]
                )

                assert legacy.emotion_cache is None

                assert not legacy.emotion_enabled

                enabled = ProductionMovementCoordinator(
                    actors,
                    manifest,
                    [{
                        **instruction,
                        "personality_movement": personality,
                        "emotion_movement": True
                    }],
                    timeline=timeline
                )

                assert enabled.emotion_enabled

                assert enabled.emotion_cache is not None

                frames = list(
                    range(1, manifest["total_frames"] + 1)
                )

                rng.shuffle(frames)

                for frame in frames:

                    for aid in ("A", "B"):

                        expected = reference.evaluate(
                            aid,
                            frame,
                            0.75,
                            personality
                        )

                        result = enabled.evaluate_emotion(
                            aid,
                            frame,
                            0.75,
                            personality
                        )

                        assert result == expected

                        assert result["actor_id"] == aid

                        cache_checks += 1

                        isolation_checks += 1

                        assert enabled.evaluate_emotion(
                            aid,
                            frame,
                            0.75,
                            personality
                        ) == result

                        random_checks += 1

                    original = legacy.evaluate(
                        "A",
                        frame
                    )

                    current = enabled.evaluate(
                        "A",
                        frame
                    )

                    for key in (
                        "speed_factor",
                        "duration",
                        "elapsed",
                        "progress",
                        "gait_time",
                        "arm_weight",
                        "torso_weight"
                    ):

                        assert original[key] == current[key]

                        legacy_checks += 1

                scenarios += 1

        try:

            ProductionMovementCoordinator(
                actors,
                manifest,
                [{
                    **instruction,
                    "emotion_movement": True
                }]
            )

        except ValueError:

            missing_timeline_checks += 1

        else:

            raise AssertionError(
                "Missing timeline accepted"
            )

    print("CHARACTER:", character)
    print("RESULT: PASSED")


print("=" * 60)
print("PRODUCTION EMOTION CACHE SUMMARY")
print("=" * 60)

print("TOTAL CHARACTERS:", len(profiles))
print("FPS CONFIGURATIONS:", len(FPS_VALUES))
print("SUPPORTED EMOTIONS:", len(EMOTIONS))
print("SCENARIOS:", scenarios)
print("CACHE CHECKS:", cache_checks)
print("LEGACY CHECKS:", legacy_checks)
print("ACTOR ISOLATION CHECKS:", isolation_checks)
print("RANDOM ACCESS CHECKS:", random_checks)
print("MISSING TIMELINE CHECKS:", missing_timeline_checks)
print("FAILED: 0")

print("TOONFORGE PRODUCTION EMOTION CACHE SUCCESS")
