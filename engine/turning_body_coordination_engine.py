import math

from turning_motion_engine import TurningMotionEngine
from turning_foot_placement_engine import TurningFootPlacementEngine


class TurningBodyCoordinationEngine:

    def __init__(
        self,
        foot_engine,
        lateral_ratio=0.30,
        lowering_ratio=0.06,
        maximum_torso_twist=12.0,
        maximum_pelvis_tilt=3.0,
        personality_torso_strength=1.0,
        emotional_upper_body=None
    ):

        if not isinstance(
            foot_engine,
            TurningFootPlacementEngine
        ):
            raise TypeError("Turning foot engine required")

        if isinstance(personality_torso_strength, bool):
            raise ValueError("Invalid personality torso strength")

        limits = (
            (personality_torso_strength, 0.0, 1.0),
            (lateral_ratio, 0.0, 0.5),
            (lowering_ratio, 0.0, 0.15),
            (maximum_torso_twist, 0.0, 25.0),
            (maximum_pelvis_tilt, 0.0, 8.0)
        )

        for value, lower, upper in limits:

            if (
                not math.isfinite(value)
                or not lower <= value <= upper
            ):
                raise ValueError(
                    "Invalid body coordination parameter"
                )

        self.personality_torso_strength = (
            personality_torso_strength
        )

        self.emotional_upper_body = emotional_upper_body

        self.foot_engine = foot_engine
        self.turn = foot_engine.turn

        self.lateral_ratio = lateral_ratio
        self.lowering_ratio = lowering_ratio
        self.maximum_torso_twist = maximum_torso_twist
        self.maximum_pelvis_tilt = maximum_pelvis_tilt

    def evaluate(self, elapsed):

        data = self.foot_engine.evaluate(elapsed)

        motion = data["motion"]
        feet = data["feet"]

        width = self.foot_engine.stance_width

        direction = (
            1.0 if self.turn.angle > 0
            else -1.0 if self.turn.angle < 0
            else 0.0
        )

        support_weight = 0.0
        translation = (0.0, 0.0, 0.0)

        left_weight = 0.5
        right_weight = 0.5

        pelvis_tilt = 0.0

        if data["state"] == "turning":

            progress = data["segment_progress"]

            support_weight = (
                math.sin(math.pi * progress) ** 2
            )

            support = data["support_side"]

            position = feet[support]["position"]

            center = self.foot_engine.center

            dx = position[0] - center[0]
            dy = position[1] - center[1]

            translation = (
                dx * self.lateral_ratio * support_weight,
                dy * self.lateral_ratio * support_weight,
                -width * self.lowering_ratio
                * support_weight
            )

            transfer = 0.45 * support_weight

            if support == "Left":

                left_weight += transfer
                right_weight -= transfer

                pelvis_tilt = (
                    -self.maximum_pelvis_tilt
                    * support_weight
                )

            else:

                right_weight += transfer
                left_weight -= transfer

                pelvis_tilt = (
                    self.maximum_pelvis_tilt
                    * support_weight
                )

        peak_velocity = (
            abs(self.turn.angle)
            * 1.875
            / self.turn.duration
        )

        velocity_weight = (
            min(
                1.0,
                abs(motion["angular_velocity"])
                / peak_velocity
            )
            if peak_velocity > 0.0
            else 0.0
        )

        torso_twist = (
            direction
            * self.maximum_torso_twist
            * self.personality_torso_strength
            * velocity_weight
        )

        if self.emotional_upper_body is not None:

            emotion = self.emotional_upper_body.evaluate(
                motion["elapsed"]
            )

            torso_twist *= emotion["torso_multiplier"]

            torso_twist = max(
                -25.0,
                min(25.0, torso_twist)
            )

        pelvis_heading = (
            motion["unwrapped_heading_degrees"]
        )

        torso_heading = (
            pelvis_heading + torso_twist
        )

        return {
            "motion": motion,
            "feet": feet,
            "support_side": data["support_side"],
            "support_weight": support_weight,
            "pelvis_translation": translation,
            "pelvis_heading_degrees": pelvis_heading,
            "pelvis_heading_radians":
                math.radians(pelvis_heading),
            "pelvis_tilt_degrees": pelvis_tilt,
            "pelvis_tilt_radians":
                math.radians(pelvis_tilt),
            "torso_heading_degrees": torso_heading,
            "torso_twist_degrees": torso_twist,
            "torso_twist_radians":
                math.radians(torso_twist),
            "left_weight": left_weight,
            "right_weight": right_weight,
            "velocity_weight": velocity_weight,
            "double_support": data["double_support"]
        }

    def statistics(self):

        return {
            "turn_angle": self.turn.angle,
            "duration": self.turn.duration,
            "lateral_ratio": self.lateral_ratio,
            "lowering_ratio": self.lowering_ratio,
            "maximum_torso_twist":
                self.maximum_torso_twist,
            "maximum_pelvis_tilt":
                self.maximum_pelvis_tilt,
            "support_aware_weight_transfer": True,
            "pelvis_rotation_coordination": True,
            "personality_torso_strength":
                self.personality_torso_strength,
            "torso_rotation_overlay": True,
            "smooth_body_transitions": True
        }
