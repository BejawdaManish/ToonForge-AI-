import bpy
import math

from mathutils import Vector
from weight_distribution_engine import WeightDistributionEngine
from weight_shift_engine import WeightShiftEngine


class NaturalWeightShiftEngine:

    MAXIMUM_BIAS = 0.5
    MAXIMUM_OFFSET_RATIO = 0.35
    RESPONSE_SPEED = 6.0

    def __init__(self, actor):

        self.actor = actor
        self.root = actor["rig"]["root"]
        self.pelvis = actor["rig"]["pelvis"]

        self.distribution = WeightDistributionEngine(actor)

        self.rest_location = self.pelvis.location.copy()

        self.current_offset = 0.0

    def evaluate(self, bias, dt):

        if not all(math.isfinite(v) for v in (bias, dt)):
            raise ValueError("Invalid weight shift input")

        if dt <= 0:
            raise ValueError("Invalid time step")

        bias = max(
            -self.MAXIMUM_BIAS,
            min(self.MAXIMUM_BIAS, bias)
        )

        target = WeightShiftEngine.from_bias(bias)

        current = self.distribution.evaluate()

        left = Vector(current["left_foot_center"])
        right = Vector(current["right_foot_center"])

        separation = (right - left).length

        if separation <= 1e-6:
            raise RuntimeError("Invalid foot separation")

        maximum_offset = (
            separation * self.MAXIMUM_OFFSET_RATIO
        )

        error = (
            target["right_weight"]
            - current["right_weight"]
        )

        correction = error * separation

        desired_offset = max(
            -maximum_offset,
            min(
                maximum_offset,
                self.current_offset + correction
            )
        )

        if current["contact_count"] != 2:
            desired_offset = self.current_offset

        alpha = 1.0 - math.exp(
            -self.RESPONSE_SPEED * dt
        )

        offset = self.current_offset + (
            desired_offset - self.current_offset
        ) * alpha

        direction = (right - left).normalized()

        return {
            "target_bias": bias,
            "target_left_weight": target["left_weight"],
            "target_right_weight": target["right_weight"],
            "current_left_weight": current["left_weight"],
            "current_right_weight": current["right_weight"],
            "weight_error": error,
            "offset": offset,
            "maximum_offset": maximum_offset,
            "world_direction": tuple(direction),
            "stable": current["stable"],
            "contact_count": current["contact_count"]
        }

    def apply(self, bias, dt):

        result = self.evaluate(bias, dt)

        direction = result["world_direction"]

        world_offset = Vector((
            direction[0] * result["offset"],
            direction[1] * result["offset"],
            0.0
        ))

        parent = self.pelvis.parent

        if parent is not None:

            transform = (
                parent.matrix_world
                @ self.pelvis.matrix_parent_inverse
            )

            local_offset = (
                transform.to_3x3().inverted()
                @ world_offset
            )

        else:

            local_offset = world_offset

        previous_location = self.pelvis.location.copy()

        self.pelvis.location = (
            self.rest_location + local_offset
        )

        bpy.context.view_layer.update()

        try:

            measured = self.distribution.evaluate()

            accepted = (
                measured["stable"]
                and measured["contact_count"] == 2
            )

        except Exception:

            self.pelvis.location = previous_location
            bpy.context.view_layer.update()
            raise

        if accepted:

            self.current_offset = result["offset"]

        else:

            self.pelvis.location = previous_location
            bpy.context.view_layer.update()

            measured = self.distribution.evaluate()

        return {
            **result,
            "offset": self.current_offset,
            "measured_left_weight": measured["left_weight"],
            "measured_right_weight": measured["right_weight"],
            "balance_margin": measured["balance_margin"],
            "accepted": accepted
        }

    def reset(self):

        self.current_offset = 0.0

        self.pelvis.location = self.rest_location.copy()

        bpy.context.view_layer.update()

    def statistics(self):

        return {
            "geometry_based": True,
            "feedback_control": True,
            "smooth_transitions": True,
            "maximum_bias": self.MAXIMUM_BIAS,
            "maximum_offset_ratio": self.MAXIMUM_OFFSET_RATIO,
            "pelvis_translation": True,
            "hip_coordination": False,
            "knee_coordination": False,
            "foot_locking": False
        }
