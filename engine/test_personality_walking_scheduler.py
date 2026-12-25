import math

from personality_engine import load_all_profiles
from personality_movement_profile_engine import (
    PersonalityMovementProfile
)
from production_movement_scheduler import (
    ProductionMovementScheduler
)


def main():

    profiles = load_all_profiles()

    manifest = {
        "total_frames": 151,
        "fps": 30
    }

    passed = 0
    checks = 0

    for character_id, profile in profiles.items():

        actors = [{
            "actor_id": "A",
            "character_id": character_id,
            "full_body_assembled": True
        }]

        engine = PersonalityMovementProfile(profile)

        for base_speed in (0.5, 0.75, 1.0, 1.5):

            instruction = {
                "actor_id": "A",
                "mode": "walk",
                "start_frame": 31,
                "end_frame": 151,
                "speed_factor": base_speed
            }

            legacy = ProductionMovementScheduler(
                actors,
                manifest,
                [instruction]
            )

            legacy_state = legacy.evaluate("A", 60)

            assert legacy_state["speed_factor"] == base_speed

            enabled = ProductionMovementScheduler(
                actors,
                manifest,
                [{
                    **instruction,
                    "personality_movement": True
                }]
            )

            state = enabled.evaluate("A", 60)

            expected = engine.walking_speed(base_speed)

            assert math.isclose(
                state["speed_factor"],
                expected,
                abs_tol=1e-10
            )

            assert state["base_speed_factor"] == base_speed
            assert state["personality"] == profile.type
            assert state["duration"] == 4.0
            assert state["start_frame"] == 31
            assert state["end_frame"] == 151

            assert state["elapsed"] == legacy_state["elapsed"]
            assert state["progress"] == legacy_state["progress"]

            assert enabled.evaluate("A", 1)["mode"] == "stand"
            assert enabled.evaluate("A", 151)["completed"]

            exported = enabled.engine_instructions("A")

            assert exported[-1]["speed_factor"] == expected

            checks += 1

        for invalid in ("true", 1, None):

            try:
                ProductionMovementScheduler(
                    actors,
                    manifest,
                    [{
                        **instruction,
                        "personality_movement": invalid
                    }]
                )
            except ValueError:
                pass
            else:
                raise AssertionError("Invalid flag accepted")

        passed += 1

        print(
            character_id,
            profile.type,
            "BASE: 0.75",
            "EFFECTIVE:", engine.walking_speed(0.75),
            "PASSED"
        )

    assert passed == 11

    print("=" * 60)
    print("TOTAL CHARACTERS:", len(profiles))
    print("SPEED SCENARIOS:", checks)
    print("PASSED:", passed)
    print("FAILED: 0")
    print("TOONFORGE PERSONALITY WALKING SCHEDULER SUCCESS")


if __name__ == "__main__":
    main()
