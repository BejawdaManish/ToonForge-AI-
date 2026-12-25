import math

from personality_engine import load_all_profiles
from walking_arm_swing_engine import WalkingArmSwingEngine


profiles = load_all_profiles()

passed = 0
scenarios = 0
channel_checks = 0
maximum_error = 0.0

for character_id, profile in profiles.items():

    engine = WalkingArmSwingEngine(character_id)

    assert engine.personality == profile.type

    shoulder_peak = 0.0
    elbow_peak = 0.0
    torso_peak = 0.0

    for intensity in (0.0, 0.25, 0.5, 0.75, 1.0):

        for index in range(360):

            phase = index / 360.0

            walking = {
                "feet": {
                    "Left": {
                        "phase": phase
                    }
                }
            }

            baseline = engine.evaluate(
                walking,
                intensity=1.0
            )

            result = engine.evaluate(
                walking,
                intensity=intensity
            )

            left = result["arms"]["Left"]
            right = result["arms"]["Right"]

            assert abs(
                left["shoulder_pitch_degrees"]
                + right["shoulder_pitch_degrees"]
            ) <= 1e-9

            for side in ("Left", "Right"):

                arm = result["arms"][side]

                for channel in (
                    "shoulder_pitch",
                    "elbow_flexion"
                ):

                    expected = (
                        baseline["arms"][side][
                            channel + "_degrees"
                        ] * intensity
                    )

                    actual = arm[channel + "_degrees"]

                    error = abs(actual - expected)

                    maximum_error = max(
                        maximum_error,
                        error
                    )

                    assert error <= 1e-9

                    assert abs(
                        arm[channel + "_radians"]
                        - math.radians(actual)
                    ) <= 1e-9

                    channel_checks += 2

                assert abs(
                    arm["shoulder_pitch_degrees"]
                ) <= engine.shoulder_amplitude + 1e-9

                assert (
                    0.0
                    <= arm["elbow_flexion_degrees"]
                    <= engine.elbow_amplitude + 1e-9
                )

                shoulder_peak = max(
                    shoulder_peak,
                    abs(arm["shoulder_pitch_degrees"])
                )

                elbow_peak = max(
                    elbow_peak,
                    arm["elbow_flexion_degrees"]
                )

            torso = result["torso_twist_degrees"]

            expected_torso = (
                baseline["torso_twist_degrees"]
                * intensity
            )

            error = abs(torso - expected_torso)

            maximum_error = max(
                maximum_error,
                error
            )

            assert error <= 1e-9

            assert abs(
                result["torso_twist_radians"]
                - math.radians(torso)
            ) <= 1e-9

            assert abs(torso) <= (
                engine.torso_amplitude + 1e-9
            )

            torso_peak = max(
                torso_peak,
                abs(torso)
            )

            channel_checks += 2
            scenarios += 1

    assert abs(
        shoulder_peak - engine.shoulder_amplitude
    ) <= 1e-9

    assert abs(
        elbow_peak - engine.elbow_amplitude
    ) <= 1e-9

    assert abs(
        torso_peak - engine.torso_amplitude
    ) <= 1e-9

    passed += 1

    print(
        character_id,
        profile.type,
        "SHOULDER:", round(shoulder_peak, 4),
        "ELBOW:", round(elbow_peak, 4),
        "TORSO:", round(torso_peak, 4),
        "PASSED"
    )

assert passed == 11

print("=" * 60)
print("UNIVERSAL PERSONALITY ARM SWING SUMMARY")
print("=" * 60)
print("TOTAL CHARACTERS:", len(profiles))
print("SCENARIOS:", scenarios)
print("CHANNEL CHECKS:", channel_checks)
print("MAXIMUM SCALING ERROR:", maximum_error)
print("PASSED:", passed)
print("FAILED: 0")
print("TOONFORGE PERSONALITY ARM SWING SUCCESS")
