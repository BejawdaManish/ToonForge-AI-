import math

from personality_engine import load_all_profiles

from smooth_transition_controller import (
    SmoothTransitionController
)

profiles = load_all_profiles()

assert len(profiles) == 11

passed = 0
samples = 0
checks = 0
interruptions = 0

for character_id, profile in sorted(profiles.items()):

    controller = SmoothTransitionController(
        profile
    )

    names = [
        f"Joint_{i}"
        for i in range(6)
    ]

    previous = None
    previous_state = None

    for frame in range(180):

        t = frame / 30

        if frame < 30:
            state = ("idle", "idle")
            amplitude = 0.05

        elif frame < 60:
            state = ("speaker", "talking")
            amplitude = 0.6

        elif frame < 65:
            state = ("listener", "listen_happy")
            amplitude = 0.4

        elif frame < 120:
            state = ("speaker", "angry")
            amplitude = 0.8

        else:
            state = ("idle", "idle")
            amplitude = 0.05

        target = {
            name: (
                amplitude * math.sin(t * 3 + i),
                amplitude * math.cos(t * 2),
                amplitude * 0.2
            )
            for i, name in enumerate(names)
        }

        pose = controller.evaluate(
            state,
            target,
            t
        )

        assert set(pose) == set(target)

        for rotation in pose.values():

            assert len(rotation) == 3

            for value in rotation:

                assert math.isfinite(value)
                assert abs(value) <= 0.8 + 1e-8

                checks += 2

        if (
            previous is not None
            and state != previous_state
        ):

            for name in names:

                for a, b in zip(
                    pose[name],
                    previous[name]
                ):

                    assert abs(a - b) <= 1e-8

                    checks += 1

        previous = pose
        previous_state = state

        samples += 1

    stats = controller.statistics()

    assert stats["transitions"] == 4
    assert stats["interruptions"] >= 1
    assert stats["blended_frames"] > 0
    assert stats["total_frames"] == 180

    interruptions += stats["interruptions"]

    controller.reset()

    assert controller.statistics()["total_frames"] == 0

    passed += 1

    print(
        "CHARACTER:", character_id,
        "STATUS: PASSED"
    )

print("\n" + "=" * 60)
print("SMOOTH TRANSITION CONTROLLER SUMMARY")
print("=" * 60)

print("CHARACTERS:", len(profiles))
print("PASSED:", passed)
print("FAILED:", len(profiles) - passed)
print("SAMPLES:", samples)
print("NUMERICAL_CHECKS:", checks)
print("INTERRUPTIONS:", interruptions)

print("TOONFORGE TRANSITION CONTROLLER SUCCESS")
