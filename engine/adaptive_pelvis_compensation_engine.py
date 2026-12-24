import bpy
import math

from mathutils import Vector


class AdaptivePelvisCompensationEngine:

    def __init__(
        self,
        actor,
        maximum_offset=0.12,
        response_speed=8.0
    ):

        if not all(
            math.isfinite(v) and v > 0
            for v in (
                maximum_offset,
                response_speed
            )
        ):
            raise ValueError("Invalid compensation settings")

        self.actor = actor

        self.root = actor["rig"]["root"]
        self.pelvis = actor["rig"]["pelvis"]

        if self.pelvis.parent != self.root:
            raise RuntimeError("Invalid pelvis hierarchy")

        self.maximum_offset = maximum_offset
        self.response_speed = response_speed

        self.offset = Vector((0.0, 0.0, 0.0))

    def reset(self):

        self.offset = Vector((0.0, 0.0, 0.0))

    def evaluate(
        self,
        balance,
        dt=1.0 / 30.0,
        strength=1.0
    ):

        if not math.isfinite(dt) or dt <= 0:
            raise ValueError("Invalid time step")

        if not math.isfinite(strength):
            raise ValueError("Invalid strength")

        strength = max(0.0, min(1.0, strength))

        correction = balance["correction"]

        if len(correction) != 2:
            raise ValueError("Invalid correction")

        if not all(
            math.isfinite(v) for v in correction
        ):
            raise ValueError("Non-finite correction")

        target = Vector((
            correction[0],
            correction[1],
            0.0
        )) * strength

        if target.length > self.maximum_offset:

            target = (
                target.normalized()
                * self.maximum_offset
            )

        alpha = 1.0 - math.exp(
            -self.response_speed * dt
        )

        self.offset = self.offset.lerp(
            target,
            alpha
        )

        return {
            "state": balance["state"],
            "risk": balance["risk"],
            "target_offset": tuple(target),
            "world_offset": tuple(self.offset),
            "offset_magnitude": self.offset.length,
            "strength": strength
        }

    def apply(
        self,
        balance,
        base_location,
        dt=1.0 / 30.0,
        strength=1.0
    ):

        if len(base_location) != 3:
            raise ValueError("Invalid baseline")

        if not all(
            math.isfinite(v)
            for v in base_location
        ):
            raise ValueError("Non-finite baseline")

        result = self.evaluate(
            balance,
            dt,
            strength
        )

        parent_transform = (
            self.root.matrix_world
            @ self.pelvis.matrix_parent_inverse
        ).to_3x3()

        local_offset = (
            parent_transform.inverted()
            @ self.offset
        )

        self.pelvis.location = (
            Vector(base_location)
            + local_offset
        )

        bpy.context.view_layer.update()

        return {
            **result,
            "local_offset": tuple(local_offset),
            "pelvis_location": tuple(
                self.pelvis.location
            )
        }

    def statistics(self):

        return {
            "maximum_offset": self.maximum_offset,
            "response_speed": self.response_speed,
            "smooth_compensation": True,
            "additive_overlay": True,
            "vertical_compensation": False
        }
