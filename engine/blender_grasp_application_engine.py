import math
import bpy

from adaptive_finger_grasp_engine import (
    AdaptiveFingerGraspEngine
)


class BlenderGraspApplicationEngine:

    PROFILE_VERSION = 1
    TOLERANCE = .000001

    @classmethod
    def apply(
        cls,
        finger_rig,
        compatibility,
        strength=1.0
    ):

        pose = AdaptiveFingerGraspEngine.generate(
            compatibility,
            strength
        )

        controllers = finger_rig.controllers

        angles = pose["angles_radians"]

        if set(controllers) != set(angles):

            raise ValueError("Invalid finger hierarchy")

        joints = []

        for finger, values in angles.items():

            if len(controllers[finger]) != len(values):

                raise ValueError(
                    f"Invalid joint count: {finger}"
                )

            for joint, angle in zip(
                controllers[finger],
                values
            ):

                obj = joint["object"]

                if obj.rotation_mode != "XYZ":

                    raise ValueError(
                        "Unsupported rotation mode"
                    )

                joints.append((joint, angle))

        if len(joints) != 14:

            raise ValueError("Expected 14 finger joints")

        if len({
            joint["object"].name
            for joint, angle in joints
        }) != 14:

            raise ValueError("Duplicate finger controller")

        original = [
            (
                joint["object"],
                joint["object"].matrix_basis.copy()
            )
            for joint, angle in joints
        ]

        try:

            finger_rig.reset()

            expected = []

            for joint, angle in joints:

                obj = joint["object"]

                target = obj.rotation_euler.x + angle

                obj.rotation_euler.x = target

                expected.append((obj, target))

            bpy.context.view_layer.update()

            maximum_error = max(
                abs(obj.rotation_euler.x - target)
                for obj, target in expected
            )

            if maximum_error > cls.TOLERANCE:

                raise RuntimeError(
                    "Grasp rotation validation failed"
                )

            return {
                "profile_version": cls.PROFILE_VERSION,
                "grasp_type": pose["grasp_type"],
                "strength": strength,
                "fingers": 5,
                "joints": len(joints),
                "maximum_rotation_error": maximum_error,
                "controllers_created": 0,
                "keyframes_created": 0,
                "failed": 0
            }

        except Exception:

            for obj, matrix in original:

                obj.matrix_basis = matrix

            bpy.context.view_layer.update()

            raise
