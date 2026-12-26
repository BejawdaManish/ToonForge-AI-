from personality_engine import load_all_profiles

from production_movement_scheduler import (
    ProductionMovementScheduler
)


profiles = load_all_profiles()

manifest = {
    "total_frames": 151,
    "fps": 30
}

scenarios = 0
frame_checks = 0
compatibility_checks = 0
serialization_checks = 0
invalid_checks = 0
passed = 0

for character in profiles:

    actors = [{
        "actor_id": "A",
        "character_id": character,
        "full_body_assembled": True
    }]

    for angle in (-180, -90, -45, 45, 90, 180):

        for personality in (False, True):

            instruction = {
                "actor_id": "A",
                "mode": "turn",
                "start_frame": 31,
                "end_frame": 151,
                "angle": angle,
                "personality_movement": personality
            }

            baseline = ProductionMovementScheduler(
                actors,
                manifest,
                [instruction]
            )

            for emotion in (False, True):

                scheduler = ProductionMovementScheduler(
                    actors,
                    manifest,
                    [{
                        **instruction,
                        "emotion_movement": emotion
                    }]
                )

                for frame in range(31, 152):

                    state = scheduler.evaluate("A", frame)
                    original = baseline.evaluate("A", frame)

                    assert state["emotion_movement"] is emotion
                    assert state["personality_movement"] is personality

                    assert state["angle"] == angle
                    assert state["duration"] == 4.0

                    for key in (
                        "progress",
                        "elapsed",
                        "completed",
                        "moving"
                    ):
                        assert state[key] == original[key]

                    if not emotion:

                        assert state == original

                        compatibility_checks += 1

                    frame_checks += 1

                instructions = scheduler.engine_instructions("A")

                turn = next(
                    item for item in instructions
                    if item["mode"] == "turn"
                )

                assert turn["angle"] == angle
                assert turn["duration"] == 4.0

                assert turn.get(
                    "emotion_movement", False
                ) is emotion

                assert turn.get(
                    "personality_movement", False
                ) is personality

                serialization_checks += 1

                assert scheduler.evaluate("A", 1)["mode"] == "stand"

                assert scheduler.evaluate("A", 151)["completed"]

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

    passed += 1

    print(character, "PASSED")


assert passed == 11

print("=" * 60)
print("EMOTIONAL TURNING SCHEDULER SUMMARY")
print("=" * 60)

print("CHARACTERS:", len(profiles))
print("PASSED:", passed)
print("SCENARIOS:", scenarios)
print("FRAME_CHECKS:", frame_checks)
print("COMPATIBILITY_CHECKS:", compatibility_checks)
print("SERIALIZATION_CHECKS:", serialization_checks)
print("INVALID_CHECKS:", invalid_checks)
print("FAILED: 0")

print("TOONFORGE EMOTIONAL TURNING SCHEDULER SUCCESS")
