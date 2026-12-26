import math
import random

from emotional_gait_clock import EmotionalGaitClock
from walking_transition_engine import WalkingTransitionEngine


FPS_VALUES = (24, 30, 60)

DURATIONS = (2.0, 3.0, 4.0, 6.0)

CONSTANT_SPEEDS = (0.5, 0.75, 1.0, 1.5)

rng = random.Random(42)

constant_checks = 0
dynamic_checks = 0
monotonic_checks = 0
endpoint_checks = 0
random_checks = 0
scenarios = 0

for fps in FPS_VALUES:

    for duration in DURATIONS:

        intervals = int(duration * fps)

        baseline = WalkingTransitionEngine(duration)

        for speed in CONSTANT_SPEEDS:

            samples = {
                frame + 1: speed
                for frame in range(intervals + 1)
            }

            clock = EmotionalGaitClock(
                duration,
                samples,
                fps
            )

            for index in range(intervals * 2 + 1):

                time = index / (fps * 2.0)

                expected = baseline.evaluate(time)

                result = clock.evaluate(time)

                for key in expected:

                    assert result[key] == expected[key]

                    constant_checks += 1

            scenarios += 1

        for direction in (1.0, -1.0):

            samples = {}

            for index in range(intervals + 1):

                progress = index / intervals

                speed = (
                    1.0
                    + direction * 0.35
                    * math.cos(math.pi * progress)
                )

                samples[index + 1] = speed

            clock = EmotionalGaitClock(
                duration,
                samples,
                fps
            )

            expected = {}

            previous = 0.0

            maximum_difference = 0.0

            for index in range(intervals * 2 + 1):

                time = index / (fps * 2.0)

                result = clock.evaluate(time)

                gait = result["gait_time"]

                assert math.isfinite(gait)

                assert (
                    -1e-9 <= gait
                    <= clock.effective_duration + 1e-9
                )

                assert gait >= previous - 1e-9

                monotonic_checks += 1

                assert (
                    result["motion_weight"]
                    == baseline.evaluate(time)["motion_weight"]
                )

                difference = abs(
                    gait - result["original_gait_time"]
                )

                maximum_difference = max(
                    maximum_difference,
                    difference
                )

                expected[time] = result

                previous = gait

                dynamic_checks += 1

            assert maximum_difference > 0.01

            first = clock.evaluate(0.0)
            last = clock.evaluate(duration)

            assert first["gait_time"] == 0.0

            assert (
                last["gait_time"]
                == clock.effective_duration
            )

            assert first["standing"]
            assert last["standing"]

            endpoint_checks += 4

            requests = list(expected)

            rng.shuffle(requests)

            for time in requests:

                assert clock.evaluate(time) == expected[time]

                random_checks += 1

            scenarios += 1

            print(
                "FPS:", fps,
                "DURATION:", duration,
                "DIRECTION:", direction,
                "MAX GAIT DIFFERENCE:",
                round(maximum_difference, 6),
                "PASSED"
            )


invalid_checks = 0

for samples, fps in (
    ({1: 0.75}, 30),
    ({1: 0.75, 3: 0.75}, 30),
    ({1: 0.75, 2: 0.75}, 30),
    ({1: 0.75, 2: 0.75}, 0),
    ({1: 0.75, 2: 0.75}, True)
):

    try:
        EmotionalGaitClock(2.0, samples, fps)
    except ValueError:
        invalid_checks += 1
    else:
        raise AssertionError("Invalid input accepted")


print("=" * 60)
print("EMOTIONAL GAIT CLOCK SUMMARY")
print("=" * 60)

print("FPS CONFIGURATIONS:", len(FPS_VALUES))
print("DURATION CONFIGURATIONS:", len(DURATIONS))
print("SCENARIOS:", scenarios)
print("CONSTANT SPEED COMPATIBILITY CHECKS:", constant_checks)
print("DYNAMIC GAIT CHECKS:", dynamic_checks)
print("MONOTONIC PROGRESSION CHECKS:", monotonic_checks)
print("ENDPOINT CHECKS:", endpoint_checks)
print("RANDOM ACCESS CHECKS:", random_checks)
print("INVALID INPUT CHECKS:", invalid_checks)
print("FAILED: 0")

print("TOONFORGE EMOTIONAL GAIT CLOCK SUCCESS")
