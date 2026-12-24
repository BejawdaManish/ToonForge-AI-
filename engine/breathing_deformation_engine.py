import bpy
import math

from mathutils import Vector

from chest_breathing_engine import ChestBreathingEngine
from abdominal_breathing_engine import AbdominalBreathingEngine
from idle_overlay_engine import IdleOverlayEngine


class BreathingDeformationEngine:

    CHEST_KEY = "TF_Chest_Breathing"
    ABDOMEN_KEY = "TF_Abdominal_Breathing"

    def __init__(self, actor):

        if not actor.get("full_body_assembled"):
            raise RuntimeError("Advanced body required")

        self.actor = actor
        self.rig = actor["rig"]
        self.torso = self.rig["torso"]

        self.objects = [
            actor["objects"]["Body"],
            actor["objects"]["Body_Outline"]
        ]

        self.keys = {}
        self.shoulders = {}

        for side in ("Left", "Right"):

            matches = [
                obj for obj in self.rig["arms"].values()
                if side.lower() in obj.name.lower()
            ]

            if len(matches) != 1:
                raise RuntimeError("Invalid shoulder rig")

            self.shoulders[side] = matches[0]

        bpy.context.view_layer.update()

        inverse = self.torso.matrix_world.inverted()

        body = self.objects[0]

        points = [
            inverse @ body.matrix_world @ v.co
            for v in body.data.vertices
        ]

        self.minimum = Vector([
            min(v[i] for v in points)
            for i in range(3)
        ])

        self.maximum = Vector([
            max(v[i] for v in points)
            for i in range(3)
        ])

        self.height = (
            self.maximum.z - self.minimum.z
        )

        if self.height <= 1e-6:
            raise RuntimeError("Invalid torso height")

        self.center = (
            self.minimum + self.maximum
        ) * 0.5

        for obj in self.objects:

            if obj.type != "MESH":
                raise RuntimeError("Expected torso mesh")

            if obj.data.shape_keys is not None:
                raise RuntimeError(
                    f"Existing shape keys: {obj.name}"
                )

        for obj in self.objects:

            self.build_shape_keys(obj)

        bpy.context.view_layer.update()

    @staticmethod
    def region_weight(height, lower, upper):

        if height <= lower or height >= upper:
            return 0.0

        progress = (
            (height - lower) / (upper - lower)
        )

        return math.sin(math.pi * progress) ** 2

    def build_shape_keys(self, obj):

        if obj.data.users > 1:
            obj.data = obj.data.copy()

        basis = obj.shape_key_add(
            name="Basis",
            from_mix=False
        )

        chest = obj.shape_key_add(
            name=self.CHEST_KEY,
            from_mix=False
        )

        abdomen = obj.shape_key_add(
            name=self.ABDOMEN_KEY,
            from_mix=False
        )

        transform = (
            self.torso.matrix_world.inverted()
            @ obj.matrix_world
        )

        inverse = transform.inverted()

        for index, vertex in enumerate(basis.data):

            point = transform @ vertex.co

            height = (
                (point.z - self.minimum.z)
                / self.height
            )

            chest_weight = self.region_weight(
                height, 0.30, 0.90
            )

            abdomen_weight = self.region_weight(
                height, 0.05, 0.55
            )

            chest_point = point.copy()

            chest_point.x += (
                (point.x - self.center.x)
                * ChestBreathingEngine.MAXIMUM_WIDTH_EXPANSION
                * chest_weight
            )

            chest_point.y += (
                (point.y - self.center.y)
                * ChestBreathingEngine.MAXIMUM_DEPTH_EXPANSION
                * chest_weight
            )

            chest_point.z += (
                self.height
                * ChestBreathingEngine.MAXIMUM_HEIGHT_EXPANSION
                * chest_weight
            )

            abdomen_point = point.copy()

            abdomen_point.x += (
                (point.x - self.center.x)
                * AbdominalBreathingEngine.MAXIMUM_WIDTH_EXPANSION
                * abdomen_weight
            )

            abdomen_point.y += (
                (point.y - self.center.y)
                * AbdominalBreathingEngine.MAXIMUM_DEPTH_EXPANSION
                * abdomen_weight
            )

            chest.data[index].co = (
                inverse @ chest_point
            )

            abdomen.data[index].co = (
                inverse @ abdomen_point
            )

        chest.slider_min = 0.0
        chest.slider_max = 1.0

        abdomen.slider_min = 0.0
        abdomen.slider_max = 1.0

        chest.value = 0.0
        abdomen.value = 0.0

        self.keys[obj.name] = {
            "chest": chest,
            "abdomen": abdomen
        }

        print(
            "BREATHING SHAPE KEYS:",
            obj.name,
            "VERTICES:",
            len(basis.data)
        )

    def capture_shoulders(self):

        return {
            side: tuple(obj.rotation_euler)
            for side, obj in self.shoulders.items()
        }

    def apply(
        self,
        result,
        baseline_shoulders
    ):

        chest_weight = result["chest"]["weight"]

        abdomen_weight = result["abdomen"]["expansion"]

        if not all(
            math.isfinite(v)
            and 0.0 <= v <= 1.0
            for v in (chest_weight, abdomen_weight)
        ):
            raise ValueError("Invalid deformation weight")

        for keys in self.keys.values():

            keys["chest"].value = chest_weight

            keys["abdomen"].value = abdomen_weight

        for side, obj in self.shoulders.items():

            offset = result["chest"][
                side.lower() + "_shoulder_rotation"
            ]

            obj.rotation_euler = (
                IdleOverlayEngine.blend_rotation(
                    baseline_shoulders[side],
                    offset
                )
            )

        bpy.context.view_layer.update()

        return {
            "chest_weight": chest_weight,
            "abdomen_weight": abdomen_weight
        }

    def keyframe(self, frame):

        count = 0

        for keys in self.keys.values():

            for key in keys.values():

                assert key.keyframe_insert(
                    data_path="value",
                    frame=frame
                )

                count += 1

        for obj in self.shoulders.values():

            assert obj.keyframe_insert(
                data_path="rotation_euler",
                frame=frame
            )

            count += 1

        return count

    def statistics(self):

        return {
            "deformed_meshes": len(self.objects),
            "breathing_shape_keys": len(self.objects) * 2,
            "shoulder_controllers": 2,
            "localized_deformation": True,
            "whole_torso_scaling": False,
            "clothing_deformation": False
        }
