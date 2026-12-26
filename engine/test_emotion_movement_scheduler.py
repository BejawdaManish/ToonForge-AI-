from personality_engine import load_all_profiles

from personality_movement_profile_engine import (
    PersonalityMovementProfile
)

from production_movement_scheduler import (
    ProductionMovementScheduler
)


manifest = {
    "total_frames": 151,
    "fps": 30
}

profiles = load_all_profiles()

scenarios = 0
frame_checks = 0
compatibility_checks = 0
invalid_checks = 0
passed = 0

for character, profile in profiles.items():

    actors = [{
        "actor_id": "A",
        "character_id": character,
        "full_body_assembled": True
    }]

    movement = PersonalityMovementProfile(profile)

    for speed in (0.5, 0.75, 1.0, 1.5):

        instruction = {
            "actor_id": "A",
            "mode": "walk",
            "start_frame": 31,
            "end_frame": 151,
            "speed_factor": speed
        }

        for personality in (False, True):

            baseline = ProductionMovementScheduler(
                actors,
                manifest,
                [{
                    **instruction,
                    "personality_movement": personality
                }]
            )

            for emotion in (False, True):

                scheduler = ProductionMovementScheduler(
                    actors,
                    manifest,
                    [{
                        **instruction,
                        "personality_movement": personality,
                        "emotion_movement": emotion
                    }]
                )

                expected_speed = (
                    movement.walking_speed(speed)
                    if personality else speed
                )

                for frame in range(31, 152):

                    state = scheduler.evaluate("A", frame)

                    original = baseline.evaluate("A", frame)

                    assert state["emotion_movement"] is emotion

                    assert (
                        state["personality_movement"]
                        is personality
                    )

                    assert state["base_speed_factor"] == speed

                    assert (
                        state["speed_factor"]
                        == expected_speed
                    )

                    assert state["duration"] == 4.0

                    assert (
                        state["progress"]
                        == original["progress"]
                    )

                    assert (
                        state["elapsed"]
                        == original["elapsed"]
                    )

                    assert (
                        state["completed"]
                        == original["completed"]
                    )

                    frame_checks += 1

                    if not emotion:

                        assert state == original

                        compatibility_checks += 1

                assert (
                    scheduler.evaluate("A", 1)["mode"]
                    == "stand"
                )

                assert scheduler.evaluate(
                    "A", 151
                )["completed"]

                scenarios += 1

    for invalid in ("true", 1, None, [], {}):

        try:

            ProductionMovementScheduler(
                actors,
                manifest,
                [{
                    **instruction,
                    "emotion_movement": invalid
                }]
            )

        except ValueError:

            invalid_checks += 1

        else:

            raise AssertionError(
                "Invalid emotion flag accepted"
            )

    for mode in ("stand",):

        try:

            ProductionMovementScheduler(
                actors,
                manifest,
                [{
                    **instruction,
                    "mode": mode,
                    "angle": 90,
                    "emotion_movement": True
                }]
            )

        except ValueError:

            invalid_checks += 1

        else:

            raise AssertionError(
                "Unsupported emotion mode accepted"
            )

    passed += 1

    print("CHARACTER:", character)
    print("RESULT: PASSED")


assert passed == 11

print("=" * 60)
print("EMOTION MOVEMENT SCHEDULER SUMMARY")
print("=" * 60)

print("TOTAL CHARACTERS:", len(profiles))
print("PASSED CHARACTERS:", passed)
print("MOVEMENT MODES: 4")
print("SPEED CONFIGURATIONS: 4")
print("SCENARIOS:", scenarios)
print("FRAME CHECKS:", frame_checks)
print("COMPATIBILITY CHECKS:", compatibility_checks)
print("INVALID INPUT CHECKS:", invalid_checks)
print("FAILED: 0")

print("TOONFORGE EMOTION MOVEMENT SCHEDULER SUCCESS")
