import math

import bpy
from mathutils import Vector, Matrix

from turning_motion_engine import TurningMotionEngine
from emotional_turning_clock import EmotionalTurningClock
from emotional_turning_upper_body_engine import EmotionalTurningUpperBodyEngine

from personality_turning_motion_engine import (
    PersonalityTurningMotionEngine
)
from turning_foot_placement_engine import TurningFootPlacementEngine
from turning_body_coordination_engine import TurningBodyCoordinationEngine
from turning_head_anticipation_engine import TurningHeadAnticipationEngine
from ik_pelvis_compensation_engine import IKPelvisCompensationEngine


class ProductionTurningEngine:

    SIDES = ("Left", "Right")
    TOLERANCE = 0.0001

    def __init__(
        self,
        actor,
        angle=90.0,
        duration=4.0,
        ground_height=None,
        personality_movement=False,
        emotional_clock=None,
        emotional_upper_body=None
    ):

        if not actor.get("full_body_assembled"):
            raise ValueError("Advanced full body required")

        if not math.isfinite(angle) or abs(angle) > 180:
            raise ValueError("Invalid turning angle")

        if not math.isfinite(duration) or duration <= 0:
            raise ValueError("Invalid turning duration")

        self.actor = actor
        self.rig = actor["rig"]
        self.root = self.rig["root"]
        self.pelvis = IKPelvisCompensationEngine(actor)

        bpy.context.view_layer.update()

        self.root_rest = self.root.matrix_world.copy()

        self.ankle_rest = {}
        self.sole_points = {}

        for side in self.SIDES:

            ankle = self.pelvis.ik.joints[side]["Ankle"]

            self.ankle_rest[side] = ankle.matrix_world.copy()

            sole = actor["objects"][f"{side}_Advanced_Sole"]

            evaluated = sole.evaluated_get(
                bpy.context.evaluated_depsgraph_get()
            )

            inverse = ankle.matrix_world.inverted()

            self.sole_points[side] = [
                inverse @ evaluated.matrix_world @ vertex.co
                for vertex in evaluated.data.vertices
            ]

        self.ground_height = (
            min(
                (self.ankle_rest[side] @ point).z
                for side in self.SIDES
                for point in self.sole_points[side]
            )
            if ground_height is None
            else float(ground_height)
        )

        if not math.isfinite(self.ground_height):
            raise ValueError("Invalid ground height")

        left = self.ankle_rest["Left"].translation
        right = self.ankle_rest["Right"].translation

        self.center = (left + right) * 0.5

        self.stance_width = math.hypot(
            right.x - left.x,
            right.y - left.y
        )

        if self.stance_width <= self.TOLERANCE:
            raise ValueError("Invalid stance width")

        if type(personality_movement) is not bool:
            raise ValueError(
                "Invalid personality movement flag"
            )

        self.personality_motion = (
            PersonalityTurningMotionEngine(
                actor["character_id"]
            )
            if personality_movement
            else None
        )

        if emotional_clock is not None:

            if not isinstance(
                emotional_clock, EmotionalTurningClock
            ):
                raise TypeError("Invalid emotional turning clock")

            if abs(emotional_clock.duration - duration) > 1e-8:
                raise ValueError("Emotional turning duration mismatch")

        self.emotional_clock = emotional_clock

        if emotional_upper_body is not None:

            if not isinstance(
                emotional_upper_body,
                EmotionalTurningUpperBodyEngine
            ):
                raise TypeError("Invalid emotional upper body engine")

            if abs(
                emotional_upper_body.duration - duration
            ) > 1e-8:
                raise ValueError("Upper body duration mismatch")

        self.emotional_upper_body = emotional_upper_body

        baseline_bias = (
            self.personality_motion.bias
            if self.personality_motion is not None
            else 0.0
        )

        self.emotional_step_timing = (
            emotional_clock is not None
            and any(
                abs(bias - baseline_bias) > 1e-12
                for bias in emotional_clock.biases
            )
        )

        self.turn = TurningMotionEngine(
            start_heading=0.0,
            target_heading=angle,
            duration=duration,
            direction="left" if angle >= 0 else "right",
            personality_motion=(
                emotional_clock
                if emotional_clock is not None
                else self.personality_motion
            )
        )

        self.feet = TurningFootPlacementEngine(
            self.turn,
            stance_width=self.stance_width,
            lift_height=0.08,
            maximum_step_angle=45.0,
            emotional_step_timing=self.emotional_step_timing,
            baseline_bias=baseline_bias
        )

        torso_strength = 1.0

        if self.personality_motion is not None:

            movement_profile = (
                self.personality_motion.profile.evaluate()
            )

            torso_strength = movement_profile[
                "turning_motion_scale"
            ]

        self.body = TurningBodyCoordinationEngine(
            self.feet,
            personality_torso_strength=torso_strength,
            emotional_upper_body=self.emotional_upper_body
        )

        head_strength = 1.0

        if self.personality_motion is not None:

            from personality_orientation_engine import (
                PersonalityOrientationEngine
            )

            profile = self.personality_motion.profile.profile

            head_strength = (
                PersonalityOrientationEngine.PROFILES[
                    profile.type
                ][0]
                * profile.head_motion_intensity
            )

            if not profile.enabled("head_motion"):

                head_strength = 0.0

        self.head = TurningHeadAnticipationEngine(
            self.body,
            personality_strength=head_strength
        )

        self.controllers = [
            self.root,
            self.pelvis.upper_pelvis,
            self.pelvis.lower_pelvis,
            self.rig["torso"],
            self.rig["head"],
            *[
                obj
                for joints in self.pelvis.ik.joints.values()
                for obj in joints.values()
            ]
        ]

        self.rest = self.capture_baseline()

    def capture_baseline(self):

        return {
            obj.name: obj.matrix_basis.copy()
            for obj in self.controllers
        }

    def restore_baseline(self, baseline):

        for obj in self.controllers:

            obj.matrix_basis = baseline[obj.name].copy()

        bpy.context.view_layer.update()

    @staticmethod
    def matrix_error(a, b):

        return max(
            abs(a[r][c] - b[r][c])
            for r in range(4)
            for c in range(4)
        )

    def foot_target(self, side, foot):

        original = self.ankle_rest[side]

        heading = math.radians(
            foot["unwrapped_heading_degrees"]
        )

        rotation = Matrix.Rotation(
            heading,
            4,
            "Z"
        )

        target = rotation @ original

        offset = original.translation - self.center

        target.translation = (
            self.center + rotation.to_3x3() @ offset
        )

        lowest = min(
            (target @ point).z
            for point in self.sole_points[side]
        )

        target.translation.z += (
            self.ground_height
            + foot["lift_height"]
            - lowest
        )

        return target

    def initial_foot_target(self, side):

        return self.ankle_rest[side].copy()

    def sole_clearance(self, side):

        sole = self.actor["objects"][
            f"{side}_Advanced_Sole"
        ]

        evaluated = sole.evaluated_get(
            bpy.context.evaluated_depsgraph_get()
        )

        return min(
            (evaluated.matrix_world @ vertex.co).z
            for vertex in evaluated.data.vertices
        ) - self.ground_height

    def evaluate(self, elapsed):

        head = self.head.evaluate(elapsed)
        body = head["body"]
        motion = body["motion"]

        heading = body["pelvis_heading_radians"]

        rotation = Matrix.Rotation(
            heading,
            4,
            "Z"
        )

        root_target = rotation @ self.root_rest

        root_offset = (
            self.root_rest.translation - self.center
        )

        root_target.translation = (
            self.center
            + rotation.to_3x3() @ root_offset
        )

        targets = {
            side: (
                self.initial_foot_target(side)
                if elapsed == 0.0
                else self.foot_target(
                    side,
                    body["feet"][side]
                )
            )
            for side in self.SIDES
        }

        return {
            "motion": motion,
            "body": body,
            "head": head,
            "root_target": root_target,
            "targets": targets
        }

    def apply(
        self,
        elapsed,
        baseline=None,
        dt=1.0 / 30.0,
        head_weight=1.0,
        torso_weight=1.0
    ):

        for weight in (head_weight, torso_weight):

            if not math.isfinite(weight) or not 0 <= weight <= 1:
                raise ValueError("Invalid overlay weight")

        original = self.capture_baseline()

        try:

            self.restore_baseline(
                self.rest if baseline is None else baseline
            )

            data = self.evaluate(elapsed)

            body = data["body"]
            head = data["head"]

            self.root.matrix_world = data["root_target"]

            bpy.context.view_layer.update()

            translation = Vector(
                body["pelvis_translation"]
            )

            for obj in (
                self.pelvis.upper_pelvis,
                self.pelvis.lower_pelvis
            ):

                obj.location += self.pelvis.local_offset(
                    obj,
                    translation
                )

                obj.rotation_euler.y += (
                    body["pelvis_tilt_radians"]
                )

            self.rig["torso"].rotation_euler.z += (
                body["torso_twist_radians"] * torso_weight
            )

            self.rig["head"].rotation_euler.z += (
                head["head_yaw_radians"] * head_weight
            )

            self.rig["head"].rotation_euler.x += (
                head["head_pitch_radians"] * head_weight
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
                    f"Unreachable turning target: "
                    f"{result['maximum_target_error']}"
                )

            maximum_target_error = 0.0
            maximum_penetration = 0.0
            maximum_rotation_error = 0.0
            maximum_length_error = 0.0

            clearances = {}

            for side in self.SIDES:

                leg = result["legs"][side]

                ankle = self.pelvis.ik.joints[side]["Ankle"]

                target_error = (
                    ankle.matrix_world.translation
                    - data["targets"][side].translation
                ).length

                clearance = self.sole_clearance(side)

                expected = body["feet"][side]["lift_height"]

                if abs(clearance - expected) > self.TOLERANCE:

                    raise RuntimeError(
                        f"Turning clearance mismatch: "
                        f"{side}, {clearance}, {expected}"
                    )

                if target_error > self.TOLERANCE:
                    raise RuntimeError("Turning target mismatch")

                if leg["rotation_error"] > 0.001:
                    raise RuntimeError("Turning rotation mismatch")

                clearances[side] = clearance

                maximum_target_error = max(
                    maximum_target_error,
                    target_error
                )

                maximum_penetration = max(
                    maximum_penetration,
                    max(0.0, -clearance)
                )

                maximum_rotation_error = max(
                    maximum_rotation_error,
                    leg["rotation_error"]
                )

                maximum_length_error = max(
                    maximum_length_error,
                    leg["upper_length_error"],
                    leg["lower_length_error"]
                )

            root_error = self.matrix_error(
                self.root.matrix_world,
                data["root_target"]
            )

            if root_error > self.TOLERANCE:
                raise RuntimeError("Turning root mismatch")

            return {
                "data": data,
                "ik": result,
                "clearances": clearances,
                "maximum_target_error": maximum_target_error,
                "maximum_penetration": maximum_penetration,
                "maximum_rotation_error": maximum_rotation_error,
                "maximum_length_error": maximum_length_error,
                "root_error": root_error,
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
                    raise RuntimeError("Turning keyframe failed")

                count += 1

        return count

    def statistics(self):

        return {
            "character": self.actor["character_id"],
            "turn_angle": self.turn.angle,
            "duration": self.turn.duration,
            "stance_width": self.stance_width,
            "ground_height": self.ground_height,
            "controllers": len(self.controllers),
            "physical_leg_ik": True,
            "world_space_foot_targets": True,
            "pelvis_compensation": True,
            "head_anticipation": True,
            "torso_coordination": True
        }
