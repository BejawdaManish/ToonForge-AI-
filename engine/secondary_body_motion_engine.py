import math

from motion_interpolation_engine import (
    MotionInterpolationEngine
)


class SecondaryBodyMotionEngine:

    PROFILES = {
        "shoulder": (0.025, 0.10, 1.0),
        "elbow": (0.045, 0.15, 1.5),
        "wrist": (0.070, 0.20, 2.0)
    }

    PERSONALITY = {
        "energetic": 1.15,
        "confident": 0.95,
        "friendly": 1.0,
        "intelligent": 0.85,
        "calm": 0.75,
        "strict": 0.70,
        "adventurous": 1.10
    }

    @classmethod
    def refine(
        cls,
        samples,
        fps,
        joint,
        personality="friendly",
        strength=1.0
    ):

        if joint not in cls.PROFILES:
            raise ValueError("Unsupported joint")

        if not math.isfinite(fps) or fps <= 0:
            raise ValueError("Invalid FPS")

        if not math.isfinite(strength):
            raise ValueError("Invalid strength")

        strength = max(0.0, min(1.0, strength))

        samples = [
            tuple(float(v) for v in sample)
            for sample in samples
        ]

        if not samples:
            raise ValueError("Empty trajectory")

        for sample in samples:

            if len(sample) != 3:
                raise ValueError("Invalid rotation dimensions")

            if not all(math.isfinite(v) for v in sample):
                raise ValueError("Invalid rotation")

        if len(samples) < 3 or strength == 0.0:
            return samples

        delay, weight, limit = cls.PROFILES[joint]

        factor = cls.PERSONALITY.get(
            personality, 1.0
        )

        delay_frames = delay * fps * factor

        weight *= strength * factor

        limit = math.radians(limit)

        result = [samples[0]]

        for index in range(1, len(samples) - 1):

            position = max(
                0.0, index - delay_frames
            )

            lower = int(position)

            upper = min(
                lower + 1, len(samples) - 1
            )

            delayed = (
                MotionInterpolationEngine.interpolate_vector(
                    samples[lower],
                    samples[upper],
                    position - lower,
                    "linear"
                )
            )

            edge_distance = min(
                index,
                len(samples) - 1 - index
            )

            envelope = (
                MotionInterpolationEngine.ease(
                    edge_distance / max(1.0, fps * 0.15)
                )
            )

            rotation = []

            for current, previous in zip(
                samples[index], delayed
            ):

                correction = (
                    (previous - current)
                    * weight
                    * envelope
                )

                correction = max(
                    -limit,
                    min(limit, correction)
                )

                rotation.append(
                    current + correction
                )

            result.append(tuple(rotation))

        result.append(samples[-1])

        return result
