import math


class EmotionalTurningClock:

    def __init__(self, duration, frame_biases, fps):

        if isinstance(duration, bool) or isinstance(fps, bool):
            raise ValueError("Invalid turning timing")

        self.duration = float(duration)
        self.fps = float(fps)

        if (
            not math.isfinite(self.duration)
            or self.duration <= 0.0
            or not math.isfinite(self.fps)
            or self.fps <= 0.0
        ):
            raise ValueError("Invalid turning timing")

        frames = sorted(frame_biases)

        if len(frames) < 2:
            raise ValueError("Insufficient turning samples")

        if any(type(frame) is not int for frame in frames):
            raise ValueError("Invalid frame number")

        if frames != list(range(frames[0], frames[-1] + 1)):
            raise ValueError("Non-contiguous turning samples")

        expected_duration = (
            (len(frames) - 1) / self.fps
        )

        if abs(expected_duration - self.duration) > 1e-8:
            raise ValueError("Turning timeline duration mismatch")

        self.biases = []

        for frame in frames:

            value = frame_biases[frame]

            if isinstance(value, bool):
                raise ValueError("Invalid turning bias")

            value = float(value)

            if not math.isfinite(value) or not -0.25 <= value <= 0.25:
                raise ValueError("Invalid turning bias")

            self.biases.append(value)

        self.intervals = len(self.biases) - 1
        self.step = 1.0 / self.intervals

        self.constant_bias = (
            min(self.biases) == max(self.biases)
        )

        self.rates = [
            1.0 + bias * (
                1.0 - 2.0 * index / self.intervals
            )
            for index, bias in enumerate(self.biases)
        ]

        self.integrals = [0.0]

        for index in range(self.intervals):

            area = (
                self.rates[index]
                + self.rates[index + 1]
            ) * self.step / 2.0

            self.integrals.append(
                self.integrals[-1] + area
            )

        self.total_integral = self.integrals[-1]

        if self.total_integral <= 0.0:
            raise ValueError("Invalid turning integral")

    def evaluate(self, progress):

        if isinstance(progress, bool):
            raise ValueError("Invalid turning progress")

        x = float(progress)

        if not math.isfinite(x) or not 0.0 <= x <= 1.0:
            raise ValueError("Invalid turning progress")

        if self.constant_bias:

            bias = self.biases[0]

            adjusted = x + bias * x * (1.0 - x)

            derivative = 1.0 + bias * (1.0 - 2.0 * x)

            second_derivative = -2.0 * bias

        else:

            scaled = x * self.intervals

            index = min(
                int(scaled),
                self.intervals - 1
            )

            u = scaled - index

            first = self.rates[index]
            delta = self.rates[index + 1] - first

            weight = 3.0 * u ** 2 - 2.0 * u ** 3

            rate = first + delta * weight

            rate_derivative = (
                delta * 6.0 * u * (1.0 - u)
                / self.step
            )

            partial = self.step * (
                first * u
                + delta * (u ** 3 - 0.5 * u ** 4)
            )

            adjusted = (
                self.integrals[index] + partial
            ) / self.total_integral

            derivative = rate / self.total_integral

            second_derivative = (
                rate_derivative / self.total_integral
            )

        if x == 0.0:
            adjusted = 0.0

        elif x == 1.0:
            adjusted = 1.0

        return {
            "progress": x,
            "adjusted_progress": adjusted,
            "progress_derivative": derivative,
            "progress_second_derivative": second_derivative,
            "emotional_turning_clock": True,
            "constant_bias": self.constant_bias
        }

    def statistics(self):

        return {
            "duration": self.duration,
            "fps": self.fps,
            "bias_samples": len(self.biases),
            "minimum_bias": min(self.biases),
            "maximum_bias": max(self.biases),
            "constant_bias": self.constant_bias,
            "minimum_rate": min(self.rates),
            "maximum_rate": max(self.rates),
            "normalized_integral": self.total_integral,
            "preserve_duration": True,
            "preserve_final_angle": True,
            "deterministic_access": True,
            "blender_independent": True
        }
