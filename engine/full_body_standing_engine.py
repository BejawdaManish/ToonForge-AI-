import bpy
import math

from mathutils import Vector

from personality_standing_engine import (
    PersonalityStandingEngine
)

from lower_body_standing_engine import (
    LowerBodyStandingEngine
)


class FullBodyStandingEngine:

    def __init__(self, actor):

        self.actor = actor

        self.upper = PersonalityStandingEngine(
            actor["rig"],
            actor["character_id"]
        )

        self.lower = LowerBodyStandingEngine(
            actor["leg_rig"],
            self.upper.profile["personality"]
        )

        self.root = actor["rig"]["root"]

        self.root_rest = self.root.matrix_basis.copy()

        self.soles = {}

        for side in ("Left", "Right"):

            name = f"{side}_Advanced_Sole"

            obj = actor["objects"].get(name)

            if obj is None:
                raise RuntimeError(
                    f"Missing advanced sole: {name}"
                )

            self.soles[side] = obj

        bpy.context.view_layer.update()

        self.ground_rest = self.ground_heights()

    @staticmethod
    def minimum_z(obj):

        depsgraph = bpy.context.evaluated_depsgraph_get()

        evaluated = obj.evaluated_get(depsgraph)

        return min(
            (evaluated.matrix_world @ vertex.co).z
            for vertex in evaluated.data.vertices
        )

    def ground_heights(self):

        return {
            side: self.minimum_z(obj)
            for side, obj in self.soles.items()
        }

    def apply(self, strength=1.0, direction=1.0):

        if not all(
            math.isfinite(v)
            for v in (strength, direction)
        ):
            raise ValueError("Invalid standing parameters")

        self.root.matrix_basis = self.root_rest.copy()

        self.lower.reset()

        upper = self.upper.apply(
            intensity=strength,
            direction=direction
        )

        lower = self.lower.apply(
            strength=strength,
            direction=direction
        )

        bpy.context.view_layer.update()

        heights = self.ground_heights()

        offsets = {
            side: self.ground_rest[side] - heights[side]
            for side in self.soles
        }

        correction = max(offsets.values())

        world = self.root.matrix_world.copy()

        world.translation += Vector(
            (0.0, 0.0, correction)
        )

        self.root.matrix_world = world

        bpy.context.view_layer.update()

        final_heights = self.ground_heights()

        errors = {
            side: (
                final_heights[side] -
                self.ground_rest[side]
            )
            for side in self.soles
        }

        return {
            "upper_body": upper,
            "lower_body": lower,
            "root_correction": correction,
            "ground_errors": errors,
            "maximum_ground_error": max(
                abs(v) for v in errors.values()
            )
        }

    def keyframe(self, frame):

        for obj in self.upper.engine.controls:

            obj.keyframe_insert(
                data_path="rotation_euler",
                frame=frame
            )

        self.lower.keyframe(frame)

        self.root.keyframe_insert(
            data_path="location",
            frame=frame
        )

    def reset(self):

        self.root.matrix_basis = self.root_rest.copy()

        self.upper.engine.reset()

        self.lower.reset()

        bpy.context.view_layer.update()

    def statistics(self):

        return {
            "character": self.actor["character_id"],
            "personality": self.upper.profile["personality"],
            "upper_controllers": 6,
            "lower_controllers": 7,
            "root_controllers": 1,
            "ground_height_compensation": True
        }
