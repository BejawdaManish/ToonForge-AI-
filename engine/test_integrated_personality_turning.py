import math

from personality_engine import load_all_profiles
from personality_turning_motion_engine import (
    PersonalityTurningMotionEngine
)
from turning_motion_engine import TurningMotionEngine


def main():

    profiles = load_all_profiles()

    checks = 0
    passed = 0

    max_velocity_error = 0.0
    max_acceleration_error = 0.0

    for character_id, profile in profiles.items():

        personality = PersonalityTurningMotionEngine(
            character_id
        )

        for angle in (-180, -90, -45, 45, 90, 180):

            for duration in (2.0, 4.0, 6.0):

                turn = TurningMotionEngine(
                    start_heading=0.0,
                    target_heading=angle,
                    duration=duration,
                    direction="left" if angle > 0 else "right",
                    personality_motion=personality
                )

                start = turn.evaluate(0.0)
                end = turn.evaluate(duration)

                assert start["rotation_degrees"] == 0.0

                assert math.isclose(
                    end["rotation_degrees"],
                    angle,
                    abs_tol=1e-9
                )

                for state in (start, end):

                    assert abs(state["angular_velocity"]) < 1e-9
                    assert abs(state["angular_acceleration"]) < 1e-9

                assert end["completed"]

                h = 0.00001

                previous = 0.0

                for frame in range(1, 100):

                    t = duration * frame / 100

                    state = turn.evaluate(t)
                    before = turn.evaluate(t - h)
                    after = turn.evaluate(t + h)

                    velocity = (
                        after["rotation_degrees"]
                        - before["rotation_degrees"]
                    ) / (2 * h)

                    acceleration = (
                        after["angular_velocity"]
                        - before["angular_velocity"]
                    ) / (2 * h)

                    velocity_error = abs(
                        velocity - state["angular_velocity"]
                    )

                    acceleration_error = abs(
                        acceleration - state["angular_acceleration"]
                    )

                    assert velocity_error <= 0.0001
                    assert acceleration_error <= 0.0001

                    progress = state["rotation_degrees"] / angle

                    assert progress >= previous
                    assert 0.0 <= progress <= 1.0

                    previous = progress

                    max_velocity_error = max(
                        max_velocity_error,
                        velocity_error
                    )

                    max_acceleration_error = max(
                        max_acceleration_error,
                        acceleration_error
                    )

                    checks += 1

        passed += 1

        print(character_id, profile.type, "PASSED")

    assert passed == 11

    print("=" * 60)
    print("TOTAL CHARACTERS:", len(profiles))
    print("TURNING SCENARIOS:", len(profiles) * 18)
    print("DERIVATIVE CHECKS:", checks)
    print("MAXIMUM VELOCITY ERROR:", max_velocity_error)
    print("MAXIMUM ACCELERATION ERROR:", max_acceleration_error)
    print("PASSED:", passed)
    print("FAILED: 0")
    print("TOONFORGE INTEGRATED PERSONALITY TURNING SUCCESS")


if __name__ == "__main__":
    main()
