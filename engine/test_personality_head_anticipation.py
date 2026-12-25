import math

from personality_engine import load_all_profiles
from turning_motion_engine import TurningMotionEngine
from turning_foot_placement_engine import TurningFootPlacementEngine
from turning_body_coordination_engine import TurningBodyCoordinationEngine
from turning_head_anticipation_engine import TurningHeadAnticipationEngine
from personality_turning_motion_engine import PersonalityTurningMotionEngine


HEAD_STRENGTHS = {
    "energetic": 0.95,
    "confident": 0.80,
    "friendly": 0.85,
    "intelligent": 0.75,
    "calm": 0.65,
    "strict": 0.85,
    "adventurous": 0.90
}


def main():

    profiles = load_all_profiles()

    passed = 0
    checks = 0
    maximum_error = 0.0

    for character_id, profile in profiles.items():

        strength = (
            HEAD_STRENGTHS[profile.type]
            * profile.head_motion_intensity
        )

        if not profile.enabled("head_motion"):

            strength = 0.0

        for angle in (-180, -90, -45, 45, 90, 180):

            motion = TurningMotionEngine(
                start_heading=0.0,
                target_heading=angle,
                duration=4.0,
                direction="left" if angle > 0 else "right",
                personality_motion=PersonalityTurningMotionEngine(
                    character_id
                )
            )

            feet = TurningFootPlacementEngine(
                motion,
                stance_width=0.5,
                lift_height=0.08,
                maximum_step_angle=45.0
            )

            body = TurningBodyCoordinationEngine(feet)

            legacy = TurningHeadAnticipationEngine(body)

            enabled = TurningHeadAnticipationEngine(
                body,
                personality_strength=strength
            )

            disabled = TurningHeadAnticipationEngine(
                body,
                personality_strength=0.0
            )

            for frame in range(121):

                elapsed = frame / 30.0

                before = legacy.evaluate(elapsed)
                after = enabled.evaluate(elapsed)
                off = disabled.evaluate(elapsed)

                for key in (
                    "head_yaw_degrees",
                    "head_pitch_degrees"
                ):

                    expected = before[key] * strength

                    error = abs(after[key] - expected)

                    assert error <= 1e-9

                    assert off[key] == 0.0

                    maximum_error = max(
                        maximum_error,
                        error
                    )

                    checks += 1

                assert abs(
                    after["head_yaw_degrees"]
                ) <= 25.0

                assert abs(
                    after["head_pitch_degrees"]
                ) <= 2.0

                assert after["body"] == before["body"]

                if frame in (0, 120):

                    assert abs(
                        after["head_yaw_degrees"]
                    ) <= 1e-9

                    assert abs(
                        after["head_pitch_degrees"]
                    ) <= 1e-9

        passed += 1

        print(
            character_id,
            profile.type,
            "HEAD STRENGTH:",
            round(strength, 4),
            "PASSED"
        )

    assert passed == 11

    print("=" * 60)
    print("TOTAL CHARACTERS:", len(profiles))
    print("TURNING SCENARIOS:", len(profiles) * 6)
    print("HEAD CHANNEL CHECKS:", checks)
    print("MAXIMUM SCALING ERROR:", maximum_error)
    print("PASSED:", passed)
    print("FAILED: 0")
    print("TOONFORGE PERSONALITY HEAD ANTICIPATION SUCCESS")


if __name__ == "__main__":
    main()
