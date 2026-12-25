import math

from personality_engine import load_all_profiles
from walking_arm_swing_engine import WalkingArmSwingEngine


profiles = load_all_profiles()

passed = 0
samples = 0
continuity_checks = 0
maximum_error = 0.0
maximum_step = 0.0

for character_id, profile in profiles.items():

    engine = WalkingArmSwingEngine(character_id)

    for intensity in (0.0, 0.25, 0.5, 0.75, 1.0):

        previous = None
        first = None

        for index in range(720):

            phase = index / 720.0

            result = engine.evaluate(
                {
                    "feet": {
                        "Left": {
                            "phase": phase
                        }
                    }
                },
                intensity=intensity
            )

            actual = result["torso_twist_degrees"]

            expected = (
                -engine.torso_amplitude
                * math.cos(2.0 * math.pi * phase)
                * intensity
            )

            error = abs(actual - expected)

            maximum_error = max(
                maximum_error, error
            )

            assert error <= 1e-9

            assert abs(actual) <= (
                engine.torso_amplitude + 1e-9
            )

            assert abs(
                result["torso_twist_radians"]
                - math.radians(actual)
            ) <= 1e-9

            limit = (
                engine.torso_amplitude
                * intensity
                * 2.0 * math.pi / 720.0
            )

            if first is None:
                first = actual

            if previous is not None:

                change = abs(actual - previous)

                maximum_step = max(
                    maximum_step, change
                )

                assert change <= limit + 1e-9

                continuity_checks += 1

            if index == 0:

                assert abs(
                    actual
                    + engine.torso_amplitude * intensity
                ) <= 1e-9

            elif index == 360:

                assert abs(
                    actual
                    - engine.torso_amplitude * intensity
                ) <= 1e-9

            elif index in (180, 540):

                assert abs(actual) <= 1e-9

            previous = actual
            samples += 1

        # Verify continuity across the cycle boundary.

        assert abs(first - previous) <= limit + 1e-9

        continuity_checks += 1

    passed += 1

    print(
        character_id,
        profile.type,
        "TORSO AMPLITUDE:",
        engine.torso_amplitude,
        "PASSED"
    )

assert passed == 11

print("=" * 60)
print("PERSONALITY WALKING TORSO SUMMARY")
print("=" * 60)
print("TOTAL CHARACTERS:", len(profiles))
print("TORSO SAMPLES:", samples)
print("CONTINUITY CHECKS:", continuity_checks)
print("MAXIMUM EXPECTED ERROR:", maximum_error)
print("MAXIMUM SAMPLE CHANGE:", maximum_step)
print("PASSED:", passed)
print("FAILED: 0")
print("TOONFORGE PERSONALITY WALKING TORSO SUCCESS")
