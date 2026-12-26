import math

from turning_motion_engine import TurningMotionEngine
from direction_heading_engine import DirectionHeadingEngine


class TurningFootPlacementEngine:

    SIDES = ("Left", "Right")

    def __init__(
        self,
        turn,
        stance_width=0.48,
        lift_height=0.08,
        maximum_step_angle=45.0,
        center=(0.0, 0.0, 0.0),
        emotional_step_timing=False,
        baseline_bias=0.0
    ):

        if not isinstance(turn, TurningMotionEngine):
            raise TypeError("TurningMotionEngine required")

        for value in (
            stance_width,
            lift_height,
            maximum_step_angle
        ):
            if not math.isfinite(value) or value <= 0:
                raise ValueError("Invalid foot placement parameter")

        if maximum_step_angle > 60.0:
            raise ValueError("Step angle exceeds safe planning limit")

        if type(emotional_step_timing) is not bool:
            raise ValueError("Invalid emotional step timing flag")

        self.emotional_step_timing = emotional_step_timing

        if (
            isinstance(baseline_bias, bool)
            or not math.isfinite(baseline_bias)
            or not -0.25 <= baseline_bias <= 0.25
        ):
            raise ValueError("Invalid baseline turning bias")

        self.baseline_bias = baseline_bias

        self.turn = turn
        self.stance_width = stance_width
        self.lift_height = lift_height
        self.maximum_step_angle = maximum_step_angle

        self.center = DirectionHeadingEngine.validate_vector(
            center
        )

        self.heading = DirectionHeadingEngine(
            turn.start_heading
        )

        self.step_count = (
            max(
                1,
                math.ceil(
                    abs(turn.angle) / maximum_step_angle
                )
            )
            if turn.angle != 0.0 else 0
        )

        self.segments = self.build_segments()

    def foot_position(self, side, heading):

        sign = -1.0 if side == "Left" else 1.0

        local = (
            sign * self.stance_width * 0.5,
            0.0,
            0.0
        )

        offset = self.heading.local_to_world(
            local,
            heading
        )

        return tuple(
            self.center[i] + offset[i]
            for i in range(3)
        )

    def build_segments(self):

        if self.step_count == 0:
            return []

        segments = []

        current = {
            side: {
                "position": self.foot_position(
                    side,
                    self.turn.start_heading
                ),
                "heading": self.turn.start_heading
            }
            for side in self.SIDES
        }

        order = (
            ("Left", "Right")
            if self.turn.angle > 0
            else ("Right", "Left")
        )

        for step in range(self.step_count):

            target_heading = (
                self.turn.start_heading
                + self.turn.angle
                * (step + 1)
                / self.step_count
            )

            for swing_side in order:

                support_side = (
                    "Right"
                    if swing_side == "Left"
                    else "Left"
                )

                target = {
                    "position": self.foot_position(
                        swing_side,
                        target_heading
                    ),
                    "heading": target_heading
                }

                segments.append({
                    "swing_side": swing_side,
                    "support_side": support_side,
                    "start": current[swing_side].copy(),
                    "target": target.copy(),
                    "support": current[support_side].copy()
                })

                current[swing_side] = target.copy()

        return segments

    def standing_feet(self, heading):

        return {
            side: {
                "position": self.foot_position(
                    side,
                    heading
                ),
                "heading_degrees": heading % 360.0,
                "unwrapped_heading_degrees": heading,
                "planted": True,
                "lift_height": 0.0
            }
            for side in self.SIDES
        }

    @staticmethod
    def inverse_progress(progress, bias):

        progress = max(0.0, min(1.0, progress))

        if progress in (0.0, 1.0) or bias == 0.0:
            return progress

        discriminant = (
            (1.0 + bias) ** 2
            - 4.0 * bias * progress
        )

        return (
            2.0 * progress
            / (1.0 + bias + math.sqrt(discriminant))
        )

    def evaluate(self, elapsed):

        motion = self.turn.evaluate(elapsed)

        t = motion["elapsed"]

        if not self.segments or t <= 0.0:

            return {
                "motion": motion,
                "feet": self.standing_feet(
                    self.turn.start_heading
                ),
                "state": "standing",
                "support_side": None,
                "swing_side": None,
                "double_support": True
            }

        if t >= self.turn.duration:

            return {
                "motion": motion,
                "feet": self.standing_feet(
                    self.turn.start_heading
                    + self.turn.angle
                ),
                "state": "standing",
                "support_side": None,
                "swing_side": None,
                "double_support": True
            }

        step_progress = (
            self.inverse_progress(
                motion["adjusted_progress"],
                self.baseline_bias
            )
            if self.emotional_step_timing
            else t / self.turn.duration
        )

        scaled = (
            step_progress * len(self.segments)
        )

        index = min(
            int(scaled),
            len(self.segments) - 1
        )

        progress = scaled - index

        segment = self.segments[index]

        swing = segment["swing_side"]
        support = segment["support_side"]

        weight = TurningMotionEngine.smooth(
            progress
        )

        lift = (
            self.lift_height
            * math.sin(math.pi * progress) ** 2
        )

        start = segment["start"]
        target = segment["target"]

        heading = (
            start["heading"]
            + (
                target["heading"]
                - start["heading"]
            ) * weight
        )

        position = list(
            self.foot_position(swing, heading)
        )

        position[2] += lift

        support_data = segment["support"]

        feet = {
            swing: {
                "position": tuple(position),
                "heading_degrees": heading % 360.0,
                "unwrapped_heading_degrees": heading,
                "planted": progress == 0.0,
                "lift_height": lift
            },
            support: {
                "position": support_data["position"],
                "heading_degrees":
                    support_data["heading"] % 360.0,
                "unwrapped_heading_degrees":
                    support_data["heading"],
                "planted": True,
                "lift_height": 0.0
            }
        }

        return {
            "motion": motion,
            "feet": feet,
            "state": "turning",
            "segment_index": index,
            "segment_progress": progress,
            "support_side": support,
            "swing_side": swing,
            "double_support": progress == 0.0
        }

    def statistics(self):

        return {
            "turn_angle": self.turn.angle,
            "duration": self.turn.duration,
            "stance_width": self.stance_width,
            "lift_height": self.lift_height,
            "step_pairs": self.step_count,
            "foot_placements": len(self.segments),
            "alternating_support": True,
            "stationary_support_targets": True,
            "smooth_swing_interpolation": True,
            "world_space_targets": True
        }
