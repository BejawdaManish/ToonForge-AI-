import math


class InteractionGestureDirectionEngine:

    @classmethod
    def evaluate(cls, direction, default_side="right"):

        if default_side not in ("left", "right"):
            raise ValueError("Invalid preferred side")

        if len(direction) != 3:
            raise ValueError("Invalid direction")

        x, y, z = map(float, direction)

        if not all(math.isfinite(v) for v in (x, y, z)):
            raise ValueError("Invalid direction values")

        horizontal = math.hypot(x, y)

        if horizontal < 1e-8:

            return {
                "preferred_side": default_side,
                "yaw": 0.0,
                "directional_strength": 0.0,
                "valid": False
            }

        yaw = math.degrees(math.atan2(x, -y))

        lateral = x / horizontal

        preferred_side = default_side

        if abs(lateral) >= 0.15:
            preferred_side = "right" if lateral > 0 else "left"

        return {
            "preferred_side": preferred_side,
            "yaw": yaw,
            "directional_strength": abs(lateral),
            "valid": True
        }
