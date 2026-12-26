import math


class AdaptiveMouthTransitionEngine:

    PROFILE_VERSION = 1

    CLOSED_SHAPES = {"X", "A"}

    ROUNDED_SHAPES = {"E", "F"}

    VALID_SHAPES = set("XABCDEFGH")

    @staticmethod
    def smoothstep(value):

        value = max(0.0, min(1.0, value))

        return value * value * (3.0 - 2.0 * value)

    @classmethod
    def transition_duration(
        cls,
        first_shape,
        second_shape,
        first_duration,
        second_duration,
        enabled=True
    ):

        if (
            first_shape not in cls.VALID_SHAPES
            or second_shape not in cls.VALID_SHAPES
        ):
            raise ValueError("Unknown mouth shape")

        if not all(
            math.isfinite(v) and v > 0
            for v in (first_duration, second_duration)
        ):
            raise ValueError("Invalid cue duration")

        if not enabled or first_shape == second_shape:
            return 0.0

        if (
            first_shape in cls.CLOSED_SHAPES
            or second_shape in cls.CLOSED_SHAPES
        ):

            target = 0.025

        elif (
            first_shape in cls.ROUNDED_SHAPES
            or second_shape in cls.ROUNDED_SHAPES
        ):

            target = 0.045

        else:

            target = 0.060

        return min(
            target,
            first_duration * 0.25,
            second_duration * 0.25
        )

    @classmethod
    def evaluate(
        cls,
        first_pose,
        second_pose,
        progress,
        enabled=True
    ):

        if len(first_pose) != 2 or len(second_pose) != 2:
            raise ValueError("Invalid mouth pose")

        if not all(
            math.isfinite(v) and v > 0
            for v in (*first_pose, *second_pose)
        ):
            raise ValueError("Invalid mouth dimensions")

        if not math.isfinite(progress):
            raise ValueError("Invalid transition progress")

        progress = max(0.0, min(1.0, progress))

        if not enabled:
            return tuple(first_pose)

        if progress == 0.0:
            return tuple(first_pose)

        if progress == 1.0:
            return tuple(second_pose)

        weight = cls.smoothstep(progress)

        return tuple(
            first + (second - first) * weight
            for first, second in zip(
                first_pose,
                second_pose
            )
        )
