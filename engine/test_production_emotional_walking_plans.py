import math

from personality_engine import load_all_profiles

from production_movement_coordinator import (
    ProductionMovementCoordinator
)

from emotion_walking_speed_engine import (
    EmotionWalkingSpeedEngine
)

from emotion_movement_frame_cache import (
    EmotionMovementFrameCache
)


profiles = load_all_profiles()

FPS_VALUES = (24, 30, 60)

SPEEDS = (0.5, 0.75, 1.0, 1.5)

scenarios = 0
plan_checks = 0
frame_checks = 0
legacy_checks = 0
duration_checks = 0
mutation_checks = 0
dynamic_plans = 0
maximum_speed_error = 0.0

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

    timeline = [
        {
            "speaker": "A",
            "start": 0.0,
            "end": 2.0,
            "text": "The book is on the table.",
            "emotion": "happy"
        },
        {
            "speaker": "A",
            "start": 2.0,
            "end": 4.0,
            "text": "The book is on the table.",
            "emotion": "sad"
        },
        {
            "speaker": "B",
            "start": 4.0,
            "end": 5.0,
            "text": "The book is on the table.",
            "emotion": "angry"
        }
    ]

    for fps in FPS_VALUES:

        manifest = {
            "total_frames": 6 * fps + 1,
            "fps": fps
        }

        start = fps + 1
        end = 5 * fps + 1

        reference_cache = EmotionMovementFrameCache(
            actors,
            timeline,
            manifest
        )

        reference = EmotionWalkingSpeedEngine(
            reference_cache
        )

        for speed in SPEEDS:

            for personality in (False, True):

                for emotion in (False, True):

                    instructions = [
                        {
                            "actor_id": "A",
                            "mode": "walk",
                            "start_frame": start,
                            "end_frame": end,
                            "speed_factor": speed,
                            "personality_movement": personality,
                            "emotion_movement": emotion
                        }
                    ]

                    coordinator = ProductionMovementCoordinator(
                        actors,
                        manifest,
                        instructions,
                        timeline=timeline
                    )

                    plan = coordinator.emotional_walking_plan(
                        "A", start, end
                    )

                    if not emotion:

                        assert plan is None

                        assert not coordinator.emotion_walking_plans

                        assert coordinator.emotion_speed_engine is None

                        legacy_checks += 1

                    else:

                        expected = reference.resolve(
                            "A",
                            start,
                            end,
                            base_speed=speed,
                            personality_movement=personality,
                            emotion_movement=True
                        )

                        assert plan == expected

                        assert len(
                            coordinator.emotion_walking_plans
                        ) == 1

                        assert plan["duration"] == 4.0

                        duration_checks += 1

                        assert 0.5 <= plan[
                            "resolved_speed_factor"
                        ] <= 1.5

                        assert plan["base_speed_factor"] == speed

                        assert plan["personality_movement"] is personality

                        for frame in range(start, end + 1):

                            actual = plan["frame_speeds"][frame]

                            target = expected["frame_speeds"][frame]

                            error = abs(actual - target)

                            maximum_speed_error = max(
                                maximum_speed_error,
                                error
                            )

                            assert error <= 1e-10

                            assert 0.5 <= actual <= 1.5

                            frame_checks += 1

                        if (
                            plan["maximum_speed_factor"]
                            > plan["minimum_speed_factor"]
                        ):

                            dynamic_plans += 1

                        plan["frame_speeds"][start] = -999

                        restored = coordinator.emotional_walking_plan(
                            "A", start, end
                        )

                        assert restored == expected

                        mutation_checks += 1

                        plan_checks += 1

                    assert coordinator.emotional_walking_plan(
                        "B", start, end
                    ) is None

                    scenarios += 1

    print("CHARACTER:", character)
    print("RESULT: PASSED")


assert scenarios == 528
assert plan_checks == 264
assert legacy_checks == 264
assert dynamic_plans > 0

print("=" * 60)
print("PRODUCTION EMOTIONAL WALKING PLAN SUMMARY")
print("=" * 60)

print("TOTAL CHARACTERS:", len(profiles))
print("FPS CONFIGURATIONS:", len(FPS_VALUES))
print("SPEED CONFIGURATIONS:", len(SPEEDS))
print("SCENARIOS:", scenarios)
print("PLAN CHECKS:", plan_checks)
print("FRAME CHECKS:", frame_checks)
print("LEGACY CHECKS:", legacy_checks)
print("DURATION CHECKS:", duration_checks)
print("MUTATION CHECKS:", mutation_checks)
print("DYNAMIC PLANS:", dynamic_plans)
print("MAXIMUM SPEED ERROR:", maximum_speed_error)
print("FAILED: 0")

print("TOONFORGE PRODUCTION EMOTIONAL WALKING PLAN SUCCESS")
