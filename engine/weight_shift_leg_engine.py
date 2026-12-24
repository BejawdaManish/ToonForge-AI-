import math

from lower_body_standing_engine import (
    LowerBodyStandingEngine
)

from personality_standing_engine import (
    resolve_standing_profile
)


class WeightShiftLegEngine:

    MAXIMUM_BIAS = 0.5
    RESPONSE_SPEED = 5.0

    def __init__(self, actor):

        self.actor = actor
        self.leg_rig = actor["leg_rig"]

        profile = resolve_standing_profile(
            actor["character_id"]
        )

        self.personality = profile["personality"]

        self.standing = LowerBodyStandingEngine(
            self.leg_rig,
            self.personality
        )

        self.current_bias = 0.0

    def evaluate(self, bias, dt, strength=0.65):

        if not all(
            math.isfinite(v)
            for v in (bias, dt, strength)
        ):
            raise ValueError("Invalid leg shift input")

        if dt <= 0:
            raise ValueError("Invalid time step")

        bias = max(
            -self.MAXIMUM_BIAS,
            min(self.MAXIMUM_BIAS, bias)
        )

        strength = max(0.0, min(1.0, strength))

        alpha = 1.0 - math.exp(
            -self.RESPONSE_SPEED * dt
        )

        self.current_bias += (
            bias - self.current_bias
        ) * alpha

        base = self.standing.evaluate(
            strength=strength,
            direction=0.0
        )

        poses = {}

        for side in ("Left", "Right"):

            sign = -1.0 if side == "Left" else 1.0

            load = (
                0.5 + sign * self.current_bias * 0.5
            )

            base_knee = base["legs"][side]["knee"]

            knee = base_knee * (
                1.0 - sign * self.current_bias * 0.5
            )

            knee = max(0.0, min(15.0, knee))

            hip = -knee * 0.5
            ankle = -(hip + knee)

            poses[side] = {
                "hip": hip,
                "knee": knee,
                "ankle": ankle,
                "target_weight": load
            }

        return {
            "personality": self.personality,
            "target_bias": bias,
            "current_bias": self.current_bias,
            "legs": poses
        }

    def apply(self, bias, dt, strength=0.65):

        result = self.evaluate(
            bias,
            dt,
            strength
        )

        for side, pose in result["legs"].items():

            self.leg_rig.apply_pose(
                side,
                hip=pose["hip"],
                knee=pose["knee"],
                ankle=pose["ankle"]
            )

        return result

    def reset(self):

        self.current_bias = 0.0
        self.standing.reset()

    def statistics(self):

        return {
            "personality": self.personality,
            "hip_coordination": True,
            "knee_coordination": True,
            "ankle_compensation": True,
            "smooth_transitions": True,
            "maximum_bias": self.MAXIMUM_BIAS,
            "foot_locking": False
        }
