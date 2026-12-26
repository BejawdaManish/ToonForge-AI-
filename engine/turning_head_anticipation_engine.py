import math

from turning_motion_engine import TurningMotionEngine
from turning_body_coordination_engine import TurningBodyCoordinationEngine


class TurningHeadAnticipationEngine:

    def __init__(
        self,
        body_engine,
        anticipation_time=0.25,
        maximum_head_yaw=25.0,
        maximum_head_pitch=2.0,
        personality_strength=1.0
    ):

        if not isinstance(
            body_engine,
            TurningBodyCoordinationEngine
        ):
            raise TypeError("Turning body engine required")

        limits = (
            (personality_strength, 0.0, 1.0),
            (anticipation_time, 0.0, 1.0),
            (maximum_head_yaw, 0.0, 45.0),
            (maximum_head_pitch, 0.0, 10.0)
        )

        for value, lower, upper in limits:

            if (
                not math.isfinite(value)
                or not lower <= value <= upper
            ):
                raise ValueError(
                    "Invalid head anticipation parameter"
                )

        self.personality_strength = personality_strength

        self.body_engine = body_engine
        self.turn = body_engine.turn

        self.anticipation_time = anticipation_time
        self.maximum_head_yaw = maximum_head_yaw
        self.maximum_head_pitch = maximum_head_pitch

    def evaluate(self, elapsed):

        body = self.body_engine.evaluate(elapsed)

        motion = body["motion"]

        t = motion["elapsed"]
        progress = motion["progress"]

        future_time = min(
            self.turn.duration,
            t + self.anticipation_time
        )

        future_body = self.body_engine.evaluate(
            future_time
        )

        torso_heading = body["torso_heading_degrees"]

        future_heading = (
            future_body["torso_heading_degrees"]
        )

        anticipation = (
            future_heading - torso_heading
        )

        direction = (
            1.0 if self.turn.angle > 0
            else -1.0 if self.turn.angle < 0
            else 0.0
        )

        ramp_in = TurningMotionEngine.smooth(
            progress / 0.15
        )

        ramp_out = TurningMotionEngine.smooth(
            (1.0 - progress) / 0.20
        )

        envelope = ramp_in * ramp_out

        forward_lead = max(
            0.0,
            anticipation * direction
        )

        head_yaw = (
            direction
            * min(
                self.maximum_head_yaw,
                forward_lead
            )
            * envelope
        )

        head_pitch = (
            -self.maximum_head_pitch
            * body["velocity_weight"]
            * envelope
        )

        head_yaw *= self.personality_strength
        head_pitch *= self.personality_strength

        if self.body_engine.emotional_upper_body is not None:

            emotion = (
                self.body_engine.emotional_upper_body.evaluate(t)
            )

            multiplier = emotion["head_multiplier"]

            head_yaw *= multiplier
            head_pitch *= multiplier

            head_yaw = max(
                -45.0,
                min(45.0, head_yaw)
            )

            head_pitch = max(
                -10.0,
                min(10.0, head_pitch)
            )

        head_heading = torso_heading + head_yaw

        return {
            "body": body,
            "head_heading_degrees": head_heading,
            "head_heading_radians":
                math.radians(head_heading),
            "head_yaw_degrees": head_yaw,
            "head_yaw_radians":
                math.radians(head_yaw),
            "head_pitch_degrees": head_pitch,
            "head_pitch_radians":
                math.radians(head_pitch),
            "anticipation_weight": envelope,
            "anticipation_time":
                self.anticipation_time,
            "anticipating": abs(head_yaw) > 1e-8,
            "completed": motion["completed"]
        }

    def statistics(self):

        return {
            "turn_angle": self.turn.angle,
            "duration": self.turn.duration,
            "anticipation_time":
                self.anticipation_time,
            "maximum_head_yaw":
                self.maximum_head_yaw,
            "maximum_head_pitch":
                self.maximum_head_pitch,
            "personality_strength":
                self.personality_strength,
            "predictive_head_motion": True,
            "torso_relative_rotation": True,
            "smooth_head_transitions": True,
            "neutral_endpoint_offsets": True
        }
