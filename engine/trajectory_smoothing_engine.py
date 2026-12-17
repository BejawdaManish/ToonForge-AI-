import math


class TrajectorySmoothingEngine:

    def __init__(
        self,
        fps=30,
        motion_speed=1.0,
        smoothing_seconds=0.10
    ):

        for value in (
            fps,
            motion_speed,
            smoothing_seconds
        ):

            if not math.isfinite(value) or value <= 0:
                raise ValueError("Invalid smoothing configuration")

        self.fps = fps
        self.motion_speed = motion_speed

        self.sigma = max(
            0.5,
            fps * smoothing_seconds / motion_speed
        )

        self.radius = math.ceil(3 * self.sigma)

        weights = [
            math.exp(
                -0.5 * (offset / self.sigma) ** 2
            )
            for offset in range(
                -self.radius,
                self.radius + 1
            )
        ]

        total = sum(weights)

        self.kernel = [
            weight / total
            for weight in weights
        ]

    @staticmethod
    def reflect_index(index, length):

        if length == 1:
            return 0

        period = 2 * (length - 1)

        index %= period

        if index >= length:
            index = period - index

        return index

    def smooth_track(self, samples):

        samples = [
            tuple(sample)
            for sample in samples
        ]

        if not samples:
            raise ValueError("Empty trajectory")

        dimensions = len(samples[0])

        if dimensions != 3:
            raise ValueError("Invalid rotation dimensions")

        for sample in samples:

            if len(sample) != dimensions:
                raise ValueError("Channel mismatch")

            if not all(
                math.isfinite(v) for v in sample
            ):
                raise ValueError("Invalid trajectory value")

        result = []

        for frame in range(len(samples)):

            rotation = []

            for axis in range(dimensions):

                value = 0.0

                for offset, weight in zip(
                    range(
                        -self.radius,
                        self.radius + 1
                    ),
                    self.kernel
                ):

                    index = self.reflect_index(
                        frame + offset,
                        len(samples)
                    )

                    value += (
                        samples[index][axis] * weight
                    )

                rotation.append(value)

            result.append(tuple(rotation))

        return result

    def smooth_tracks(self, tracks):

        if not tracks:
            raise ValueError("Empty animation tracks")

        lengths = {
            len(samples)
            for samples in tracks.values()
        }

        if len(lengths) != 1:
            raise ValueError("Track length mismatch")

        return {
            name: self.smooth_track(samples)
            for name, samples in tracks.items()
        }

    def statistics(self):

        return {
            "fps": self.fps,
            "motion_speed": self.motion_speed,
            "sigma_frames": self.sigma,
            "radius": self.radius,
            "kernel_size": len(self.kernel)
        }
