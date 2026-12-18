import math

from universal_head_motion_library import (
    evaluate_motion
)


class ListenerHeadAnimationEngine:

    LIMITS = (15.0, 12.0, 12.0)

    def __init__(self, profile):

        self.profile = profile

    @staticmethod
    def clamp(value, limit):

        return max(-limit, min(limit, value))

    def evaluate(self, reaction):

        if (
            not reaction["active"]
            or reaction["role"] != "listener"
            or not self.profile.enabled("head_motion")
        ):

            return {
                "active": False,
                "rotation_degrees": (0.0, 0.0, 0.0),
                "rotation_radians": (0.0, 0.0, 0.0)
            }

        strength = reaction["effective_head_strength"]

        local_time = reaction["local_time"]

        speed = reaction["motion_speed"]

        if not all(
            math.isfinite(v)
            for v in (strength, local_time, speed)
        ):

            raise ValueError("Invalid reaction values")

        if not 0 <= strength <= 1:
            raise ValueError("Invalid head strength")

        if local_time < 0 or speed <= 0:
            raise ValueError("Invalid motion timing")

        rotation = evaluate_motion(
            reaction["head_motion"],
            local_time * speed,
           intensity=min(2.0, strength * 2.0)
        )

        bounded = tuple(
            self.clamp(value, limit)
            for value, limit in zip(
                rotation,
                self.LIMITS
            )
        )

        return {
            "active": True,
            "reaction": reaction["reaction"],
            "motion": reaction["head_motion"],
            "strength": strength,
            "rotation_degrees": bounded,
            "rotation_radians": tuple(
                math.radians(v)
                for v in bounded
            )
        }

    def apply(self, controller, reaction, base_rotation):

        result = self.evaluate(reaction)

        controller.rotation_euler = tuple(
            base + offset
            for base, offset in zip(
                base_rotation,
                result["rotation_radians"]
            )
        )

        return result