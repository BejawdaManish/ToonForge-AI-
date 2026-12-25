import math

from personality_engine import load_all_profiles

from personality_turning_motion_engine import (
    PersonalityTurningMotionEngine
)

from turning_motion_engine import TurningMotionEngine


def main():

    profiles = load_all_profiles()

    passed = 0
    checks = 0

    for character_id, profile in profiles.items():

        engine = PersonalityTurningMotionEngine(
            character_id
        )

        for angle in (-180, -90, -45, 45, 90, 180):

            for duration in (2.0, 4.0, 6.0):

                turn = TurningMotionEngine(
                    start_heading=0.0,
                    target_heading=angle,
                    duration=duration,
                    direction="left" if angle > 0 else "right"
                )

                previous = -1.0

                for frame in range(101):

                    progress = frame / 100.0

                    state = engine.evaluate(progress)

                    adjusted = state["adjusted_progress"]

                    assert 0.0 <= adjusted <= 1.0

                    assert adjusted >= previous

                    assert state["progress_derivative"] > 0

                    motion = turn.evaluate(
                        adjusted * duration
                    )

                    if frame == 0:

                        assert motion["rotation_degrees"] == 0.0
                        assert motion["angular_velocity"] == 0.0

                    if frame == 100:

                        assert math.isclose(
                            motion["rotation_degrees"],
                            angle,
                            abs_tol=1e-9
                        )

                        assert motion["angular_velocity"] == 0.0
                        assert motion["completed"]

                    previous = adjusted

                    checks += 1

        for invalid in (-0.1, 1.1, float("nan"),
                        float("inf"), True):

            try:
                engine.evaluate(invalid)

            except ValueError:
                pass

            else:
                raise AssertionError("Invalid progress accepted")

        midpoint = engine.evaluate(0.5)

        print(
            character_id,
            profile.type,
            "MIDPOINT:",
            round(midpoint["adjusted_progress"], 4),
            "PASSED"
        )

        passed += 1

    assert passed == 11

    energetic = PersonalityTurningMotionEngine("athlete_01")
    friendly = PersonalityTurningMotionEngine("student_01")
    calm = PersonalityTurningMotionEngine("doctor_01")

    assert (
        energetic.evaluate(0.5)["adjusted_progress"]
        > friendly.evaluate(0.5)["adjusted_progress"]
        > calm.evaluate(0.5)["adjusted_progress"]
    )

    print("=" * 60)
    print("TOTAL CHARACTERS:", len(profiles))
    print("TURNING SCENARIOS:", len(profiles) * 6 * 3)
    print("FRAME CHECKS:", checks)
    print("PASSED:", passed)
    print("FAILED: 0")
    print("TOONFORGE PERSONALITY TURNING FOUNDATION SUCCESS")


if __name__ == "__main__":
    main()
