import math
from bisect import bisect_right

from walking_transition_engine import (
    WalkingTransitionEngine
)


class EmotionalGaitClock:

    def __init__(self, duration, frame_speeds, fps):

        if isinstance(fps, bool):
            raise ValueError("Invalid FPS")

        self.fps = float(fps)

        if not math.isfinite(self.fps) or self.fps <= 0:
            raise ValueError("Invalid FPS")

        self.base = WalkingTransitionEngine(duration)

        self.duration = self.base.duration

        self.transition_duration = (
            self.base.transition_duration
        )

        self.effective_duration = (
            self.duration - self.transition_duration
        )

        frames = sorted(frame_speeds)

        if len(frames) < 2:
            raise ValueError("Insufficient speed samples")

        if any(type(frame) is not int for frame in frames):
            raise ValueError("Invalid frame number")

        if frames != list(range(frames[0], frames[-1] + 1)):
            raise ValueError("Non-contiguous speed samples")

        expected_duration = (
            (len(frames) - 1) / self.fps
        )

        if abs(expected_duration - duration) > 1e-8:
            raise ValueError("Speed timeline duration mismatch")

        self.speeds = []

        for frame in frames:

            value = frame_speeds[frame]

            if isinstance(value, bool):
                raise ValueError("Invalid speed sample")

            value = float(value)

            if not math.isfinite(value) or not 0.5 <= value <= 1.5:
                raise ValueError("Invalid speed sample")

            self.speeds.append(value)

        self.constant_speed = (
            max(self.speeds) == min(self.speeds)
        )

        self.times = [
            index / self.fps
            for index in range(len(frames))
        ]

        self.weights = [
            self.base.evaluate(time)["speed_weight"] * speed
            for time, speed in zip(self.times, self.speeds)
        ]

        self.integrals = [0.0]

        for index in range(1, len(self.times)):

            area = (
                self.weights[index - 1]
                + self.weights[index]
            ) / (2.0 * self.fps)

            self.integrals.append(
                self.integrals[-1] + area
            )

        self.total_integral = self.integrals[-1]

        if self.total_integral <= 0.0:
            raise ValueError("Invalid gait integral")

    def evaluate(self, elapsed):

        state = self.base.evaluate(elapsed)

        time = state["elapsed"]

        if self.constant_speed:

            gait_time = state["gait_time"]

        elif time <= 0.0:

            gait_time = 0.0

        elif time >= self.duration:

            gait_time = self.effective_duration

        else:

            index = min(
                len(self.times) - 2,
                bisect_right(self.times, time) - 1
            )

            dt = time - self.times[index]

            fraction = dt * self.fps

            first = self.weights[index]
            second = self.weights[index + 1]

            current_weight = (
                first + (second - first) * fraction
            )

            partial = (
                first + current_weight
            ) * dt / 2.0

            integral = (
                self.integrals[index] + partial
            )

            gait_time = (
                integral
                / self.total_integral
                * self.effective_duration
            )

        return {
            **state,
            "gait_time": gait_time,
            "original_gait_time": state["gait_time"],
            "emotional_gait_progress":
                gait_time / self.effective_duration,
            "emotional_gait_clock": True,
            "constant_speed": self.constant_speed
        }

    def statistics(self):

        return {
            "duration": self.duration,
            "effective_duration": self.effective_duration,
            "fps": self.fps,
            "speed_samples": len(self.speeds),
            "constant_speed": self.constant_speed,
            "deterministic_access": True,
            "fixed_endpoint_timing": True,
            "blender_independent": True
        }
