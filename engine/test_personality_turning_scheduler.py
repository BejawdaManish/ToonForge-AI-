from personality_engine import load_all_profiles

from production_movement_scheduler import (
    ProductionMovementScheduler
)


def main():

    profiles = load_all_profiles()

    passed = 0
    scenarios = 0
    invalid_checks = 0

    manifest = {
        "fps": 30,
        "total_frames": 180
    }

    for character_id, profile in profiles.items():

        actors = [{
            "actor_id": "A",
            "character_id": character_id,
            "full_body_assembled": True
        }]

        for angle in (-180, -90, -45, 45, 90, 180):

            instruction = {
                "actor_id": "A",
                "mode": "turn",
                "start_frame": 31,
                "end_frame": 151,
                "angle": angle
            }

            legacy = ProductionMovementScheduler(
                actors,
                manifest,
                [instruction]
            )

            enabled = ProductionMovementScheduler(
                actors,
                manifest,
                [{
                    **instruction,
                    "personality_movement": True
                }]
            )

            legacy_segment = next(
                s for s in legacy.schedules["A"]
                if s["mode"] == "turn"
            )

            enabled_segment = next(
                s for s in enabled.schedules["A"]
                if s["mode"] == "turn"
            )

            assert not legacy_segment.get(
                "personality_movement", False
            )

            assert enabled_segment["personality_movement"]

            assert enabled_segment["personality"] == profile.type

            for key in (
                "angle",
                "duration",
                "start_frame",
                "end_frame"
            ):

                assert (
                    legacy_segment[key]
                    == enabled_segment[key]
                )

            assert enabled_segment["angle"] == angle
            assert enabled_segment["duration"] == 4.0

            exported = next(
                s for s in enabled.engine_instructions("A")
                if s["mode"] == "turn"
            )

            assert exported["personality_movement"] is True
            assert exported["angle"] == angle
            assert exported["duration"] == 4.0

            scenarios += 1

        for invalid in ("true", 1, None):

            try:

                ProductionMovementScheduler(
                    actors,
                    manifest,
                    [{
                        "actor_id": "A",
                        "mode": "turn",
                        "start_frame": 31,
                        "end_frame": 151,
                        "angle": 90,
                        "personality_movement": invalid
                    }]
                )

            except ValueError as exc:

                assert "Invalid personality movement flag" in str(exc)

                invalid_checks += 1

            else:

                raise AssertionError(
                    "Invalid personality flag accepted"
                )

        passed += 1

        print(character_id, profile.type, "PASSED")

    assert passed == 11

    print("=" * 60)
    print("TOTAL CHARACTERS:", len(profiles))
    print("TURNING SCENARIOS:", scenarios)
    print("INVALID FLAG CHECKS:", invalid_checks)
    print("PASSED:", passed)
    print("FAILED: 0")
    print("TOONFORGE PERSONALITY TURNING SCHEDULER SUCCESS")


if __name__ == "__main__":
    main()
