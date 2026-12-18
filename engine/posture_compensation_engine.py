import math

from torso_motion_engine import TorsoMotionEngine


class PostureCompensationEngine:

    LIMITS = tuple(
        math.radians(v)
        for v in TorsoMotionEngine.LIMITS
    )

    @classmethod
    def combine(
        cls,
        torso_pose,
        shift_pose,
        strength=1.0
    ):

        if len(torso_pose) != 3 or len(shift_pose) != 3:
            raise ValueError("Invalid rotation length")

        if not all(
            math.isfinite(v)
            for v in (
                *torso_pose,
                *shift_pose,
                strength
            )
        ):
            raise ValueError("Non-finite rotation")

        strength = max(
            0.0,
            min(1.0, strength)
        )

        base = tuple(
            max(-limit, min(limit, value))
            for value, limit in zip(
                torso_pose,
                cls.LIMITS
            )
        )

        offset = tuple(
            value * strength
            for value in shift_pose
        )

        scale = 1.0

        # Preserve the emotional torso pose.
        # Reduce the posture offset if necessary.

        for value, delta, limit in zip(
            base,
            offset,
            cls.LIMITS
        ):

            if delta > 0:

                available = limit - value

                scale = min(
                    scale,
                    available / delta
                )

            elif delta < 0:

                available = -limit - value

                scale = min(
                    scale,
                    available / delta
                )

        scale = max(0.0, min(1.0, scale))

        applied_offset = tuple(
            delta * scale
            for delta in offset
        )

        rotation = tuple(
            max(
                -limit,
                min(limit, value + delta)
            )
            for value, delta, limit in zip(
                base,
                applied_offset,
                cls.LIMITS
            )
        )

        return {
            "rotation": rotation,
            "base_rotation": base,
            "applied_offset": applied_offset,
            "compensation_scale": scale,
            "limited": scale < 1.0 - 1e-9
        }
