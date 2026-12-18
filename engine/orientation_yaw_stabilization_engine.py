import math


class OrientationYawStabilizationEngine:

    def __init__(
        self,
        enter_angle=160.0,
        exit_angle=145.0
    ):

        if not (
            0 < exit_angle < enter_angle < 180
        ):
            raise ValueError("Invalid hysteresis angles")

        self.enter_angle = enter_angle
        self.exit_angle = exit_angle

        self.reset()

    def reset(self):

        self.previous_yaw = None
        self.locked_side = None

    def evaluate(self, yaw):

        if not math.isfinite(yaw):
            raise ValueError("Invalid yaw")

        yaw = (yaw + 180.0) % 360.0 - 180.0

        magnitude = abs(yaw)

        if self.locked_side is not None:

            if magnitude <= self.exit_angle:

                self.locked_side = None

        elif magnitude >= self.enter_angle:

            reference = (
                self.previous_yaw
                if self.previous_yaw is not None
                and abs(self.previous_yaw) > 1e-6
                else yaw
            )

            self.locked_side = (
                1.0 if reference >= 0 else -1.0
            )

        stabilized = (
            magnitude * self.locked_side
            if self.locked_side is not None
            else yaw
        )

        self.previous_yaw = stabilized

        return {
            "raw_yaw": yaw,
            "stabilized_yaw": stabilized,
            "rear_lock": self.locked_side is not None,
            "locked_side": self.locked_side
        }

    def statistics(self):

        return {
            "enter_angle": self.enter_angle,
            "exit_angle": self.exit_angle,
            "rear_hysteresis": True
        }