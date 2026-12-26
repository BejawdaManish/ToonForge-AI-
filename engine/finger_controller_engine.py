import bpy
import math
import os

from conversational_hand_variation_engine import (
    ConversationalHandVariationEngine
)

from emotional_finger_motion_engine import (
    EmotionalFingerMotionEngine
)

from personality_hand_motion_engine import (
    PersonalityHandMotionEngine
)

from expressive_hand_pose_engine import (
    ExpressiveHandPoseEngine
)

from natural_finger_curvature_engine import (
    NaturalFingerCurvatureEngine
)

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
        personality=None,
        motion_personality=None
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

        if motion_personality is None:
            motion_personality = personality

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

        if os.getenv(
            "TOONFORGE_EXPRESSIVE_HAND_POSES", "0"
        ) == "1":

            target = ExpressiveHandPoseEngine.resolve(
                gesture,
                target
            )

        if not hasattr(self, "_gesture_angles"):
            self._gesture_angles = {}

        response_speed = (
            18.0 if pose in ("pointing", "fist")
            else 12.0
        )

        if (
            os.getenv(
                "TOONFORGE_PERSONALITY_HAND_MOTION", "0"
            ) == "1"
            and motion_personality is not None
        ):

            response_speed = (
                PersonalityHandMotionEngine.evaluate(
                    personality=motion_personality,
                    response_speed=response_speed,
                    pose=pose
                )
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

                    if os.getenv(
                        "TOONFORGE_EMOTIONAL_FINGER_MOTION", "0"
                    ) == "1":

                        desired = EmotionalFingerMotionEngine.evaluate(
                            finger=finger,
                            joint=index,
                            angle=desired,
                            hand_openness=hand_openness,
                            strength=strength,
                            pose=pose
                        )

                    else:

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

                if os.getenv(
                    "TOONFORGE_NATURAL_FINGER_CURVATURE", "0"
                ) == "1":

                    desired = NaturalFingerCurvatureEngine.evaluate(
                        finger=finger,
                        joint=index,
                        angle=desired,
                        pose=pose,
                        strength=1.0
                    )

                if (
                    os.getenv(
                        "TOONFORGE_CONVERSATIONAL_HAND_VARIATION", "0"
                    ) == "1"
                    and gesture_progress is not None
                    and frame is not None
                ):

                    desired = ConversationalHandVariationEngine.evaluate(
                        finger=finger,
                        joint=index,
                        angle=desired,
                        gesture=gesture,
                        progress=gesture_progress,
                        time=max(0.0, frame / fps),
                        strength=finger_strength,
                        personality=motion_personality,
                        pose=pose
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
