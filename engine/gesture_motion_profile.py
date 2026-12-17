import math

from motion_interpolation_engine import (
    MotionInterpolationEngine
)


class GestureMotionProfile:

    PEAK_VELOCITY_FACTOR = 1.875
    PEAK_ACCELERATION_FACTOR = 10.0 / math.sqrt(3.0)
    PEAK_JERK_FACTOR = 60.0

    @staticmethod
    def validate_positive(value, name):

        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"Invalid {name}")

    @classmethod
    def required_duration(
        cls,
        displacement,
        max_velocity=4.0,
        max_acceleration=30.0,
        max_jerk=400.0,
        minimum_duration=0.15
    ):

        if not math.isfinite(displacement):
            raise ValueError("Invalid displacement")

        for value, name in (
            (max_velocity, "velocity limit"),
            (max_acceleration, "acceleration limit"),
            (max_jerk, "jerk limit"),
            (minimum_duration, "minimum duration")
        ):
            cls.validate_positive(value, name)

        distance = abs(displacement)

        velocity_time = (
            cls.PEAK_VELOCITY_FACTOR
            * distance / max_velocity
        )

        acceleration_time = math.sqrt(
            cls.PEAK_ACCELERATION_FACTOR
            * distance / max_acceleration
        )

        jerk_time = (
            cls.PEAK_JERK_FACTOR
            * distance / max_jerk
        ) ** (1.0 / 3.0)

        return max(
            minimum_duration,
            velocity_time,
            acceleration_time,
            jerk_time
        )

    @classmethod
    def evaluate(
        cls,
        start,
        end,
        elapsed,
        duration
    ):

        if not all(
            math.isfinite(v)
            for v in (start, end, elapsed)
        ):
            raise ValueError("Invalid motion values")

        cls.validate_positive(
            duration, "duration"
        )

        t = max(
            0.0,
            min(1.0, elapsed / duration)
        )

        distance = end - start

        weight = MotionInterpolationEngine.ease(
            t, "smootherstep"
        )

        position = start + distance * weight

        velocity = (
            distance
            * 30.0 * t**2 * (1.0 - t)**2
            / duration
        )

        acceleration = (
            distance
            * 60.0 * t * (1.0 - t)
            * (1.0 - 2.0 * t)
            / duration**2
        )

        jerk = (
            distance
            * (60.0 - 360.0*t + 360.0*t**2)
            / duration**3
        )

        if elapsed < 0 or elapsed > duration:

            velocity = 0.0
            acceleration = 0.0
            jerk = 0.0

        return {
            "position": position,
            "velocity": velocity,
            "acceleration": acceleration,
            "jerk": jerk,
            "weight": weight
        }

    @classmethod
    def peak_metrics(cls, displacement, duration):

        if not math.isfinite(displacement):
            raise ValueError("Invalid displacement")

        cls.validate_positive(
            duration, "duration"
        )

        distance = abs(displacement)

        return {
            "velocity": (
                cls.PEAK_VELOCITY_FACTOR
                * distance / duration
            ),
            "acceleration": (
                cls.PEAK_ACCELERATION_FACTOR
                * distance / duration**2
            ),
            "jerk": (
                cls.PEAK_JERK_FACTOR
                * distance / duration**3
            )
        }
