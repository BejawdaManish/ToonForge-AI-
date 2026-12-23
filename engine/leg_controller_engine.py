import bpy
import math

from mathutils import Vector


class LegControllerEngine:

    def __init__(self, scene, actor=None):

        self.scene = scene
        self.actor = actor

        self.objects = (
            scene.objects
            if actor is None
            else actor["objects"]
        )

        self.prefix = (
            ""
            if actor is None
            else f'{actor["actor_id"]}__'
        )
        self.controllers = {}
        self.rest = {}

        self.root = scene.objects.get(
            self.prefix + "Root_Controller"
        )

        if self.root is None:
            raise RuntimeError("Root controller missing")

        self.build()

    @staticmethod
    def attach(obj, parent):

        bpy.context.view_layer.update()

        world = obj.matrix_world.copy()

        obj.parent = parent
        obj.matrix_parent_inverse = (
            parent.matrix_world.inverted()
        )

        obj.matrix_world = world

        bpy.context.view_layer.update()

    def create_controller(self, name, position, parent):

        if self.scene.objects.get(self.prefix + name):
            raise RuntimeError(
                f"Controller already exists: {name}"
            )

        obj = bpy.data.objects.new(
            self.prefix + name, None
        )

        collection = (
            self.scene.collection
            if self.actor is None
            else self.actor["collection"]
        )

        collection.objects.link(obj)

        if self.actor is not None:
            obj["actor_id"] = self.actor["actor_id"]

        obj.empty_display_type = "PLAIN_AXES"
        obj.empty_display_size = 0.12
        obj.rotation_mode = "XYZ"

        obj.location = position

        self.attach(obj, parent)

        obj["leg_controller"] = True

        self.controllers[name] = obj

        self.rest[name] = obj.matrix_basis.copy()

        return obj

    def require(self, name):

        obj = self.objects.get(name)

        if obj is None:
            raise RuntimeError(f"Missing object: {name}")

        return obj

    def build(self):

        waist = self.require("Body_Waist")

        pelvis = self.create_controller(
            "Leg_Pelvis_Controller",
            waist.matrix_world.translation.copy(),
            self.root
        )

        self.attach(waist, pelvis)

        for side in ("Left", "Right"):

            thigh = self.require(f"{side}_Thigh")
            calf = self.require(f"{side}_Calf")
            knee = self.require(f"{side}_Knee")

            shoe = self.require(f"{side}_Shoe")
            sole = self.require(f"{side}_Shoe_Sole")

            hip_position = (
                thigh.matrix_world.translation.copy()
            )

            knee_position = (
                knee.matrix_world.translation.copy()
            )

            ankle_position = (
                calf.matrix_world @ Vector((
                    0.0,
                    0.0,
                    -float(calf["segment_length"])
                ))
            )

            hip = self.create_controller(
                f"{side}_Hip_Controller",
                hip_position,
                pelvis
            )

            knee_control = self.create_controller(
                f"{side}_Knee_Controller",
                knee_position,
                hip
            )

            ankle = self.create_controller(
                f"{side}_Ankle_Controller",
                ankle_position,
                knee_control
            )

            self.attach(thigh, hip)
            self.attach(knee, knee_control)
            self.attach(calf, knee_control)

            self.attach(shoe, ankle)
            self.attach(sole, ankle)

            advanced_shoe = self.objects.get(
                f"{side}_Advanced_Shoe"
            )

            advanced_sole = self.objects.get(
                f"{side}_Advanced_Sole"
            )

            if (advanced_shoe is None) != (advanced_sole is None):
                raise RuntimeError(
                    f"Incomplete advanced footwear: {side}"
                )

            if advanced_shoe is not None:

                self.attach(advanced_shoe, ankle)
                self.attach(advanced_sole, ankle)

                print("ADVANCED FOOTWEAR ATTACHED:", side)

        bpy.context.view_layer.update()

    def reset(self):

        for name, obj in self.controllers.items():

            obj.matrix_basis = self.rest[name].copy()

        bpy.context.view_layer.update()

    def apply_pose(
        self,
        side,
        hip=0.0,
        knee=0.0,
        ankle=0.0
    ):

        if side not in ("Left", "Right"):
            raise ValueError("Invalid leg side")

        settings = (
            ("Hip", hip, -90.0, 90.0),
            ("Knee", knee, 0.0, 135.0),
            ("Ankle", ankle, -45.0, 45.0)
        )

        for joint, angle, minimum, maximum in settings:

            if not math.isfinite(angle):
                raise ValueError("Invalid joint angle")

            angle = max(minimum, min(maximum, angle))

            name = f"{side}_{joint}_Controller"

            obj = self.controllers[name]

            obj.matrix_basis = self.rest[name].copy()

            obj.rotation_euler.x += math.radians(angle)

        bpy.context.view_layer.update()

    def keyframe(self, frame):

        for obj in self.controllers.values():

            obj.keyframe_insert(
                data_path="rotation_euler",
                frame=frame
            )

            obj.keyframe_insert(
                data_path="location",
                frame=frame
            )

    def statistics(self):

        return {
            "controllers": len(self.controllers),
            "pelvis": 1,
            "hips": 2,
            "knees": 2,
            "ankles": 2
        }


def initialize_actor_legs(scene, actor):

    from adaptive_leg_fitting_engine import fit_leg

    if "leg_rig" in actor:
        return actor["leg_rig"]

    for side in ("Left", "Right"):

        fit_leg(
            scene,
            actor["character_id"],
            side,
            actor=actor
        )

    import os

    if (
        os.getenv("TOONFORGE_ADVANCED_FOOTWEAR") == "1"
        or os.getenv("TOONFORGE_ADVANCED_BODY") == "1"
    ):

        from adaptive_footwear_fitting_engine import fit_footwear

        for side in ("Left", "Right"):

            fit_footwear(
                scene,
                actor["character_id"],
                side,
                actor=actor
            )

        print("ADVANCED FOOTWEAR ACTOR:", actor["actor_id"])

    engine = LegControllerEngine(
        scene,
        actor=actor
    )

    actor["leg_rig"] = engine

    print("ADVANCED LEG ACTOR:", actor["actor_id"])
    print("LEG CONTROLLERS:", len(engine.controllers))

    return engine
