import math


class NaturalWalkingCycleEngine:

    SIDES = ("Left", "Right")

    def __init__(
        self,
        cadence=100.0,
        stance_ratio=0.60
    ):

        if not math.isfinite(cadence):
            raise ValueError("Invalid cadence")

        if not 40.0 <= cadence <= 180.0:
            raise ValueError("Cadence outside supported range")

        if not math.isfinite(stance_ratio):
            raise ValueError("Invalid stance ratio")

        if not 0.50 < stance_ratio < 0.80:
            raise ValueError("Invalid stance ratio")

        self.cadence = float(cadence)
        self.stance_ratio = float(stance_ratio)
        self.swing_ratio = 1.0 - self.stance_ratio

        self.reset()

    def reset(self):

        self.elapsed = 0.0
        self.total_cycles = 0.0

    @property
    def cycle_duration(self):

        return 120.0 / self.cadence

    @property
    def step_duration(self):

        return 60.0 / self.cadence

    @staticmethod
    def smooth(value):

        value = max(0.0, min(1.0, value))

        return (
            value ** 3
            * (10.0 - 15.0 * value + 6.0 * value ** 2)
        )

    def evaluate_leg(self, side, cycles):

        if side not in self.SIDES:
            raise ValueError("Invalid leg side")

        offset = 0.0 if side == "Left" else 0.5

        absolute_phase = cycles + offset

        phase = absolute_phase % 1.0

        cycle_index = math.floor(absolute_phase)

        planted = phase < self.stance_ratio

        if planted:

            progress = phase / self.stance_ratio

            swing_progress = 0.0
            lift = 0.0
            travel = 0.0

            state = "stance"

        else:

            progress = (
                (phase - self.stance_ratio)
                / self.swing_ratio
            )

            swing_progress = progress

            lift = math.sin(
                math.pi * progress
            ) ** 2

            travel = self.smooth(progress)

            state = "swing"

        return {
            "side": side,
            "cycle_index": cycle_index,
            "phase": phase,
            "state": state,
            "planted": planted,
            "progress": progress,
            "swing_progress": swing_progress,
            "lift_weight": lift,
            "travel_weight": travel
        }

    def evaluate(self, time_seconds):

        if (
            not math.isfinite(time_seconds)
            or time_seconds < 0
        ):
            raise ValueError("Invalid walking time")

        cycles = time_seconds / self.cycle_duration

        legs = {
            side: self.evaluate_leg(side, cycles)
            for side in self.SIDES
        }

        planted = [
            side for side, result in legs.items()
            if result["planted"]
        ]

        swinging = [
            side for side, result in legs.items()
            if not result["planted"]
        ]

        return {
            "time": time_seconds,
            "cycles": cycles,
            "phase": cycles % 1.0,
            "cadence": self.cadence,
            "cycle_duration": self.cycle_duration,
            "step_duration": self.step_duration,
            "legs": legs,
            "planted_feet": planted,
            "swinging_feet": swinging,
            "double_support": len(planted) == 2,
            "single_support": len(planted) == 1,
            "arm_swing": math.sin(
                2.0 * math.pi * cycles
            )
        }

    def advance(self, dt):

        if not math.isfinite(dt) or dt <= 0:
            raise ValueError("Invalid time step")

        self.elapsed += dt

        result = self.evaluate(self.elapsed)

        self.total_cycles = result["cycles"]

        return result

    def statistics(self):

        return {
            "cadence": self.cadence,
            "cycle_duration": self.cycle_duration,
            "step_duration": self.step_duration,
            "stance_ratio": self.stance_ratio,
            "swing_ratio": self.swing_ratio,
            "alternating_legs": True,
            "double_support": True,
            "smooth_swing_trajectory": True,
            "blender_independent": True
        }
