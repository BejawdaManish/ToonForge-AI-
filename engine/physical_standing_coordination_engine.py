import math

import bpy
from mathutils import Vector

from ik_pelvis_compensation_engine import (
    IKPelvisCompensationEngine
)

from unified_dynamic_standing_engine import (
    UnifiedDynamicStandingEngine
)

from full_body_motion_coordination_engine import (
    FullBodyMotionCoordinationEngine
)


class PhysicalStandingCoordinationEngine:

    TOLERANCE = 0.0001
    MAXIMUM_SHIFT_RATIO = 0.12
    MAXIMUM_KNEE_DROP_RATIO = 0.015

    def __init__(
        self,
        actor,
        personality,
        phase_offset=0.0
    ):

        self.actor = actor

        self.pelvis = IKPelvisCompensationEngine(actor)

        self.dynamic = UnifiedDynamicStandingEngine(
            personality,
            phase_offset=phase_offset
        )

        self.root = actor["rig"]["root"]

        self.controllers = [
            self.pelvis.upper_pelvis,
            self.pelvis.lower_pelvis,
            *[
                obj
                for joints in self.pelvis.ik.joints.values()
                for obj in joints.values()
            ]
        ]

        bpy.context.view_layer.update()

        self.baseline = self.pelvis.capture_baseline()

        self.rest = {
            obj: obj.matrix_basis.copy()
            for obj in self.controllers
        }

        self.targets = {
            side: joints["Ankle"].matrix_world.copy()
            for side, joints in self.pelvis.ik.joints.items()
        }

        left = self.targets["Left"].translation
        right = self.targets["Right"].translation

        direction = right - left
        direction.z = 0.0

        self.separation = direction.length

        if self.separation <= 1e-6:
            raise ValueError("Invalid standing separation")

        self.direction = direction.normalized()

        self.leg_length = min(
            sum(lengths)
            for lengths in self.pelvis.ik.lengths.values()
        )

    @staticmethod
    def matrix_error(a, b):

        return max(
            abs(a[r][c] - b[r][c])
            for r in range(4)
            for c in range(4)
        )

    def restore(self):

        for obj, matrix in self.rest.items():

            obj.matrix_basis = matrix.copy()

        bpy.context.view_layer.update()

    def apply(
        self,
        elapsed,
        duration,
        dt,
        previous_mode=None,
        next_mode=None,
        role="idle",
        strength=0.65,
        emotion_profile=None
    ):

        if not math.isfinite(dt) or dt <= 0:
            raise ValueError("Invalid time step")

        coordination = FullBodyMotionCoordinationEngine.evaluate(
            mode="stand",
            elapsed=elapsed,
            duration=duration,
            previous_mode=previous_mode,
            next_mode=next_mode
        )

        standing = self.dynamic.evaluate(
            dt=dt,
            role=role,
            strength=strength,
            emotion_profile=emotion_profile
        )

        weight = coordination["standing_weight"]

        self.restore()

        root_before = self.root.matrix_world.copy()

        if weight <= 1e-10:

            self.pelvis.reset()

            return {
                "active": False,
                "standing_weight": weight,
                "maximum_target_error": 0.0,
                "maximum_root_error": 0.0,
                "pelvis_displacement": 0.0,
                "standing": standing
            }

        lateral = (
            self.direction
            * standing["bias"]
            * self.separation
            * self.MAXIMUM_SHIFT_RATIO
            * weight
        )

        vertical = (
            self.leg_length
            * self.MAXIMUM_KNEE_DROP_RATIO
            * standing["knee_strength"]
            * weight
        )

        offset = lateral + Vector(
            (0.0, 0.0, -vertical)
        )

        baseline = {
            "upper": (
                Vector(self.baseline["upper"])
                + self.pelvis.local_offset(
                    self.pelvis.upper_pelvis,
                    offset
                )
            ),
            "lower": (
                Vector(self.baseline["lower"])
                + self.pelvis.local_offset(
                    self.pelvis.lower_pelvis,
                    offset
                )
            )
        }

        try:

            result = self.pelvis.apply(
                self.targets,
                baseline,
                dt=dt,
                immediate=True
            )

            bpy.context.view_layer.update()

            target_error = max(
                self.matrix_error(
                    self.pelvis.ik.joints[side]["Ankle"]
                    .matrix_world,
                    target
                )
                for side, target in self.targets.items()
            )

            root_error = self.matrix_error(
                self.root.matrix_world,
                root_before
            )

            if (
                not result["all_targets_reached"]
                or target_error > self.TOLERANCE
                or root_error > self.TOLERANCE
            ):

                raise RuntimeError(
                    "Physical standing coordination failed"
                )

            return {
                "active": True,
                "standing_weight": weight,
                "maximum_target_error": target_error,
                "maximum_root_error": root_error,
                "pelvis_displacement": offset.length,
                "standing": standing,
                "ik": result
            }

        except Exception:

            self.restore()
            self.pelvis.reset()
            raise

    def statistics(self):

        return {
            "physical_standing": True,
            "coordinated_pelvis": True,
            "inverse_kinematics": True,
            "fixed_foot_targets": True,
            "personality_driven": True,
            "emotion_compatible": True,
            "smooth_boundary_envelope": True,
            "root_preservation": True,
            "maximum_shift_ratio":
                self.MAXIMUM_SHIFT_RATIO,
            "maximum_knee_drop_ratio":
                self.MAXIMUM_KNEE_DROP_RATIO
        }
