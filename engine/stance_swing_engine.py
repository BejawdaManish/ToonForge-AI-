import math

from natural_walking_cycle_engine import (
    NaturalWalkingCycleEngine
)


class StanceSwingEngine:

    SIDES = ("Left", "Right")

    def __init__(
        self,
        cadence=100.0,
        stance_ratio=0.60,
        step_length=0.35,
        lift_height=0.12,
        stance_width=0.48
    ):

        settings = (
            step_length,
            lift_height,
            stance_width
        )

        if not all(
            math.isfinite(v) and v > 0
            for v in settings
        ):
            raise ValueError("Invalid walking dimensions")

        self.cycle = NaturalWalkingCycleEngine(
            cadence=cadence,
            stance_ratio=stance_ratio
        )

        self.step_length = float(step_length)
        self.lift_height = float(lift_height)
        self.stance_width = float(stance_width)

        self.stride_length = self.step_length * 2.0

        self.speed = (
            self.stride_length
            / self.cycle.cycle_duration
        )

    def evaluate_foot(self, side, leg):

        if side not in self.SIDES:
            raise ValueError("Invalid foot side")

        sign = -1.0 if side == "Left" else 1.0

        offset = 0.0 if side == "Left" else 0.5

        landing_cycle = (
            leg["cycle_index"] - offset
        )

        landing_position = (
            landing_cycle * self.stride_length
            + self.stride_length
            * self.cycle.stance_ratio * 0.5
        )

        next_position = (
            landing_position + self.stride_length
        )

        if leg["planted"]:

            forward = landing_position
            height = 0.0

        else:

            forward = (
                landing_position
                + self.stride_length
                * leg["travel_weight"]
            )

            height = (
                self.lift_height
                * leg["lift_weight"]
            )

        return {
            "side": side,
            "state": leg["state"],
            "planted": leg["planted"],
            "cycle_index": leg["cycle_index"],
            "phase": leg["phase"],
            "progress": leg["progress"],
            "position": (
                sign * self.stance_width * 0.5,
                -forward,
                height
            ),
            "landing_position": (
                sign * self.stance_width * 0.5,
                -landing_position,
                0.0
            ),
            "next_landing_position": (
                sign * self.stance_width * 0.5,
                -next_position,
                0.0
            ),
            "lift_height": height
        }

    def evaluate(self, time_seconds):

        gait = self.cycle.evaluate(time_seconds)

        feet = {
            side: self.evaluate_foot(
                side,
                gait["legs"][side]
            )
            for side in self.SIDES
        }

        return {
            "time": time_seconds,
            "root_position": (
                0.0,
                -self.speed * time_seconds,
                0.0
            ),
            "speed": self.speed,
            "feet": feet,
            "planted_feet": gait["planted_feet"],
            "swinging_feet": gait["swinging_feet"],
            "double_support": gait["double_support"],
            "single_support": gait["single_support"],
            "arm_swing": gait["arm_swing"]
        }

    def statistics(self):

        return {
            "step_length": self.step_length,
            "stride_length": self.stride_length,
            "lift_height": self.lift_height,
            "stance_width": self.stance_width,
            "speed": self.speed,
            "cadence": self.cycle.cadence,
            "persistent_stance_targets": True,
            "smooth_swing_targets": True,
            "forward_axis": "-Y",
            "blender_independent": True
        }
