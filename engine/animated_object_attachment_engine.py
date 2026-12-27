import bpy
import math

from mathutils import Matrix


class AnimatedObjectAttachmentEngine:

    PROFILE_VERSION = 1
    TOLERANCE = .00001

    def __init__(self, obj):

        if obj.type != "MESH":
            raise ValueError("Expected mesh object")

        if obj.parent or obj.constraints:
            raise ValueError("Unsupported object hierarchy")

        if obj.animation_data:
            raise ValueError("Object already animated")

        bpy.context.view_layer.update()

        self.obj = obj

        self.stationary_matrix = (
            obj.matrix_world.copy()
        )

        self.relative_matrix = None
        self.palm = None
        self.attached = False
        self.previous_frame = None
        self.previous_rotation = None

        self.transitions = []
        self.samples = []

    @staticmethod
    def matrix_error(first, second):

        return max(
            abs(first[r][c] - second[r][c])
            for r in range(4)
            for c in range(4)
        )

    def sample(self, frame, palm, attached):

        if (
            isinstance(frame, bool)
            or not isinstance(frame, int)
            or frame < 1
        ):

            raise ValueError("Invalid frame")

        if (
            self.previous_frame is not None
            and frame != self.previous_frame + 1
        ):

            raise ValueError("Non-consecutive frame")

        if not isinstance(attached, bool):

            raise ValueError("Invalid attachment state")

        if "AdvancedHand_Palm" not in palm.name:

            raise ValueError("Invalid palm")

        if self.palm is not None and palm != self.palm:

            raise ValueError("Attachment target changed")

        bpy.context.view_layer.update()

        palm_matrix = palm.matrix_world.copy()

        if attached and not self.attached:

            self.relative_matrix = (
                palm_matrix.inverted()
                @ self.stationary_matrix
            )

            self.transitions.append({
                "frame": frame,
                "attached": True
            })

        elif not attached and self.attached:

            self.stationary_matrix = (
                palm_matrix @ self.relative_matrix
            )

            self.transitions.append({
                "frame": frame,
                "attached": False
            })

        target = (
            palm_matrix @ self.relative_matrix
            if attached
            else self.stationary_matrix.copy()
        )

        location, rotation, scale = target.decompose()

        reconstructed = Matrix.LocRotScale(
            location, rotation, scale
        )

        if self.matrix_error(
            target, reconstructed
        ) > self.TOLERANCE:

            raise RuntimeError(
                "Unsupported sheared transformation"
            )

        if self.previous_rotation is not None:

            if rotation.dot(
                self.previous_rotation
            ) < 0:

                rotation.negate()

        self.obj.rotation_mode = "QUATERNION"

        self.obj.location = location
        self.obj.rotation_quaternion = rotation
        self.obj.scale = scale

        bpy.context.view_layer.update()

        error = self.matrix_error(
            self.obj.matrix_world,
            target
        )

        if error > self.TOLERANCE:

            raise RuntimeError(
                "Object transformation mismatch"
            )

        for path in (
            "location",
            "rotation_quaternion",
            "scale"
        ):

            if not self.obj.keyframe_insert(
                data_path=path,
                frame=frame
            ):

                raise RuntimeError(
                    f"Keyframe insertion failed: {path}"
                )

        self.previous_rotation = rotation.copy()
        self.previous_frame = frame
        self.attached = attached
        self.palm = palm

        report = {
            "frame": frame,
            "attached": attached,
            "matrix": [
                list(row) for row in target
            ],
            "transformation_error": error
        }

        self.samples.append(report)

        return report

    def statistics(self):

        return {
            "profile_version": self.PROFILE_VERSION,
            "object": self.obj.name,
            "frames": len(self.samples),
            "attached_frames": sum(
                item["attached"]
                for item in self.samples
            ),
            "transitions": self.transitions,
            "maximum_transformation_error": max(
                (
                    item["transformation_error"]
                    for item in self.samples
                ),
                default=0.0
            ),
            "failed": 0
        }
