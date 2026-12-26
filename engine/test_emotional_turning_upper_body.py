import math
import random

from emotional_turning_upper_body_engine import (
    EmotionalTurningUpperBodyEngine
)


Engine = EmotionalTurningUpperBodyEngine

emotions = tuple(Engine.HEAD_MULTIPLIERS)

scenarios = 0
checks = 0
continuity_checks = 0
random_checks = 0

maximum_boundary_error = 0.0

rng = random.Random(42)

for fps in (24, 30, 60):

    duration = 4.0
    intervals = int(duration * fps)

    for first in emotions:

        for second in emotions:

            for strength in (0.0, 0.5, 1.0):

                a = Engine.profile(first, strength)
                b = Engine.profile(second, strength)

                profiles = {}

                for frame in range(intervals + 1):

                    x = frame / intervals

                    u = max(
                        0.0,
                        min(1.0, (x - 0.25) / 0.5)
                    )

                    weight = (
                        u ** 3
                        * (10.0 - 15.0 * u + 6.0 * u ** 2)
                    )

                    profiles[frame + 1] = {
                        key: a[key] + (
                            b[key] - a[key]
                        ) * weight

                        for key in a
                    }

                engine = Engine(
                    duration,
                    profiles,
                    fps
                )

                for index in range(intervals * 2 + 1):

                    t = duration * index / (intervals * 2)

                    result = engine.evaluate(t)

                    for key in a:

                        value = result[key]

                        assert math.isfinite(value)

                        assert (
                            min(a[key], b[key]) - 1e-12
                            <= value
                            <= max(a[key], b[key]) + 1e-12
                        )

                        if strength == 0.0:

                            assert value == 1.0

                        if first == second:

                            assert value == a[key]

                        checks += 1

                for frame in range(1, intervals):

                    t = frame / fps

                    left = engine.evaluate(t - 1e-7)
                    right = engine.evaluate(t + 1e-7)

                    for key in a:

                        error = abs(
                            left[key] - right[key]
                        )

                        maximum_boundary_error = max(
                            maximum_boundary_error,
                            error
                        )

                        assert error < 1e-6

                        continuity_checks += 1

                for key in a:

                    assert abs(
                        engine.evaluate(0.0)[key] - a[key]
                    ) < 1e-12

                    assert abs(
                        engine.evaluate(duration)[key] - b[key]
                    ) < 1e-12

                times = [
                    rng.uniform(0.0, duration)
                    for _ in range(20)
                ]

                expected = {
                    t: engine.evaluate(t)
                    for t in times
                }

                rng.shuffle(times)

                for t in times:

                    assert engine.evaluate(t) == expected[t]

                    random_checks += 1

                scenarios += 1

    print("FPS:", fps, "PASSED")


for emotion in ("neutral", "talking"):

    assert Engine.profile(emotion) == {
        "torso_multiplier": 1.0,
        "head_multiplier": 1.0
    }


print("=" * 60)
print("EMOTIONAL TURNING UPPER BODY SUMMARY")
print("=" * 60)

print("SCENARIOS:", scenarios)
print("MULTIPLIER_CHECKS:", checks)
print("CONTINUITY_CHECKS:", continuity_checks)
print("RANDOM_ACCESS_CHECKS:", random_checks)
print("MAXIMUM_BOUNDARY_ERROR:", maximum_boundary_error)
print("FAILED: 0")

print("TOONFORGE EMOTIONAL TURNING UPPER BODY SUCCESS")
