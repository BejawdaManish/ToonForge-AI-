import math


class WalkingTransitionEngine:

    def __init__(
        self,
        duration,
        transition_duration=1.0
    ):

        if not math.isfinite(duration) or duration <= 0:
            raise ValueError("Invalid walking duration")

        if (
            not math.isfinite(transition_duration)
            or transition_duration <= 0
        ):
            raise ValueError("Invalid transition duration")

        self.duration = duration

        self.transition_duration = min(
            transition_duration,
            duration * 0.5
        )

    @staticmethod
    def smooth(value):

        x = max(0.0, min(1.0, value))

        return x ** 3 * (
            10.0 - 15.0 * x + 6.0 * x ** 2
        )

    @staticmethod
    def integral(value):

        x = max(0.0, min(1.0, value))

        return (
            2.5 * x ** 4
            - 3.0 * x ** 5
            + x ** 6
        )

    def evaluate(self, elapsed):

        if not math.isfinite(elapsed):
            raise ValueError("Invalid elapsed time")

        t = max(
            0.0,
            min(self.duration, elapsed)
        )

        ramp = self.transition_duration

        stop_start = self.duration - ramp

        if t <= 0.0:

            state = "standing_before"
            weight = 0.0
            gait_time = 0.0

        elif t < ramp:

            state = "accelerating"

            progress = t / ramp

            weight = self.smooth(progress)

            gait_time = (
                ramp * self.integral(progress)
            )

        elif t < stop_start:

            state = "walking"

            weight = 1.0

            gait_time = t - ramp * 0.5

        elif t < self.duration:

            state = "decelerating"

            progress = (
                (t - stop_start) / ramp
            )

            weight = 1.0 - self.smooth(progress)

            gait_time = (
                stop_start
                - ramp * 0.5
                + ramp * (
                    progress
                    - self.integral(progress)
                )
            )

        else:

            state = "standing_after"
            weight = 0.0

            gait_time = self.duration - ramp

        return {
            "state": state,
            "elapsed": t,
            "gait_time": gait_time,
            "speed_weight": weight,
            "motion_weight": weight,
            "arm_weight": weight,
            "pelvis_weight": weight,
            "standing": weight == 0.0
        }

    def statistics(self):

        return {
            "duration": self.duration,
            "transition_duration":
                self.transition_duration,
            "effective_gait_duration":
                self.duration - self.transition_duration,
            "smooth_acceleration": True,
            "smooth_deceleration": True,
            "integrated_gait_time": True,
            "quintic_interpolation": True
        }
