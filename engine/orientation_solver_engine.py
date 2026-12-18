import math

from orientation_yaw_stabilization_engine import (
    OrientationYawStabilizationEngine
)


class OrientationSolverEngine:

    HEAD_YAW_LIMIT = 45.0
    HEAD_PITCH_LIMIT = 15.0

    TORSO_YAW_LIMIT = 25.0
    TORSO_PITCH_LIMIT = 5.0

    def __init__(self):

        self.yaw_stabilizer = (
            OrientationYawStabilizationEngine()
        )

    def reset(self):

        self.yaw_stabilizer.reset()

    @staticmethod
    def clamp(value, limit):

        return max(-limit, min(limit, value))

    def evaluate(self, direction, strength=1.0):

        if len(direction) != 3:
            raise ValueError("Expected 3D direction")

        x, y, z = map(float, direction)

        if not all(
            math.isfinite(v)
            for v in (x, y, z, strength)
        ):
            raise ValueError("Invalid orientation input")

        length = math.sqrt(x*x + y*y + z*z)

        if length <= 1e-8:
            raise ValueError("Zero direction")

        strength = max(0.0, min(1.0, strength))

        horizontal = math.hypot(x, y)

        yaw = (
            math.degrees(math.atan2(x, -y))
            if horizontal > 1e-8
            else 0.0
        )

        pitch = math.degrees(
            math.atan2(z, horizontal)
        )

        yaw_state = self.yaw_stabilizer.evaluate(yaw)

        desired_yaw = (
            yaw_state["stabilized_yaw"] * strength
        )

        desired_pitch = pitch * strength

        torso_yaw = self.clamp(
            desired_yaw * 0.35,
            self.TORSO_YAW_LIMIT
        )

        torso_pitch = self.clamp(
            desired_pitch * 0.25,
            self.TORSO_PITCH_LIMIT
        )

        head_yaw = self.clamp(
            desired_yaw - torso_yaw,
            self.HEAD_YAW_LIMIT
        )

        head_pitch = self.clamp(
            desired_pitch - torso_pitch,
            self.HEAD_PITCH_LIMIT
        )

        return {
            "target_yaw": yaw,
            "target_pitch": pitch,

            "stabilized_yaw": yaw_state["stabilized_yaw"],
            "rear_lock": yaw_state["rear_lock"],

            "strength": strength,

            "head_yaw": head_yaw,
            "head_pitch": head_pitch,

            "torso_yaw": torso_yaw,
            "torso_pitch": torso_pitch,

            "head_rotation": (
                math.radians(-head_pitch),
                0.0,
                math.radians(head_yaw)
            ),

            "torso_rotation": (
                math.radians(-torso_pitch),
                0.0,
                math.radians(torso_yaw)
            ),

            "residual_yaw": (
                desired_yaw
                - head_yaw
                - torso_yaw
            ),

            "residual_pitch": (
                desired_pitch
                - head_pitch
                - torso_pitch
            )
        }

    def statistics(self):

        return {
            "head_yaw_limit": self.HEAD_YAW_LIMIT,
            "head_pitch_limit": self.HEAD_PITCH_LIMIT,
            "torso_yaw_limit": self.TORSO_YAW_LIMIT,
            "torso_pitch_limit": self.TORSO_PITCH_LIMIT,
            "distributed_orientation": True,
            "rear_yaw_stabilization": True
        }  