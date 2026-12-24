import bpy
import math

from mathutils import Vector, Euler

from personality_idle_engine import PersonalityIdleEngine
from idle_calibration_engine import IdleCalibrationEngine


class IdleOverlayEngine:

    def __init__(self, rig, actor, profile):

        self.rig = rig
        self.actor = actor

        self.torso = rig["torso"]
        self.pelvis = rig["pelvis"]

        self.shoulders = {}

        for side in ("Left", "Right"):

            matches = [
                obj
                for obj in rig["arms"].values()
                if side.lower() in obj.name.lower()
            ]

            if len(matches) != 1:
                raise RuntimeError(
                    f"Invalid shoulder controller: {side}"
                )

            self.shoulders[side] = matches[0]

        if self.torso.parent != self.pelvis:
            raise RuntimeError("Invalid torso hierarchy")

        for obj in (
            self.torso,
            *self.shoulders.values()
        ):

            if obj.rotation_mode != "XYZ":
                raise RuntimeError(
                    f"Invalid rotation mode: {obj.name}"
                )

        self.calibration = IdleCalibrationEngine(
            rig, actor
        ).measure()

        self.engine = PersonalityIdleEngine(
            profile,
            self.calibration["body_height"],
            actor_id=actor["actor_id"]
        )

        # Advanced characters use localized breathing deformation.
        # Preserve secondary idle movement.

        self.engine.engine.breathing_enabled = not bool(
            actor.get("full_body_assembled", False)
        )

    @staticmethod
    def blend_rotation(base, offset):

        if len(base) != 3 or len(offset) != 3:
            raise ValueError("Invalid rotation channels")

        if not all(
            math.isfinite(v)
            for v in tuple(base) + tuple(offset)
        ):
            raise ValueError("Invalid rotation values")

        original = Euler(
            tuple(base), "XYZ"
        )

        addition = Euler(
            tuple(offset), "XYZ"
        )

        rotation = (
            original.to_quaternion()
            @ addition.to_quaternion()
        ).to_euler("XYZ", original)

        return tuple(rotation)

    def capture_baseline(self):

        return {
            "torso_location": tuple(
                self.torso.location
            ),

            "torso_rotation": tuple(
                self.torso.rotation_euler
            ),

            "left_shoulder_rotation": tuple(
                self.shoulders["Left"].rotation_euler
            ),

            "right_shoulder_rotation": tuple(
                self.shoulders["Right"].rotation_euler
            )
        }

    def evaluate(
        self,
        dt,
        baseline,
        role="idle",
        strength=1.0
    ):

        result = self.engine.evaluate(
            dt,
            role=role,
            strength=strength
        )

        limit = self.calibration["breathing_limit"]

        raw_limit = (
            self.calibration["body_height"]
            * 0.0015
        )

        breathing = (
            result["breathing_offset"]
            * min(1.0, limit / raw_limit)
        )

        # Convert root-relative vertical displacement
        # into torso location coordinates.

        root_matrix = (
            self.rig["root"].matrix_world.to_3x3()
        )

        parent_matrix = (
            self.pelvis.matrix_world
            @ self.torso.matrix_parent_inverse
        ).to_3x3()

        local_offset = (
            parent_matrix.inverted()
            @ root_matrix
            @ Vector((0.0, 0.0, breathing))
        )

        base_location = baseline["torso_location"]

        if len(base_location) != 3:
            raise ValueError("Invalid torso location")

        if not all(
            math.isfinite(v) for v in base_location
        ):
            raise ValueError("Invalid baseline location")

        location = (
            Vector(base_location)
            + local_offset
        )

        return {
            **result,

            "adaptive_breathing_offset": breathing,

            "torso_location": tuple(location),

            "torso_rotation_offset":
                result["torso_rotation"],

            "left_shoulder_offset":
                result["left_shoulder_rotation"],

            "right_shoulder_offset":
                result["right_shoulder_rotation"],

            "torso_rotation": self.blend_rotation(
                baseline["torso_rotation"],
                result["torso_rotation"]
            ),

            "left_shoulder_rotation":
                self.blend_rotation(
                    baseline["left_shoulder_rotation"],
                    result["left_shoulder_rotation"]
                ),

            "right_shoulder_rotation":
                self.blend_rotation(
                    baseline["right_shoulder_rotation"],
                    result["right_shoulder_rotation"]
                )
        }

    def apply(
        self,
        dt,
        baseline,
        role="idle",
        strength=1.0
    ):

        result = self.evaluate(
            dt,
            baseline,
            role=role,
            strength=strength
        )

        self.torso.location = (
            result["torso_location"]
        )

        self.torso.rotation_euler = (
            result["torso_rotation"]
        )

        self.shoulders["Left"].rotation_euler = (
            result["left_shoulder_rotation"]
        )

        self.shoulders["Right"].rotation_euler = (
            result["right_shoulder_rotation"]
        )

        bpy.context.view_layer.update()

        return result

    def reset(self):

        self.engine.reset()

    def statistics(self):

        return {
            **self.engine.statistics(),

            "adaptive_breathing": True,
            "additive_idle_animation": True,
            "quaternion_rotation_blending": True,
            "animated_controllers": 3,
            "animation_channels": 4
        }
