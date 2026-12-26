import math

from trajectory_smoothing_engine import (
    TrajectorySmoothingEngine
)


class AdaptiveTrajectorySmoothingEngine(
    TrajectorySmoothingEngine
):

    MAX_CORRECTION = math.radians(3.0)
    MAX_STRENGTH = 0.85
    MIN_STRENGTH = 0.20

    def smooth_track(self, samples):

        samples = [tuple(sample) for sample in samples]

        baseline = super().smooth_track(samples)

        if len(samples) < 3:
            return samples

        result = [samples[0]]

        for index in range(1, len(samples) - 1):

            previous = samples[index - 1]
            current = samples[index]
            following = samples[index + 1]

            acceleration = math.sqrt(
                sum(
                    (c - 2.0 * b + a) ** 2
                    for a, b, c in zip(
                        previous, current, following
                    )
                )
            ) * self.fps ** 2

            activity = acceleration / (
                acceleration + 12.0
            )

            strength = (
                self.MIN_STRENGTH
                + (
                    self.MAX_STRENGTH
                    - self.MIN_STRENGTH
                ) * activity
            )

            edge_distance = min(
                index,
                len(samples) - 1 - index
            )

            edge_weight = min(
                1.0,
                edge_distance / max(1, self.radius)
            )

            edge_weight = (
                edge_weight ** 2
                * (3.0 - 2.0 * edge_weight)
            )

            strength *= edge_weight

            rotation = []

            for original, filtered in zip(
                current, baseline[index]
            ):

                correction = (
                    filtered - original
                ) * strength

                correction = max(
                    -self.MAX_CORRECTION,
                    min(
                        self.MAX_CORRECTION,
                        correction
                    )
                )

                rotation.append(
                    original + correction
                )

            result.append(tuple(rotation))

        result.append(samples[-1])

        return result

    def statistics(self):

        return {
            **super().statistics(),
            "method": "adaptive_gaussian",
            "adaptive_strength": True,
            "preserve_endpoints": True,
            "maximum_correction_degrees": (
                math.degrees(self.MAX_CORRECTION)
            ),
            "minimum_strength": self.MIN_STRENGTH,
            "maximum_strength": self.MAX_STRENGTH
        }
