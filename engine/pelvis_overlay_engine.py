import bpy
import math

from mathutils import Vector, Euler
from personality_pelvis_engine import PersonalityPelvisEngine


class PelvisOverlayEngine:

    def __init__(
        self,
        rig,
        actor,
        profile,
        phase_offset=0.0
    ):

        self.rig = rig
        self.root = rig["root"]
        self.pelvis = rig["pelvis"]

        self.engine = PersonalityPelvisEngine(
            rig,
            actor,
            profile,
            phase_offset=phase_offset
        )

        if self.pelvis.parent != self.root:
            raise RuntimeError("Invalid pelvis hierarchy")

        if self.pelvis.rotation_mode != "XYZ":
            raise RuntimeError("Invalid pelvis rotation mode")

    def evaluate(
        self,
        dt,
        base_location,
        base_rotation,
        role="idle",
        emotion="neutral",
        strength=1.0
    ):

        if len(base_location) != 3:
            raise ValueError("Invalid base location")

        if len(base_rotation) != 3:
            raise ValueError("Invalid base rotation")

        if not all(
            math.isfinite(v)
            for v in tuple(base_location)
            + tuple(base_rotation)
        ):
            raise ValueError("Invalid baseline transform")

        result = self.engine.evaluate(
            dt,
            role=role,
            emotion=emotion,
            strength=strength
        )

        # Convert root-relative displacement into
        # pelvis transform coordinates.

        parent_inverse = (
            self.pelvis.matrix_parent_inverse
            .to_3x3()
        )

        location_offset = (
            parent_inverse.inverted()
            @ Vector(result["location_offset"])
        )

        location = (
            Vector(base_location)
            + location_offset
        )

        base = Euler(
            tuple(base_rotation), "XYZ"
        ).to_quaternion()

        offset = Euler(
            result["rotation_offset"], "XYZ"
        ).to_quaternion()

        rotation = (
            base @ offset
        ).to_euler(
            "XYZ",
            Euler(tuple(base_rotation), "XYZ")
        )

        return {
            **result,
            "pelvis_location": tuple(location),
            "pelvis_rotation": tuple(rotation),
            "local_location_offset": tuple(
                location_offset
            )
        }

    def apply(
        self,
        dt,
        base_location,
        base_rotation,
        **kwargs
    ):

        result = self.evaluate(
            dt,
            base_location,
            base_rotation,
            **kwargs
        )

        self.pelvis.location = (
            result["pelvis_location"]
        )

        self.pelvis.rotation_euler = (
            result["pelvis_rotation"]
        )

        bpy.context.view_layer.update()

        return result

    def reset(self):

        self.engine.reset()

    def statistics(self):

        return {
            **self.engine.statistics(),
            "additive_pelvis_animation": True,
            "baseline_preservation": True,
            "quaternion_rotation_blending": True,
            "root_relative_displacement": True
        }