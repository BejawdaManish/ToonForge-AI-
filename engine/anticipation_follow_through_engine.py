import math

from motion_interpolation_engine import (
    MotionInterpolationEngine
)


class AnticipationFollowThroughEngine:

    PROFILES = {
        "shoulder": (0.08, 0.06, 0.08, 0.75),
        "elbow": (0.06, 0.08, 0.10, 1.00),
        "wrist": (0.04, 0.10, 0.12, 1.25)
    }

    @classmethod
    def refine(
        cls,
        samples,
        fps,
        joint,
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

        lead, lag, gain, limit = cls.PROFILES[joint]

        lead_frames = max(1, round(lead * fps))
        lag_frames = max(1, round(lag * fps))

        limit = math.radians(limit)

        result = [samples[0]]

        for index in range(1, len(samples) - 1):

            current = samples[index]

            future = samples[
                min(len(samples) - 1, index + lead_frames)
            ]

            previous = samples[
                max(0, index - lag_frames)
            ]

            edge_distance = min(
                index,
                len(samples) - 1 - index
            )

            envelope = MotionInterpolationEngine.ease(
                edge_distance / max(1.0, fps * 0.20)
            )

            rotation = []

            for past, present, upcoming in zip(
                previous, current, future
            ):

                incoming = upcoming - present
                outgoing = present - past

                anticipation = (
                    -incoming * gain
                    if abs(incoming) > abs(outgoing)
                    else 0.0
                )

                follow_through = (
                    outgoing * gain
                    if abs(outgoing) > abs(incoming)
                    else 0.0
                )

                correction = (
                    anticipation + follow_through
                ) * strength * envelope

                correction = max(
                    -limit,
                    min(limit, correction)
                )

                rotation.append(
                    present + correction
                )

            result.append(tuple(rotation))

        result.append(samples[-1])

        return result
