import bpy
import math

from posture_compensation_engine import (
    PostureCompensationEngine
)


class TorsoCounterbalanceEngine:

    MAXIMUM_BIAS = 0.5
    MAXIMUM_LEAN = 3.0
    MAXIMUM_TWIST = 1.0
    RESPONSE_SPEED = 5.0

    def __init__(self, actor):

        self.actor = actor
        self.torso = actor["rig"]["torso"]

        self.current_bias = 0.0

    def evaluate(
        self,
        bias,
        dt,
        base_rotation,
        strength=1.0
    ):

        if len(base_rotation) != 3:
            raise ValueError("Invalid base rotation")

        if not all(
            math.isfinite(v)
            for v in (
                bias,
                dt,
                strength,
                *base_rotation
            )
        ):
            raise ValueError("Invalid counterbalance input")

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

        normalized = (
            self.current_bias / self.MAXIMUM_BIAS
        )

        counter_rotation = (
            0.0,
            math.radians(
                -self.MAXIMUM_LEAN * normalized
            ),
            math.radians(
                self.MAXIMUM_TWIST * normalized
            )
        )

        result = PostureCompensationEngine.combine(
            base_rotation,
            counter_rotation,
            strength=strength
        )

        return {
            **result,
            "target_bias": bias,
            "current_bias": self.current_bias,
            "counter_rotation": counter_rotation,
            "strength": strength
        }

    def apply(
        self,
        bias,
        dt,
        base_rotation,
        strength=1.0
    ):

        result = self.evaluate(
            bias,
            dt,
            base_rotation,
            strength
        )

        self.torso.rotation_euler = (
            result["rotation"]
        )

        bpy.context.view_layer.update()

        return result

    def reset(self):

        self.current_bias = 0.0

    def statistics(self):

        return {
            "torso_counterbalance": True,
            "additive_rotation": True,
            "smooth_transitions": True,
            "rotation_limits": True,
            "maximum_lean_degrees": self.MAXIMUM_LEAN,
            "maximum_twist_degrees": self.MAXIMUM_TWIST,
            "response_speed": self.RESPONSE_SPEED
        }
