import bpy
import math

from mathutils import Vector, Matrix

from adaptive_stride_engine import AdaptiveStrideEngine
from heel_toe_engine import HeelToeEngine
from walking_pelvis_engine import WalkingPelvisEngine
from walking_arm_swing_engine import WalkingArmSwingEngine
from ik_pelvis_compensation_engine import (
    IKPelvisCompensationEngine
)


class ProductionWalkingEngine:

    SIDES = ("Left", "Right")
    TOLERANCE = 0.0001

    def __init__(
        self,
        actor,
        speed_factor=0.75,
        ground_height=None
    ):

        if not actor.get("full_body_assembled"):
            raise ValueError("Advanced body required")

        self.actor = actor
        self.rig = actor["rig"]
        self.root = self.rig["root"]

        bpy.context.view_layer.update()

        self.pelvis = IKPelvisCompensationEngine(actor)

        self.stride = AdaptiveStrideEngine.from_actor(
            actor,
            speed_factor=speed_factor
        )

        self.heel_toe = HeelToeEngine()

        self.walking_pelvis = (
            WalkingPelvisEngine.from_stride(
                self.stride
            )
        )

        self.arm_swing = WalkingArmSwingEngine(
            actor["character_id"]
        )

        self.root_rest = self.root.matrix_world.copy()

        self.controllers = [
            self.root,
            self.pelvis.upper_pelvis,
            self.pelvis.lower_pelvis,
            self.rig["torso"],
            *self.rig["arms"].values(),
            *self.rig["elbows"].values(),
            *[
                obj
                for joints in self.pelvis.ik.joints.values()
                for obj in joints.values()
            ]
        ]

        self.rest = self.capture_baseline()

        self.ankle_rest = {}
        self.sole_points = {}

        depsgraph = bpy.context.evaluated_depsgraph_get()

        for side in self.SIDES:

            ankle = self.pelvis.ik.joints[side]["Ankle"]

            self.ankle_rest[side] = (
                ankle.matrix_world.copy()
            )

            sole = actor["objects"][
                f"{side}_Advanced_Sole"
            ].evaluated_get(depsgraph)

            inverse = ankle.matrix_world.inverted()

            self.sole_points[side] = [
                inverse @ sole.matrix_world @ vertex.co
                for vertex in sole.data.vertices
            ]

        if ground_height is None:

            ground_height = min(
                (self.ankle_rest[side] @ point).z
                for side in self.SIDES
                for point in self.sole_points[side]
            )

        if not math.isfinite(ground_height):
            raise ValueError("Invalid ground height")

        self.ground_height = ground_height

        self.center = (
            self.ankle_rest["Left"].translation
            + self.ankle_rest["Right"].translation
        ) * 0.5

    def capture_baseline(self):

        return {
            obj.name: obj.matrix_basis.copy()
            for obj in self.controllers
        }

    def restore_baseline(self, baseline):

        for obj in self.controllers:

            obj.matrix_basis = baseline[obj.name].copy()

        bpy.context.view_layer.update()

    def foot_target(self, side, foot, roll):

        position = Vector(foot["position"])

        original = self.ankle_rest[side]

        target = original.copy()

        target.translation = Vector((
            original.translation.x,
            self.center.y + position.y,
            original.translation.z
        ))

        points = self.sole_points[side]

        lowest = min(
            (target @ point).z
            for point in points
        )

        target.translation.z += (
            self.ground_height - lowest
        )

        rotation = Matrix.Rotation(
            roll["pitch_radians"],
            4,
            "X"
        )

        rotated = rotation @ target

        rotated.translation = target.translation.copy()

        if roll["pivot"] in ("heel", "toe"):

            minimum_z = min(
                (target @ point).z
                for point in points
            )

            bottom = [
                point for point in points
                if (target @ point).z
                <= minimum_z + 0.015
            ]

            if roll["pivot"] == "heel":

                pivot = max(
                    bottom,
                    key=lambda p: (target @ p).y
                )

            else:

                pivot = min(
                    bottom,
                    key=lambda p: (target @ p).y
                )

            rotated.translation += (
                target @ pivot
                - rotated @ pivot
            )

        lowest = min(
            (rotated @ point).z
            for point in points
        )

        rotated.translation.z += (
            self.ground_height
            + position.z
            - lowest
        )

        return rotated

    def sole_clearance(self, side):

        sole = self.actor["objects"][
            f"{side}_Advanced_Sole"
        ].evaluated_get(
            bpy.context.evaluated_depsgraph_get()
        )

        return min(
            (sole.matrix_world @ vertex.co).z
            for vertex in sole.data.vertices
        ) - self.ground_height

    def evaluate(self, elapsed):

        if not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError("Invalid walking time")

        walking = self.stride.evaluate(elapsed)

        rolls = self.heel_toe.evaluate(walking)

        body = self.walking_pelvis.evaluate(walking)

        arms = self.arm_swing.evaluate(walking)

        targets = {
            side: self.foot_target(
                side,
                walking["feet"][side],
                rolls[side]
            )
            for side in self.SIDES
        }

        return {
            "elapsed": elapsed,
            "walking": walking,
            "body": body,
            "arms": arms,
            "targets": targets,
            "root_offset": Vector(
                walking["root_position"]
            )
        }

    def apply(
        self,
        elapsed,
        baseline=None,
        dt=1.0 / 30.0,
        arm_weight=1.0
    ):

        if not math.isfinite(dt) or dt <= 0:
            raise ValueError("Invalid time step")

        if (
            not math.isfinite(arm_weight)
            or not 0.0 <= arm_weight <= 1.0
        ):
            raise ValueError("Invalid arm weight")

        original = self.capture_baseline()

        if baseline is None:
            baseline = self.rest

        try:

            self.restore_baseline(baseline)

            data = self.evaluate(elapsed)

            body = data["body"]
            arms = data["arms"]

            root_target = self.root_rest.copy()

            root_target.translation += data["root_offset"]

            self.root.matrix_world = root_target

            bpy.context.view_layer.update()

            for obj in (
                self.pelvis.upper_pelvis,
                self.pelvis.lower_pelvis
            ):

                obj.location += self.pelvis.local_offset(
                    obj,
                    Vector(body["translation"])
                )

                obj.rotation_euler.y += body["rotation"][1]

                obj.rotation_euler.z += body["rotation"][2]

            self.rig["torso"].rotation_euler.z += (
                arms["torso_twist_radians"]
                * arm_weight
            )

            for side in self.SIDES:

                arm = arms["arms"][side]

                self.rig["arms"][side].rotation_euler.x -= (
                    arm["shoulder_pitch_radians"]
                    * arm_weight
                )

                self.rig["elbows"][side].rotation_euler.x -= (
                    arm["elbow_flexion_radians"]
                    * arm_weight
                )

            bpy.context.view_layer.update()

            result = self.pelvis.apply(
                data["targets"],
                self.pelvis.capture_baseline(),
                dt=dt,
                immediate=True
            )

            if not result["all_targets_reached"]:

                raise RuntimeError(
                    "Unreachable production walking target"
                )

            clearance = {
                side: self.sole_clearance(side)
                for side in self.SIDES
            }

            penetration = max(
                max(0.0, -value)
                for value in clearance.values()
            )

            if penetration > self.TOLERANCE:

                raise RuntimeError(
                    "Production walking ground penetration"
                )

            for side in self.SIDES:

                expected = data["walking"]["feet"][side][
                    "position"
                ][2]

                if abs(clearance[side] - expected) > self.TOLERANCE:

                    raise RuntimeError(
                        "Walking foot clearance mismatch"
                    )

                if result["legs"][side]["rotation_error"] > 0.001:

                    raise RuntimeError(
                        "Walking foot rotation mismatch"
                    )

            return {
                **data,
                "ik": result,
                "clearance": clearance,
                "maximum_penetration": penetration,
                "maximum_target_error":
                    result["maximum_target_error"],
                "arm_weight": arm_weight,
                "failed": 0
            }

        except Exception:

            self.restore_baseline(original)

            raise

    def keyframe(self, frame):

        count = 0

        for obj in self.controllers:

            for channel in (
                "location",
                "rotation_euler",
                "scale"
            ):

                if not obj.keyframe_insert(
                    data_path=channel,
                    frame=frame
                ):
                    raise RuntimeError(
                        "Walking keyframe insertion failed"
                    )

                count += 1

        return count

    def statistics(self):

        return {
            "character": self.actor["character_id"],
            "controllers": len(self.controllers),
            "cadence": self.stride.cadence,
            "step_length": self.stride.step_length,
            "ground_height": self.ground_height,
            "world_space_foot_targets": True,
            "adaptive_stride": True,
            "heel_to_toe": True,
            "pelvis_coordination": True,
            "adjustable_arm_overlay": True,
            "reusable_production_engine": True
        }
