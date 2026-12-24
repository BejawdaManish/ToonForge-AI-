import bpy
import math

from mathutils import Vector


class AdvancedLegIKEngine:

    SIDES = ("Left", "Right")
    TOLERANCE = 0.0001
    MAXIMUM_KNEE_ANGLE = 135.0

    def __init__(self, actor):

        self.actor = actor
        self.leg_rig = actor["leg_rig"]

        self.joints = {
            side: {
                joint: self.leg_rig.controllers[
                    f"{side}_{joint}_Controller"
                ]
                for joint in ("Hip", "Knee", "Ankle")
            }
            for side in self.SIDES
        }

        bpy.context.view_layer.update()

        self.lengths = {}

        for side, joints in self.joints.items():

            hip = joints["Hip"].matrix_world.translation
            knee = joints["Knee"].matrix_world.translation
            ankle = joints["Ankle"].matrix_world.translation

            upper = (knee - hip).length
            lower = (ankle - knee).length

            if min(upper, lower) <= self.TOLERANCE:
                raise RuntimeError("Invalid leg dimensions")

            self.lengths[side] = (upper, lower)

    @staticmethod
    def rotate_world(obj, rotation):

        world = obj.matrix_world.copy()

        position = world.translation.copy()

        corrected = (
            rotation.to_matrix().to_4x4()
            @ world
        )

        corrected.translation = position

        obj.matrix_world = corrected

        bpy.context.view_layer.update()

    def solve(self, side, target_matrix):

        if side not in self.SIDES:
            raise ValueError("Invalid leg side")

        if not all(
            math.isfinite(value)
            for row in target_matrix
            for value in row
        ):
            raise ValueError("Invalid target matrix")

        bpy.context.view_layer.update()

        joints = self.joints[side]

        hip = joints["Hip"]
        knee = joints["Knee"]
        ankle = joints["Ankle"]

        original = {
            name: obj.matrix_basis.copy()
            for name, obj in joints.items()
        }

        h = hip.matrix_world.translation.copy()
        k = knee.matrix_world.translation.copy()
        a = ankle.matrix_world.translation.copy()

        upper, lower = self.lengths[side]

        target = target_matrix.translation.copy()

        direction = target - h
        requested_distance = direction.length

        if requested_distance <= 1e-8:

            direction = a - h

            if direction.length <= 1e-8:
                direction = Vector((0, 0, -1))

        direction.normalize()

        minimum_distance = math.sqrt(
            upper ** 2
            + lower ** 2
            + 2.0 * upper * lower
            * math.cos(
                math.radians(self.MAXIMUM_KNEE_ANGLE)
            )
        )

        maximum_distance = upper + lower

        distance = max(
            minimum_distance,
            min(maximum_distance, requested_distance)
        )

        reachable = (
            minimum_distance - self.TOLERANCE
            <= requested_distance
            <= maximum_distance + self.TOLERANCE
        )

        solved_target = h + direction * distance

        # Preserve an already satisfied IK pose.
        # Avoid unnecessary rotations near full extension.

        position_error = (a - target).length

        current_rotation = ankle.matrix_world.to_quaternion()
        target_rotation = target_matrix.to_quaternion()

        orientation_error = (
            current_rotation.rotation_difference(
                target_rotation
            ).angle
        )

        orientation_error = min(
            orientation_error,
            abs(2.0 * math.pi - orientation_error)
        )

        upper_error = abs((k - h).length - upper)
        lower_error = abs((a - k).length - lower)

        knee_angle = math.degrees(
            (k - h).angle(a - k)
        )

        if (
            reachable
            and position_error <= 2e-6
            and (a - solved_target).length <= 2e-6
            and orientation_error <= 1e-5
            and upper_error <= 2e-6
            and lower_error <= 2e-6
            and knee_angle <= self.MAXIMUM_KNEE_ANGLE
        ):

            return {
                "side": side,
                "reachable": True,
                "requested_target": tuple(target),
                "solved_target": tuple(solved_target),
                "actual_position": tuple(a),
                "target_error": position_error,
                "solve_error": (a - solved_target).length,
                "upper_length_error": upper_error,
                "lower_length_error": lower_error,
                "hip_error": 0.0,
                "knee_angle": knee_angle,
                "rotation_error": orientation_error,
                "clamped": False,
                "pose_preserved": True
            }

        # Preserve the current knee bending plane.

        old_axis = a - h

        if old_axis.length > 1e-8:

            old_axis.normalize()

            bend = (
                k - h
                - old_axis * (k - h).dot(old_axis)
            )

        else:

            bend = Vector((0, -1, 0))

        if bend.length <= 1e-6:

            bend = (
                self.leg_rig.root.matrix_world.to_3x3()
                @ Vector((0, -1, 0))
            )

        bend -= direction * bend.dot(direction)

        if bend.length <= 1e-6:

            bend = direction.cross(
                Vector((1, 0, 0))
            )

        if bend.length <= 1e-6:

            bend = direction.cross(
                Vector((0, 1, 0))
            )

        bend.normalize()

        along = (
            upper ** 2
            - lower ** 2
            + distance ** 2
        ) / (2.0 * distance)

        height = math.sqrt(
            max(0.0, upper ** 2 - along ** 2)
        )

        solved_knee = (
            h
            + direction * along
            + bend * height
        )

        try:

            # Rotate the thigh without translating its joint.

            current_upper = k - h
            desired_upper = solved_knee - h

            hip_rotation = (
                current_upper.rotation_difference(
                    desired_upper
                )
            )

            self.rotate_world(
                hip, hip_rotation
            )

            # Rotate the calf toward the ankle target.

            current_knee = (
                knee.matrix_world.translation.copy()
            )

            current_ankle = (
                ankle.matrix_world.translation.copy()
            )

            current_lower = (
                current_ankle - current_knee
            )

            desired_lower = (
                solved_target - current_knee
            )

            knee_rotation = (
                current_lower.rotation_difference(
                    desired_lower
                )
            )

            self.rotate_world(
                knee, knee_rotation
            )

            # Restore requested foot orientation.
            # Preserve ankle position and scale.

            current_rotation = (
                ankle.matrix_world.to_quaternion()
            )

            target_rotation = (
                target_matrix.to_quaternion()
            )

            ankle_rotation = (
                target_rotation
                @ current_rotation.inverted()
            )

            self.rotate_world(
                ankle, ankle_rotation
            )

            final_hip = (
                hip.matrix_world.translation.copy()
            )

            final_knee = (
                knee.matrix_world.translation.copy()
            )

            final_ankle = (
                ankle.matrix_world.translation.copy()
            )

            upper_error = abs(
                (final_knee - final_hip).length
                - upper
            )

            lower_error = abs(
                (final_ankle - final_knee).length
                - lower
            )

            solve_error = (
                final_ankle - solved_target
            ).length

            hip_error = (
                final_hip - h
            ).length

            if max(
                upper_error,
                lower_error,
                solve_error,
                hip_error
            ) > self.TOLERANCE:

                raise RuntimeError(
                    "IK geometry preservation failed"
                )

            upper_vector = final_knee - final_hip
            lower_vector = final_ankle - final_knee

            knee_angle = math.degrees(
                upper_vector.angle(lower_vector)
            )

            rotation_error = (
                ankle.matrix_world.to_quaternion()
                .rotation_difference(target_rotation)
                .angle
            )

            rotation_error = min(
                rotation_error,
                abs(2.0 * math.pi - rotation_error)
            )

            return {
                "side": side,
                "reachable": reachable,
                "requested_target": tuple(target),
                "solved_target": tuple(solved_target),
                "actual_position": tuple(final_ankle),
                "target_error": (
                    final_ankle - target
                ).length,
                "solve_error": solve_error,
                "upper_length_error": upper_error,
                "lower_length_error": lower_error,
                "hip_error": hip_error,
                "knee_angle": knee_angle,
                "rotation_error": rotation_error,
                "clamped": not reachable
            }

        except Exception:

            for name, obj in joints.items():

                obj.matrix_basis = original[name]

            bpy.context.view_layer.update()

            raise

    def keyframe(self, side, frame):

        if side not in self.SIDES:
            raise ValueError("Invalid leg side")

        count = 0

        for obj in self.joints[side].values():

            if not obj.keyframe_insert(
                data_path="rotation_euler",
                frame=frame
            ):
                raise RuntimeError("IK keyframe failed")

            count += 1

        return count

    def statistics(self):

        return {
            "analytical_two_segment_ik": True,
            "world_space_targets": True,
            "segment_length_preservation": True,
            "knee_bending_plane": True,
            "foot_orientation_restoration": True,
            "unreachable_target_detection": True,
            "geometry_rollback": True,
            "mesh_stretching": False,
            "pelvis_compensation": False
        }
