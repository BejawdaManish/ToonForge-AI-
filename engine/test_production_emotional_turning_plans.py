import math

from personality_engine import load_all_profiles

from production_movement_coordinator import (
    ProductionMovementCoordinator
)

from emotion_movement_frame_cache import (
    EmotionMovementFrameCache
)

from turning_motion_engine import TurningMotionEngine


profiles = load_all_profiles()

scenarios = 0
plan_checks = 0
frame_checks = 0
legacy_checks = 0
neutral_checks = 0
mutation_checks = 0
isolation_checks = 0
dynamic_plans = 0
endpoint_checks = 0

maximum_error = 0.0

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

    emotional_timeline = [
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

    neutral_timeline = [
        {
            **line,
            "emotion": "neutral"
        }
        for line in emotional_timeline
    ]

    for fps in (24, 30, 60):

        manifest = {
            "total_frames": 6 * fps + 1,
            "fps": fps
        }

        start = fps + 1
        end = 5 * fps + 1

        for timeline in (
            emotional_timeline,
            neutral_timeline
        ):

            neutral = timeline is neutral_timeline

            reference = EmotionMovementFrameCache(
                actors,
                timeline,
                manifest
            )

            for personality in (False, True):

                for emotion in (False, True):

                    instructions = [{
                        "actor_id": "A",
                        "mode": "turn",
                        "start_frame": start,
                        "end_frame": end,
                        "angle": 90,
                        "personality_movement": personality,
                        "emotion_movement": emotion
                    }]

                    coordinator = ProductionMovementCoordinator(
                        actors,
                        manifest,
                        instructions,
                        timeline=timeline
                    )

                    plan = coordinator.emotional_turning_plan(
                        "A", start, end
                    )

                    assert coordinator.emotional_turning_plan(
                        "B", start, end
                    ) is None

                    isolation_checks += 1

                    if not emotion:

                        assert plan is None
                        assert not coordinator.emotion_turning_plans

                        legacy_checks += 1
                        scenarios += 1

                        continue

                    assert plan is not None
                    assert plan["duration"] == 4.0
                    assert plan["personality_movement"] is personality
                    assert plan["emotion_movement"] is True

                    clock = plan["clock"]
                    upper = plan["upper_body"]

                    for frame in range(start, end + 1):

                        expected = reference.evaluate(
                            "A",
                            frame,
                            personality_movement=personality
                        )

                        elapsed = (frame - start) / fps

                        bias = plan["frame_biases"][frame]

                        assert -0.25 <= bias <= 0.25

                        error = abs(
                            bias - expected["turning_bias"]
                        )

                        maximum_error = max(
                            maximum_error,
                            error
                        )

                        assert error <= 1e-10

                        body = upper.evaluate(elapsed)

                        assert math.isclose(
                            body["torso_multiplier"],
                            expected[
                                "emotion_torso_motion_multiplier"
                            ],
                            abs_tol=1e-10
                        )

                        assert math.isclose(
                            body["head_multiplier"],
                            expected[
                                "emotion_head_motion_multiplier"
                            ],
                            abs_tol=1e-10
                        )

                        timing = clock.evaluate(
                            elapsed / 4.0
                        )

                        assert timing["progress_derivative"] > 0.0

                        if neutral:

                            assert abs(
                                bias
                                - expected["personality_turning_bias"]
                            ) <= 1e-10

                            assert body["torso_multiplier"] == 1.0
                            assert body["head_multiplier"] == 1.0

                            neutral_checks += 1

                        frame_checks += 1

                    if neutral:

                        assert clock.constant_bias
                        assert plan["dynamic_frames"] == 0

                    else:

                        assert plan["dynamic_frames"] > 0

                        dynamic_plans += 1

                    for angle in (-180, -90, 90, 180):

                        turn = TurningMotionEngine(
                            start_heading=0.0,
                            target_heading=angle,
                            duration=4.0,
                            direction=(
                                "left" if angle > 0
                                else "right"
                            ),
                            personality_motion=clock
                        )

                        first = turn.evaluate(0.0)
                        final = turn.evaluate(4.0)

                        assert abs(
                            first["rotation_degrees"]
                        ) <= 1e-9

                        assert abs(
                            final["rotation_degrees"] - angle
                        ) <= 1e-9

                        assert final["completed"]

                        endpoint_checks += 2

                    # Verify returned plans cannot corrupt the cache.

                    original_bias = plan["frame_biases"][start]

                    original_torso = plan["frame_profiles"][
                        start
                    ]["torso_multiplier"]

                    original_clock = clock.evaluate(0.5)
                    original_upper = upper.evaluate(2.0)

                    plan["frame_biases"][start] = -999

                    plan["frame_profiles"][start][
                        "torso_multiplier"
                    ] = -999

                    clock.biases[0] = -999
                    upper.duration = -999

                    restored = coordinator.emotional_turning_plan(
                        "A", start, end
                    )

                    assert restored["clock"] is not clock
                    assert restored["upper_body"] is not upper

                    assert restored["frame_biases"][
                        start
                    ] == original_bias

                    assert restored["frame_profiles"][start][
                        "torso_multiplier"
                    ] == original_torso

                    assert restored["clock"].biases[
                        0
                    ] == original_bias

                    assert restored["clock"].evaluate(
                        0.5
                    ) == original_clock

                    assert restored["upper_body"].evaluate(
                        2.0
                    ) == original_upper

                    mutation_checks += 1
                    plan_checks += 1
                    scenarios += 1

    print(character, "PASSED")


assert scenarios == 264
assert plan_checks == 132
assert legacy_checks == 132
assert dynamic_plans == 66

print("=" * 60)
print("PRODUCTION EMOTIONAL TURNING PLAN SUMMARY")
print("=" * 60)

print("CHARACTERS:", len(profiles))
print("FPS CONFIGURATIONS: 3")
print("SCENARIOS:", scenarios)
print("PLAN CHECKS:", plan_checks)
print("FRAME CHECKS:", frame_checks)
print("LEGACY CHECKS:", legacy_checks)
print("NEUTRAL CHECKS:", neutral_checks)
print("MUTATION CHECKS:", mutation_checks)
print("ISOLATION CHECKS:", isolation_checks)
print("DYNAMIC PLANS:", dynamic_plans)
print("ENDPOINT CHECKS:", endpoint_checks)
print("MAXIMUM BIAS ERROR:", maximum_error)
print("FAILED: 0")

print("TOONFORGE PRODUCTION EMOTIONAL TURNING PLAN SUCCESS")
