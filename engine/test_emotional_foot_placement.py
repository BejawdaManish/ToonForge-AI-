import math

from emotional_turning_clock import EmotionalTurningClock
from turning_motion_engine import TurningMotionEngine
from turning_foot_placement_engine import TurningFootPlacementEngine


FPS_VALUES = (24, 30, 60)
ANGLES = (-180, -135, -90, -45, 45, 90, 135, 180)

duration = 4.0

scenarios = 0
frame_checks = 0
support_checks = 0
boundary_checks = 0
dynamic_checks = 0

max_support_error = 0.0
max_endpoint_error = 0.0


for fps in FPS_VALUES:

    intervals = int(duration * fps)

    for angle in ANGLES:

        for mode in ("positive", "negative", "dynamic"):

            biases = {}

            for index in range(intervals + 1):

                x = index / intervals

                if mode == "positive":
                    bias = 0.25

                elif mode == "negative":
                    bias = -0.25

                else:
                    bias = 0.25 * math.sin(2.0 * math.pi * x)

                biases[index + 1] = bias

            clock = EmotionalTurningClock(
                duration,
                biases,
                fps
            )

            turn = TurningMotionEngine(
                start_heading=0.0,
                target_heading=angle,
                duration=duration,
                direction="left" if angle > 0 else "right",
                personality_motion=clock
            )

            feet = TurningFootPlacementEngine(
                turn,
                emotional_step_timing=True
            )

            legacy = TurningFootPlacementEngine(turn)

            previous = None

            for index in range(intervals * 4 + 1):

                elapsed = (
                    duration * index / (intervals * 4)
                )

                result = feet.evaluate(elapsed)

                original = legacy.evaluate(elapsed)

                if result["feet"] != original["feet"]:
                    dynamic_checks += 1

                for side, foot in result["feet"].items():

                    assert all(
                        math.isfinite(v)
                        for v in foot["position"]
                    )

                    assert -1e-12 <= foot["lift_height"] <= 0.08 + 1e-12

                    if foot["planted"]:
                        assert abs(foot["lift_height"]) < 1e-12

                if result["state"] == "turning":

                    support = result["support_side"]

                    planted = result["feet"][support]

                    assert planted["planted"]
                    assert planted["lift_height"] == 0.0

                    expected = feet.segments[
                        result["segment_index"]
                    ]["support"]

                    error = math.dist(
                        planted["position"],
                        expected["position"]
                    )

                    max_support_error = max(
                        max_support_error,
                        error
                    )

                    assert error < 1e-10

                    assert abs(
                        planted["unwrapped_heading_degrees"]
                        - expected["heading"]
                    ) < 1e-10

                    support_checks += 1

                    if previous is not None:

                        if (
                            previous["state"] == "turning"
                            and previous["segment_index"]
                            == result["segment_index"]
                        ):

                            assert (
                                previous["feet"][support]
                                == planted
                            )

                            support_checks += 1

                previous = result

                frame_checks += 1

            for index in range(1, len(feet.segments)):

                target = index / len(feet.segments)

                low, high = 0.0, 1.0

                for _ in range(60):

                    mid = (low + high) / 2.0

                    if clock.evaluate(mid)["adjusted_progress"] < target:
                        low = mid
                    else:
                        high = mid

                boundary = (low + high) / 2.0

                left = feet.evaluate(
                    (boundary - 1e-8) * duration
                )

                right = feet.evaluate(
                    (boundary + 1e-8) * duration
                )

                for side in feet.SIDES:

                    assert math.dist(
                        left["feet"][side]["position"],
                        right["feet"][side]["position"]
                    ) < 1e-6

                    boundary_checks += 1

            start = feet.evaluate(0.0)
            end = feet.evaluate(duration)

            assert start["double_support"]
            assert end["double_support"]

            for side in feet.SIDES:

                expected = feet.foot_position(side, angle)

                error = math.dist(
                    end["feet"][side]["position"],
                    expected
                )

                max_endpoint_error = max(
                    max_endpoint_error,
                    error
                )

                assert error < 1e-10
                assert end["feet"][side]["planted"]

            scenarios += 1

    print("FPS:", fps, "PASSED")


assert dynamic_checks > 0

print("=" * 60)
print("EMOTIONAL FOOT PLACEMENT SUMMARY")
print("=" * 60)
print("SCENARIOS:", scenarios)
print("FRAME_CHECKS:", frame_checks)
print("SUPPORT_CHECKS:", support_checks)
print("BOUNDARY_CHECKS:", boundary_checks)
print("DYNAMIC_TIMING_CHECKS:", dynamic_checks)
print("MAX_SUPPORT_ERROR:", max_support_error)
print("MAX_ENDPOINT_ERROR:", max_endpoint_error)
print("FAILED: 0")
print("TOONFORGE EMOTIONAL FOOT PLACEMENT SUCCESS")
