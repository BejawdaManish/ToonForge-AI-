import math


class TurningMotionEngine:

    def __init__(
        self,
        start_heading=0.0,
        target_heading=90.0,
        duration=1.5,
        direction="shortest",
        personality_motion=None
    ):

        values = (
            start_heading,
            target_heading,
            duration
        )

        if not all(math.isfinite(v) for v in values):
            raise ValueError("Non-finite turning parameters")

        if duration <= 0:
            raise ValueError("Invalid turning duration")

        if direction not in (
            "shortest",
            "left",
            "right"
        ):
            raise ValueError("Invalid turning direction")

        self.start_heading = self.normalize(
            start_heading
        )

        self.target_heading = self.normalize(
            target_heading
        )

        self.duration = duration
        self.direction = direction
        self.personality_motion = personality_motion

        self.angle = self.resolve_angle(
            self.start_heading,
            self.target_heading,
            direction
        )

    @staticmethod
    def normalize(angle):

        return angle % 360.0

    @staticmethod
    def resolve_angle(start, target, direction):

        delta = (target - start) % 360.0

        if direction == "left":
            return delta

        if direction == "right":
            return delta - 360.0 if delta else 0.0

        if delta > 180.0:
            delta -= 360.0

        return delta

    @staticmethod
    def smooth(value):

        x = max(0.0, min(1.0, value))

        return x ** 3 * (
            10.0 - 15.0 * x + 6.0 * x ** 2
        )

    @staticmethod
    def smooth_velocity(x):

        return 30.0 * x ** 2 * (1.0 - x) ** 2

    @staticmethod
    def smooth_acceleration(x):

        return (
            60.0 * x
            * (1.0 - x)
            * (1.0 - 2.0 * x)
        )

    def evaluate(self, elapsed):

        if not math.isfinite(elapsed):
            raise ValueError("Invalid turning time")

        t = max(
            0.0,
            min(self.duration, elapsed)
        )

        progress = t / self.duration

        adjusted = progress
        derivative = 1.0
        second_derivative = 0.0

        if self.personality_motion is not None:

            timing = self.personality_motion.evaluate(
                progress
            )

            adjusted = timing["adjusted_progress"]
            derivative = timing["progress_derivative"]
            second_derivative = timing[
                "progress_second_derivative"
            ]

        weight = self.smooth(adjusted)

        rotation = self.angle * weight

        heading = self.start_heading + rotation

        velocity = (
            self.angle
            * self.smooth_velocity(adjusted)
            * derivative
            / self.duration
        )

        acceleration = (
            self.angle
            * (
                self.smooth_acceleration(adjusted)
                * derivative ** 2
                + self.smooth_velocity(adjusted)
                * second_derivative
            )
            / self.duration ** 2
        )

        if self.angle == 0.0:

            state = "stationary"

        elif t <= 0.0:

            state = "standing_before"

        elif t >= self.duration:

            state = "standing_after"

        elif acceleration * self.angle > 1e-9:

            state = "accelerating"

        elif acceleration * self.angle < -1e-9:

            state = "decelerating"

        else:

            state = "peak_velocity"

        yaw = math.radians(heading)

        return {
            "elapsed": t,
            "progress": progress,
            "adjusted_progress": adjusted,
            "state": state,
            "heading_degrees": self.normalize(heading),
            "unwrapped_heading_degrees": heading,
            "heading_radians": yaw,
            "rotation_degrees": rotation,
            "rotation_radians": math.radians(rotation),
            "angular_velocity": velocity,
            "angular_acceleration": acceleration,
            "remaining_degrees": self.angle - rotation,
            "forward": (
                math.sin(yaw),
                -math.cos(yaw),
                0.0
            ),
            "turning": (
                self.angle != 0.0
                and 0.0 < t < self.duration
            ),
            "completed": t >= self.duration
        }

    def statistics(self):

        return {
            "start_heading": self.start_heading,
            "target_heading": self.target_heading,
            "turn_angle": self.angle,
            "duration": self.duration,
            "direction": self.direction,
            "peak_angular_velocity": (
                max(
                    abs(self.evaluate(
                        self.duration * i / 1000
                    )["angular_velocity"])
                    for i in range(1001)
                )
                if self.personality_motion is not None
                else abs(self.angle) * 1.875 / self.duration
            ),
            "smooth_acceleration": True,
            "smooth_deceleration": True,
            "frame_rate_independent": True,
            "quintic_interpolation": True
        }
