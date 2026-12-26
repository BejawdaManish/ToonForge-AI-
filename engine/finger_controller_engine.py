import bpy
import math

from natural_hand_posture_engine import NaturalHandPostureEngine

from finger_coordination_engine import FingerCoordinationEngine

from mathutils import Vector


class FingerControllerEngine:

    POSES = {
        "open": {
            "Index": (0, 0, 0),
            "Middle": (0, 0, 0),
            "Ring": (0, 0, 0),
            "Pinky": (0, 0, 0),
            "Thumb": (0, 0)
        },

        "relaxed": {
            "Index": (12, 15, 8),
            "Middle": (15, 18, 10),
            "Ring": (18, 22, 12),
            "Pinky": (22, 25, 15),
            "Thumb": (8, 10)
        },

        "fist": {
            "Index": (60, 75, 45),
            "Middle": (65, 75, 45),
            "Ring": (70, 75, 45),
            "Pinky": (75, 75, 50),
            "Thumb": (25, 35)
        },

        "pointing": {
            "Index": (0, 0, 0),
            "Middle": (65, 75, 45),
            "Ring": (65, 75, 45),
            "Pinky": (75, 75, 50),
            "Thumb": (20, 25)
        }
    }

    def __init__(self, hand):

        self.hand = hand
        self.controllers = {}

        bpy.context.view_layer.update()

        self.build()

    @staticmethod
    def attach(obj, parent):

        matrix = obj.matrix_world.copy()

        obj.parent = parent

        obj.matrix_parent_inverse = parent.matrix_world.inverted()

        obj.matrix_world = matrix

        bpy.context.view_layer.update()

    def build(self):

        palm = self.hand["palm"]

        root = bpy.data.objects.new(
            f"{palm.name}_FingerRoot",
            None
        )

        bpy.context.collection.objects.link(root)

        root.location = palm.location.copy()

        root.empty_display_type = "PLAIN_AXES"
        root.empty_display_size = 0.08

        bpy.context.view_layer.update()

        self.attach(palm, root)

        self.root = root

        for finger, segments in (
            self.hand["fingers"].items()
        ):

            parent = root

            self.controllers[finger] = []

            for index, segment in enumerate(segments):

                if "joint_pivot" not in segment:
                    raise RuntimeError(
                        f"Missing pivot: {segment.name}"
                    )

                controller = bpy.data.objects.new(
                    f"{segment.name}_Controller",
                    None
                )

                bpy.context.collection.objects.link(
                    controller
                )

                controller.empty_display_type = (
                    "PLAIN_AXES"
                )

                controller.empty_display_size = 0.035

                controller.location = Vector(
                    segment["joint_pivot"]
                )

                bpy.context.view_layer.update()

                self.attach(controller, parent)

                self.attach(segment, controller)

                self.controllers[finger].append({
                    "object": controller,
                    "rest": controller.matrix_basis.copy()
                })

                parent = controller

    def reset(self):

        for joints in self.controllers.values():

            for joint in joints:

                joint["object"].matrix_basis = (
                    joint["rest"].copy()
                )

        bpy.context.view_layer.update()

    def apply(self, pose="relaxed", strength=1.0):

        if pose not in self.POSES:
            raise ValueError("Unsupported finger pose")

        if not math.isfinite(strength):
            raise ValueError("Invalid strength")

        strength = max(0.0, min(1.0, strength))

        self.reset()

        for finger, angles in self.POSES[pose].items():

            for joint, angle in zip(
                self.controllers[finger],
                angles
            ):

                controller = joint["object"]

                controller.rotation_euler.x += (
                    math.radians(angle * strength)
                )

        bpy.context.view_layer.update()

    def keyframe(self, frame):

        for joints in self.controllers.values():

            for joint in joints:

                joint["object"].keyframe_insert(
                    data_path="rotation_euler",
                    frame=frame
                )

    def statistics(self):

        return {
            "digits": len(self.controllers),
            "controllers": sum(
                len(joints)
                for joints in self.controllers.values()
            ),
            "supported_poses": len(self.POSES)
        }



    GESTURE_POSES = {
        "wave": "open",
        "goodbye_wave": "open",
        "open_palms": "open",
        "explaining": "relaxed",
        "pointing": "pointing",
        "affirmative": "fist",
        "defensive": "open",
        "shrug": "open",
        "celebration": "fist",
        "raised_hands": "open",
        "emphatic": "relaxed",
        "apologetic": "relaxed",
        "appreciation": "relaxed",
        "relaxed": "relaxed",
        "conversational": "relaxed",
        "idle": "relaxed"
    }

    def apply_gesture(
        self,
        gesture,
        strength=1.0,
        frame=None,
        fps=30,
        hand_openness=1.0,
        gesture_progress=None,
        finger_expression=1.0,
        personality=None
    ):

        if not math.isfinite(strength):
            raise ValueError("Invalid gesture strength")

        if not math.isfinite(fps) or fps <= 0:
            raise ValueError("Invalid FPS")

        if (
            isinstance(hand_openness, bool)
            or not math.isfinite(hand_openness)
            or not 0.5 <= hand_openness <= 1.5
        ):
            raise ValueError("Invalid hand openness")

        strength = max(0.0, min(1.0, strength))

        pose = self.GESTURE_POSES.get(
            gesture,
            "relaxed"
        )

        baseline = self.POSES["relaxed"]

        if personality is not None:

            baseline = NaturalHandPostureEngine.evaluate(
                personality,
                baseline
            )

        target = (
            baseline
            if pose == "relaxed"
            else self.POSES[pose]
        )

        if not hasattr(self, "_gesture_angles"):
            self._gesture_angles = {}

        response_speed = (
            18.0 if pose in ("pointing", "fist")
            else 12.0
        )

        alpha = 1.0 - math.exp(
            -response_speed / fps
        )

        self.reset()

        for finger, joints in self.controllers.items():

            for index, joint in enumerate(joints):

                key = (finger, index)

                finger_strength = strength

                if gesture_progress is not None:

                    coordination = (
                        FingerCoordinationEngine.evaluate(
                            finger,
                            gesture_progress,
                            strength=1.0,
                            pose=pose
                        )
                    )

                    expressive_strength = max(
                        0.0,
                        min(
                            1.0,
                            strength * finger_expression
                        )
                    )

                    finger_strength = min(
                        expressive_strength,
                        coordination
                    )

                desired = (
                    baseline[finger][index]
                    * (1.0 - finger_strength)
                    + target[finger][index]
                    * finger_strength
                )

                # Preserve explicit pointing and fist gestures.
                if pose not in ("pointing", "fist"):

                    desired = max(
                        0.0,
                        min(
                            75.0,
                            desired * (
                                1.0
                                + (1.0 - hand_openness)
                                * strength
                            )
                        )
                    )

                previous = self._gesture_angles.get(
                    key,
                    baseline[finger][index]
                )

                angle = previous + (
                    desired - previous
                ) * alpha

                self._gesture_angles[key] = angle

                obj = joint["object"]

                obj.rotation_euler.x += (
                    math.radians(angle)
                )

        bpy.context.view_layer.update()

        if frame is not None:
            self.keyframe(frame)

        return {
            "gesture": gesture,
            "pose": pose,
            "strength": strength
        }
