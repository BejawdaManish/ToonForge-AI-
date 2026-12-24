import math

from stance_swing_engine import StanceSwingEngine

from personality_standing_engine import (
    resolve_standing_profile
)


class AdaptiveStrideEngine:

    PROFILES = {
        "friendly":     (100.0, 0.30, 0.10),
        "energetic":    (120.0, 0.36, 0.13),
        "confident":    (100.0, 0.34, 0.10),
        "intelligent":  (95.0,  0.28, 0.09),
        "calm":         (80.0,  0.25, 0.08),
        "strict":       (95.0,  0.29, 0.09),
        "adventurous":  (110.0, 0.35, 0.12)
    }

    def __init__(
        self,
        character_id,
        left_leg_length,
        right_leg_length,
        stance_width,
        speed_factor=1.0
    ):

        dimensions = (
            left_leg_length,
            right_leg_length,
            stance_width,
            speed_factor
        )

        if not all(
            math.isfinite(v) and v > 0
            for v in dimensions
        ):
            raise ValueError("Invalid stride dimensions")

        if not 0.5 <= speed_factor <= 1.5:
            raise ValueError("Invalid speed factor")

        self.character_id = character_id

        profile = resolve_standing_profile(
            character_id
        )

        self.personality = profile["personality"]

        self.leg_length = min(
            left_leg_length,
            right_leg_length
        )

        cadence, stride_ratio, lift_ratio = (
            self.PROFILES[self.personality]
        )

        self.cadence = max(
            40.0,
            min(180.0, cadence * speed_factor)
        )

        self.step_length = min(
            self.leg_length * 0.42,
            self.leg_length
            * stride_ratio
            * math.sqrt(speed_factor)
        )

        self.lift_height = min(
            self.leg_length * 0.18,
            self.leg_length
            * lift_ratio
            * math.sqrt(speed_factor)
        )

        self.stance_width = float(stance_width)

        self.engine = StanceSwingEngine(
            cadence=self.cadence,
            stance_ratio=0.60,
            step_length=self.step_length,
            lift_height=self.lift_height,
            stance_width=self.stance_width
        )

    @classmethod
    def from_actor(cls, actor, speed_factor=1.0):

        controllers = actor["leg_rig"].controllers

        lengths = {}

        for side in ("Left", "Right"):

            hip = controllers[
                f"{side}_Hip_Controller"
            ].matrix_world.translation

            knee = controllers[
                f"{side}_Knee_Controller"
            ].matrix_world.translation

            ankle = controllers[
                f"{side}_Ankle_Controller"
            ].matrix_world.translation

            lengths[side] = (
                (knee - hip).length
                + (ankle - knee).length
            )

        left = controllers[
            "Left_Ankle_Controller"
        ].matrix_world.translation

        right = controllers[
            "Right_Ankle_Controller"
        ].matrix_world.translation

        width = math.hypot(
            right.x - left.x,
            right.y - left.y
        )

        return cls(
            character_id=actor["character_id"],
            left_leg_length=lengths["Left"],
            right_leg_length=lengths["Right"],
            stance_width=width,
            speed_factor=speed_factor
        )

    def evaluate(self, time_seconds):

        result = self.engine.evaluate(time_seconds)

        result.update({
            "character_id": self.character_id,
            "personality": self.personality,
            "leg_length": self.leg_length,
            "cadence": self.cadence,
            "step_length": self.step_length,
            "stride_length": self.step_length * 2.0,
            "lift_height": self.lift_height,
            "stance_width": self.stance_width
        })

        return result

    def statistics(self):

        return {
            **self.engine.statistics(),
            "character_id": self.character_id,
            "personality": self.personality,
            "leg_length": self.leg_length,
            "adaptive_stride": True,
            "adaptive_foot_clearance": True,
            "personality_cadence": True,
            "geometry_based_dimensions": True
        }
