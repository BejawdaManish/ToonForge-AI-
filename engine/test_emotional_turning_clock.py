import math
import random

from emotional_turning_clock import EmotionalTurningClock

from emotion_turning_motion_engine import (
    EmotionTurningMotionEngine
)

from emotion_movement_profile_engine import (
    EmotionMovementProfile
)

from emotion_movement_transition_engine import (
    EmotionMovementTransitionEngine
)

from turning_motion_engine import TurningMotionEngine


FPS_VALUES = (24, 30, 60)

EMOTIONS = tuple(EmotionMovementProfile.PROFILES)

ANGLES = (-180, -90, -45, 0, 45, 90, 180)

rng = random.Random(42)

scenarios = 0
frame_checks = 0
continuity_checks = 0
derivative_checks = 0
random_checks = 0
constant_checks = 0
invalid_checks = 0

max_endpoint_error = 0.0
max_velocity_jump = 0.0
max_acceleration_jump = 0.0
min_derivative = float("inf")

duration = 4.0

for fps in FPS_VALUES:

    intervals = int(duration * fps)

    for first in EMOTIONS:

        for second in EMOTIONS:

            transition = EmotionMovementTransitionEngine(
                duration=0.4
            )

            transition.reset(first)

            biases = {}

            for frame in range(intervals + 1):

                if frame == fps:
                    transition.set_target(second)

                if frame == 3 * fps:
                    transition.set_target(first)

                state = transition.evaluate(
                    0.0 if frame == 0 else 1.0 / fps
                )

                biases[frame + 1] = state["turning_bias"]

            for personality_bias in (-0.20, 0.0, 0.20):

                combined = {
                    frame: max(
                        -0.25,
                        min(0.25, bias + personality_bias)
                    )
                    for frame, bias in biases.items()
                }

                clock = EmotionalTurningClock(
                    duration,
                    combined,
                    fps
                )

                for angle in ANGLES:

                    turn = TurningMotionEngine(
                        start_heading=0.0,
                        target_heading=angle,
                        duration=duration,
                        direction="left" if angle >= 0 else "right",
                        personality_motion=clock
                    )

                    previous = -1.0
                    reference = {}

                    for index in range(intervals * 2 + 1):

                        x = index / (intervals * 2)

                        timing = clock.evaluate(x)

                        adjusted = timing["adjusted_progress"]

                        derivative = timing[
                            "progress_derivative"
                        ]

                        assert -1e-12 <= adjusted <= 1.0 + 1e-12
                        assert adjusted >= previous - 1e-12
                        assert derivative > 0.0

                        previous = adjusted

                        min_derivative = min(
                            min_derivative,
                            derivative
                        )

                        sample = turn.evaluate(x * duration)

                        assert math.isfinite(
                            sample["angular_velocity"]
                        )

                        assert math.isfinite(
                            sample["angular_acceleration"]
                        )

                        assert (
                            sample["angular_velocity"] * angle
                            >= -1e-9
                        )

                        reference[x] = sample

                        frame_checks += 1

                    start = turn.evaluate(0.0)
                    end = turn.evaluate(duration)

                    error = abs(
                        end["rotation_degrees"] - angle
                    )

                    max_endpoint_error = max(
                        max_endpoint_error,
                        error
                    )

                    assert error < 1e-9
                    assert start["rotation_degrees"] == 0.0
                    assert start["angular_velocity"] == 0.0
                    assert end["angular_velocity"] == 0.0
                    assert start["angular_acceleration"] == 0.0
                    assert end["angular_acceleration"] == 0.0
                    assert end["completed"]

                    for index in range(1, intervals):

                        x = index / intervals
                        epsilon = 1e-9

                        left = turn.evaluate(
                            (x - epsilon) * duration
                        )

                        right = turn.evaluate(
                            (x + epsilon) * duration
                        )

                        velocity_jump = abs(
                            left["angular_velocity"]
                            - right["angular_velocity"]
                        )

                        acceleration_jump = abs(
                            left["angular_acceleration"]
                            - right["angular_acceleration"]
                        )

                        max_velocity_jump = max(
                            max_velocity_jump,
                            velocity_jump
                        )

                        max_acceleration_jump = max(
                            max_acceleration_jump,
                            acceleration_jump
                        )

                        assert velocity_jump < 1e-3
                        assert acceleration_jump < 1e-2

                        continuity_checks += 2

                    for index in range(1, intervals):

                        x = (index + 0.5) / intervals
                        h = 1e-6

                        left = clock.evaluate(x - h)
                        center = clock.evaluate(x)
                        right = clock.evaluate(x + h)

                        numerical_first = (
                            right["adjusted_progress"]
                            - left["adjusted_progress"]
                        ) / (2.0 * h)

                        numerical_second = (
                            right["progress_derivative"]
                            - left["progress_derivative"]
                        ) / (2.0 * h)

                        assert abs(
                            numerical_first
                            - center["progress_derivative"]
                        ) < 1e-5

                        assert abs(
                            numerical_second
                            - center["progress_second_derivative"]
                        ) < 1e-4

                        derivative_checks += 2

                    points = list(reference)
                    rng.shuffle(points)

                    for x in points[:20]:

                        assert (
                            turn.evaluate(x * duration)
                            == reference[x]
                        )

                        random_checks += 1

                    scenarios += 1

    print("FPS:", fps, "PASSED")


for fps in FPS_VALUES:

    intervals = int(duration * fps)

    for emotion in EMOTIONS:

        for strength in (0.0, 0.5, 1.0):

            baseline = EmotionTurningMotionEngine(
                "college_student_01",
                emotion,
                strength,
                False
            )

            clock = EmotionalTurningClock(
                duration,
                {
                    frame: baseline.bias
                    for frame in range(1, intervals + 2)
                },
                fps
            )

            for index in range(101):

                x = index / 100.0

                expected = baseline.evaluate(x)
                result = clock.evaluate(x)

                for key in (
                    "adjusted_progress",
                    "progress_derivative",
                    "progress_second_derivative"
                ):

                    assert result[key] == expected[key]

                    constant_checks += 1


for invalid in (
    -0.26, 0.26, True,
    float("nan"), float("inf")
):

    try:

        EmotionalTurningClock(
            1.0,
            {1: 0.0, 2: invalid},
            1
        )

    except ValueError:
        invalid_checks += 1

    else:
        raise AssertionError("Invalid bias accepted")


print("=" * 60)
print("EMOTIONAL TURNING CLOCK SUMMARY")
print("=" * 60)
print("FPS_CONFIGURATIONS:", len(FPS_VALUES))
print("EMOTIONS:", len(EMOTIONS))
print("SCENARIOS:", scenarios)
print("FRAME_CHECKS:", frame_checks)
print("CONTINUITY_CHECKS:", continuity_checks)
print("DERIVATIVE_CHECKS:", derivative_checks)
print("RANDOM_ACCESS_CHECKS:", random_checks)
print("CONSTANT_COMPATIBILITY_CHECKS:", constant_checks)
print("INVALID_INPUT_CHECKS:", invalid_checks)
print("MIN_PROGRESS_DERIVATIVE:", min_derivative)
print("MAX_ENDPOINT_ERROR:", max_endpoint_error)
print("MAX_VELOCITY_JUMP:", max_velocity_jump)
print("MAX_ACCELERATION_JUMP:", max_acceleration_jump)
print("FAILED: 0")
print("TOONFORGE EMOTIONAL TURNING CLOCK SUCCESS")
