
import bpy
import math

from mathutils import Matrix


TOLERANCE = 0.0001


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


class GazeControllerEngine:

    SIDES = ("Left", "Right")

    COMPONENTS = (
        "Eye_Iris",
        "Pupil",
        "Eye_Highlight"
    )

    def __init__(self, scene, rig, face, actor=None):

        self.scene = scene
        self.rig = rig
        self.face = face
        self.actor = actor

        self.controls = {}
        self.components = {}
        self.restoration_error = 0.0

        self.build()

    def get_object(self, name):

        if self.actor is not None:

            obj = self.actor["objects"].get(name)

        else:

            obj = self.scene.objects.get(name)

        if obj is None:

            raise RuntimeError(
                f"Missing eye object: {name}"
            )

        return obj

    def build(self):

        bpy.context.view_layer.update()

        original = {
            obj.name: obj.matrix_world.copy()
            for obj in self.rig["objects"]
        }

        plans = {}

        for side in self.SIDES:

            parent = self.face["eyes"][side]["controller"]

            name = f"Gaze_{side}_Controller"

            if self.actor is not None:

                name = (
                    self.actor["actor_id"]
                    + "__" + name
                )

            if bpy.data.objects.get(name) is not None:

                raise RuntimeError(
                    f"Gaze controller already exists: {name}"
                )

            components = [
                self.get_object(f"{side}_{suffix}")
                for suffix in self.COMPONENTS
            ]

            for obj in components:

                if obj.parent != parent:

                    raise RuntimeError(
                        f"Unexpected parent: {obj.name}"
                    )

            plans[side] = (
                parent, name, components
            )

        for side, plan in plans.items():

            parent, name, components = plan

            controller = bpy.data.objects.new(
                name, None
            )

            if self.actor is not None:

                collection = self.actor["collection"]

                controller["actor_id"] = (
                    self.actor["actor_id"]
                )

            else:

                collection = parent.users_collection[0]

            collection.objects.link(controller)

            controller.empty_display_type = "ARROWS"

            controller.empty_display_size = 0.08

            controller.parent = parent

            controller.matrix_parent_inverse = (
                Matrix.Identity(4)
            )

            controller.matrix_basis = (
                Matrix.Identity(4)
            )

            controller.rotation_mode = "XYZ"

            bpy.context.view_layer.update()

            for obj in components:

                world = obj.matrix_world.copy()

                obj.parent = controller

                obj.matrix_world = world

            self.controls[side] = controller

            self.components[side] = components

            if self.actor is not None:

                self.actor["controllers"].append(
                    controller
                )

        bpy.context.view_layer.update()

        self.restoration_error = max(
            matrix_error(
                original[obj.name],
                obj.matrix_world
            )
            for obj in self.rig["objects"]
        )

        if self.restoration_error > TOLERANCE:

            raise RuntimeError(
                "Gaze rig changed neutral geometry"
            )

        self.rig["gaze"] = self.controls

        print("GAZE CONTROLLERS:", len(self.controls))
        print("ATTACHED COMPONENTS:", 6)
        print("REST POSE ERROR:", self.restoration_error)

    def set_rotation(self, side, yaw=0.0, pitch=0.0):

        if side not in self.controls:

            raise ValueError(
                f"Invalid eye side: {side}"
            )

        if not all(
            math.isfinite(value)
            for value in (yaw, pitch)
        ):

            raise ValueError(
                "Invalid gaze rotation"
            )

        # Conservative provisional limits.
        yaw = max(-12.0, min(12.0, yaw))
        pitch = max(-8.0, min(8.0, pitch))

        self.controls[side].rotation_euler = (
            math.radians(-pitch),
            0.0,
            math.radians(yaw)
        )

        bpy.context.view_layer.update()

    def apply(self, yaw=0.0, pitch=0.0):

        for side in self.SIDES:

            self.set_rotation(
                side, yaw, pitch
            )

    def reset(self):

        self.apply(0.0, 0.0)

    def keyframe(self, frame):

        for controller in self.controls.values():

            controller.keyframe_insert(
                data_path="rotation_euler",
                frame=frame
            )

    def statistics(self):

        return {
            "controllers": len(self.controls),
            "attached_components": sum(
                len(objects)
                for objects in self.components.values()
            ),
            "restoration_error":
                self.restoration_error,
            "independent_eyes": True
        }
