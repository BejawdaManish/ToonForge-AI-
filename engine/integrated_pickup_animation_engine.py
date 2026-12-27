import bpy

from mathutils import Vector

from universal_arm_ik_engine import (
    UniversalArmIKEngine
)

from blender_grasp_application_engine import (
    BlenderGraspApplicationEngine
)

from animated_object_attachment_engine import (
    AnimatedObjectAttachmentEngine
)

from object_pickup_placement_engine import (
    ObjectPickupPlacementEngine
)


class IntegratedPickupAnimationEngine:

    PROFILE_VERSION = 1
    TOLERANCE = .0001

    @classmethod
    def animate(
        cls,
        actor,
        side,
        obj,
        compatibility,
        pickup_position,
        placement_position,
        lift_height=.15,
        fps=30,
        pole_direction=(0, 0, -1)
    ):

        if side not in ("Left", "Right"):
            raise ValueError("Invalid hand side")

        if not compatibility["compatible"]:
            raise ValueError("Incompatible object")

        rig = actor["finger_rigs"][side]

        palm = rig.hand["palm"]

        ik = UniversalArmIKEngine(
            actor["collection"]
        )

        joints = ik.joints[side]

        wrist = joints["Wrist"]

        finger_objects = [
            joint["object"]
            for values in rig.controllers.values()
            for joint in values
        ]

        controllers = [
            *joints.values(),
            *finger_objects
        ]

        if any(
            item.animation_data or item.constraints
            for item in controllers
        ):

            raise ValueError(
                "Expected unanimated controllers"
            )

        if any(
            item.rotation_mode != "XYZ"
            for item in controllers
        ):

            raise ValueError(
                "Unsupported controller rotation mode"
            )

        bpy.context.view_layer.update()

        rest_position = (
            wrist.matrix_world.translation.copy()
        )

        timeline = ObjectPickupPlacementEngine.generate(
            rest_position,
            pickup_position,
            placement_position,
            lift_height,
            fps
        )

        original = [
            (item, item.matrix_basis.copy())
            for item in controllers
        ]

        object_original = obj.matrix_world.copy()
        object_rotation_mode = obj.rotation_mode

        attachment = AnimatedObjectAttachmentEngine(obj)

        samples = []

        maximum_ik_error = 0.0
        maximum_grasp_error = 0.0

        try:

            for item in timeline["frames"]:

                frame = item["frame"]

                target = Vector(
                    item["hand_position"]
                )

                # Preserve the original pickup offset
                # before the first carrying frame.

                if (
                    item["attached"]
                    and not attachment.attached
                ):

                    attachment.relative_matrix = (
                        palm.matrix_world.inverted()
                        @ attachment.stationary_matrix
                    )

                    attachment.attached = True
                    attachment.transitions.append({
                        "frame": frame,
                        "attached": True
                    })

                result = ik.solve(
                    side,
                    target,
                    pole_direction=pole_direction,
                    preserve_wrist_orientation=True
                )

                if not result["reachable"]:

                    raise RuntimeError(
                        f"Unreachable wrist target: "
                        f"{frame}: {result}"
                    )

                maximum_ik_error = max(
                    maximum_ik_error,
                    result["target_error"]
                )

                grasp = (
                    BlenderGraspApplicationEngine.apply(
                        rig,
                        compatibility,
                        item["grasp_strength"]
                    )
                )

                maximum_grasp_error = max(
                    maximum_grasp_error,
                    grasp["maximum_rotation_error"]
                )

                for controller in joints.values():

                    for path in (
                        "location",
                        "rotation_euler",
                        "scale"
                    ):

                        if not controller.keyframe_insert(
                            data_path=path,
                            frame=frame
                        ):

                            raise RuntimeError(
                                "Arm keyframe failed"
                            )

                rig.keyframe(frame)

                carried = attachment.sample(
                    frame,
                    palm,
                    item["attached"]
                )

                samples.append({
                    "frame": frame,
                    "phase": item["phase"],
                    "attached": item["attached"],
                    "wrist_target": list(target),
                    "palm_matrix": [
                        list(row)
                        for row in palm.matrix_world
                    ],
                    "object_matrix": carried["matrix"],
                    "finger_rotations": {
                        joint.name: list(
                            joint.rotation_euler
                        )
                        for joint in finger_objects
                    }
                })

            return {
                "profile_version": cls.PROFILE_VERSION,
                "actor": actor["actor_id"],
                "side": side,
                "object": obj.name,
                "fps": fps,
                "total_frames": len(samples),
                "arm_controllers": 3,
                "finger_controllers": 14,
                "maximum_ik_error": maximum_ik_error,
                "maximum_grasp_error": maximum_grasp_error,
                "attachment": attachment.statistics(),
                "samples": samples,
                "failed": 0
            }

        except Exception:

            for controller, matrix in original:

                controller.animation_data_clear()
                controller.matrix_basis = matrix

            obj.animation_data_clear()
            obj.rotation_mode = object_rotation_mode
            obj.matrix_world = object_original

            bpy.context.view_layer.update()

            raise
