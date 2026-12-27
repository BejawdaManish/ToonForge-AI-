import bpy
import math

from mathutils import Vector

from arm_proportion_measurement_engine import (
    ArmProportionMeasurementEngine
)

from object_reachability_engine import (
    ObjectReachabilityEngine
)


class UniversalArmIKEngine:

    PROFILE_VERSION = 1
    SIDES = ("Left", "Right")
    TOLERANCE = .0001

    def __init__(self, collection):

        self.collection = collection

        self.joints = {}

        for side in self.SIDES:

            self.joints[side] = {
                joint: ArmProportionMeasurementEngine.require(
                    collection,
                    f"Gesture_{side}_{joint}"
                )
                for joint in (
                    "Shoulder", "Elbow", "Wrist"
                )
            }

    @staticmethod
    def rotate_world(obj, rotation):

        matrix = obj.matrix_world.copy()

        position = matrix.translation.copy()

        corrected = (
            rotation.to_matrix().to_4x4()
            @ matrix
        )

        corrected.translation = position

        obj.matrix_world = corrected

        bpy.context.view_layer.update()

    def solve(
        self,
        side,
        target,
        pole_direction=(0, 0, -1),
        preserve_wrist_orientation=True
    ):

        if side not in self.SIDES:
            raise ValueError("Invalid arm side")

        target = Vector(
            ObjectReachabilityEngine.vector(target)
        )

        pole = Vector(
            ObjectReachabilityEngine.vector(
                pole_direction
            )
        )

        bpy.context.view_layer.update()

        joints = self.joints[side]

        shoulder = joints["Shoulder"]
        elbow = joints["Elbow"]
        wrist = joints["Wrist"]

        s = shoulder.matrix_world.translation.copy()
        e = elbow.matrix_world.translation.copy()
        w = wrist.matrix_world.translation.copy()

        upper = (e - s).length
        lower = (w - e).length

        reach = ObjectReachabilityEngine.evaluate({
            "shoulder": tuple(s),
            "upper_arm_length": upper,
            "forearm_length": lower
        }, target)

        if not reach["reachable"]:

            return {
                "side": side,
                "reachable": False,
                "reason": reach["reason"],
                "geometry_modified": False
            }

        direction = target - s
        distance = direction.length

        direction.normalize()

        bend = pole - direction * pole.dot(direction)

        if bend.length < 1e-6:

            raise ValueError(
                "Pole direction parallel to target"
            )

        bend.normalize()

        projection = (
            upper ** 2
            - lower ** 2
            + distance ** 2
        ) / (2 * distance)

        height = math.sqrt(max(
            0.0,
            upper ** 2 - projection ** 2
        ))

        desired_elbow = (
            s
            + direction * projection
            + bend * height
        )

        original = {
            name: obj.matrix_basis.copy()
            for name, obj in joints.items()
        }

        wrist_orientation = (
            wrist.matrix_world.to_quaternion()
        )

        try:

            current_upper = (
                elbow.matrix_world.translation
                - shoulder.matrix_world.translation
            )

            desired_upper = desired_elbow - s

            self.rotate_world(
                shoulder,
                current_upper.rotation_difference(
                    desired_upper
                )
            )

            current_lower = (
                wrist.matrix_world.translation
                - elbow.matrix_world.translation
            )

            desired_lower = (
                target
                - elbow.matrix_world.translation
            )

            self.rotate_world(
                elbow,
                current_lower.rotation_difference(
                    desired_lower
                )
            )

            if preserve_wrist_orientation:

                current = (
                    wrist.matrix_world.to_quaternion()
                )

                self.rotate_world(
                    wrist,
                    wrist_orientation @ current.inverted()
                )

            actual_s = shoulder.matrix_world.translation
            actual_e = elbow.matrix_world.translation
            actual_w = wrist.matrix_world.translation

            target_error = (actual_w - target).length

            elbow_error = (
                actual_e - desired_elbow
            ).length

            upper_error = abs(
                (actual_e - actual_s).length - upper
            )

            lower_error = abs(
                (actual_w - actual_e).length - lower
            )

            shoulder_error = (actual_s - s).length

            errors = (
                target_error,
                elbow_error,
                upper_error,
                lower_error,
                shoulder_error
            )

            if max(errors) > self.TOLERANCE:

                raise RuntimeError(
                    f"Arm IK validation failed: {errors}"
                )

            elbow_angle = math.degrees(
                (actual_e - actual_s).angle(
                    actual_w - actual_e
                )
            )

            rotation_error = (
                wrist.matrix_world.to_quaternion()
                .rotation_difference(wrist_orientation)
                .angle
            )

            rotation_error = min(
                rotation_error,
                abs(2 * math.pi - rotation_error)
            )

            if (
                preserve_wrist_orientation
                and rotation_error > self.TOLERANCE
            ):
                raise RuntimeError(
                    "Wrist orientation changed"
                )

            return {
                "profile_version": self.PROFILE_VERSION,
                "side": side,
                "reachable": True,
                "target": tuple(target),
                "actual_position": tuple(actual_w),
                "target_error": target_error,
                "elbow_error": elbow_error,
                "upper_length_error": upper_error,
                "lower_length_error": lower_error,
                "shoulder_error": shoulder_error,
                "elbow_angle": elbow_angle,
                "wrist_rotation_error": rotation_error,
                "keyframes_created": 0,
                "failed": 0
            }

        except Exception:

            for name, obj in joints.items():

                obj.matrix_basis = original[name]

            bpy.context.view_layer.update()

            raise
