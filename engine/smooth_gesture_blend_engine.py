import math

from motion_interpolation_engine import (
    MotionInterpolationEngine
)

from gesture_motion_profile import (
    GestureMotionProfile
)


class SmoothGestureBlendEngine:

    def __init__(
        self,
        max_velocity=4.0,
        max_acceleration=30.0,
        max_jerk=400.0,
        minimum_duration=0.15
    ):

        self.settings = {
            "max_velocity": max_velocity,
            "max_acceleration": max_acceleration,
            "max_jerk": max_jerk,
            "minimum_duration": minimum_duration
        }

        GestureMotionProfile.required_duration(
            0.0,
            **self.settings
        )

    @staticmethod
    def validate_poses(start_pose, end_pose):

        if not start_pose:
            raise ValueError("Empty pose")

        if set(start_pose) != set(end_pose):
            raise ValueError("Controller mismatch")

        for name in start_pose:

            a = start_pose[name]
            b = end_pose[name]

            if len(a) != 3 or len(b) != 3:
                raise ValueError(
                    "Invalid rotation dimensions"
                )

            if not all(
                math.isfinite(v)
                for v in (*a, *b)
            ):
                raise ValueError(
                    "Invalid rotation values"
                )

    def required_duration(
        self,
        start_pose,
        end_pose
    ):

        self.validate_poses(
            start_pose,
            end_pose
        )

        durations = []

        for name in start_pose:

            for a, b in zip(
                start_pose[name],
                end_pose[name]
            ):

                duration = (
                    GestureMotionProfile.required_duration(
                        b - a,
                        **self.settings
                    )
                )

                durations.append(duration)

        return max(durations)

    def blend(
        self,
        outgoing_pose,
        incoming_pose,
        elapsed,
        duration
    ):

        self.validate_poses(
            outgoing_pose,
            incoming_pose
        )

        weight = (
            MotionInterpolationEngine.transition_weight(
                elapsed,
                duration,
                "smootherstep"
            )
        )

        pose = {
            name: tuple(
                a * (1.0 - weight) + b * weight
                for a, b in zip(
                    outgoing_pose[name],
                    incoming_pose[name]
                )
            )
            for name in outgoing_pose
        }

        return {
            "pose": pose,
            "incoming_weight": weight,
            "outgoing_weight": 1.0 - weight,
            "completed": elapsed >= duration
        }
