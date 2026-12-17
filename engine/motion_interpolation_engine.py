import math


class MotionInterpolationEngine:

    METHODS = (
        "linear",
        "smoothstep",
        "smootherstep",
        "sine",
        "cubic"
    )

    @staticmethod
    def normalize(t):

        if not math.isfinite(t):
            raise ValueError("Invalid interpolation time")

        return max(0.0, min(1.0, t))

    @classmethod
    def ease(cls, t, method="smootherstep"):

        t = cls.normalize(t)

        if method == "linear":
            return t

        if method == "smoothstep":
            return t * t * (3.0 - 2.0 * t)

        if method == "smootherstep":
            return (
                t ** 3
                * (t * (6.0 * t - 15.0) + 10.0)
            )

        if method == "sine":
            return (
                1.0 - math.cos(math.pi * t)
            ) / 2.0

        if method == "cubic":

            if t < 0.5:
                return 4.0 * t ** 3

            return 1.0 - (
                (-2.0 * t + 2.0) ** 3
            ) / 2.0

        raise ValueError(
            f"Unknown interpolation method: {method}"
        )

    @classmethod
    def interpolate(
        cls,
        start,
        end,
        t,
        method="smootherstep"
    ):

        if not all(
            math.isfinite(v)
            for v in (start, end)
        ):
            raise ValueError("Invalid interpolation values")

        weight = cls.ease(t, method)

        return (
            start * (1.0 - weight)
            + end * weight
        )

    @classmethod
    def interpolate_vector(
        cls,
        start,
        end,
        t,
        method="smootherstep"
    ):

        start = tuple(start)
        end = tuple(end)

        if not start or len(start) != len(end):
            raise ValueError("Vector dimension mismatch")

        return tuple(
            cls.interpolate(a, b, t, method)
            for a, b in zip(start, end)
        )

    @classmethod
    def interpolate_pose(
        cls,
        start_pose,
        end_pose,
        t,
        method="smootherstep"
    ):

        if not start_pose:
            raise ValueError("Empty pose")

        if set(start_pose) != set(end_pose):
            raise ValueError("Pose controller mismatch")

        return {
            name: cls.interpolate_vector(
                start_pose[name],
                end_pose[name],
                t,
                method
            )
            for name in start_pose
        }

    @classmethod
    def transition_weight(
        cls,
        elapsed,
        duration,
        method="smootherstep"
    ):

        if not math.isfinite(elapsed):
            raise ValueError("Invalid elapsed time")

        if not math.isfinite(duration) or duration <= 0:
            raise ValueError("Invalid transition duration")

        return cls.ease(
            elapsed / duration,
            method
        )
