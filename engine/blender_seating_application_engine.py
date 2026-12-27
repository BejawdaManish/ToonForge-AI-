import bpy

from types import SimpleNamespace
from mathutils import Vector, Matrix

from advanced_leg_ik_engine import (
    AdvancedLegIKEngine
)


class BlenderSeatingApplicationEngine:

    PROFILE_VERSION = 1
    TOLERANCE = .0001

    @staticmethod
    def require(collection, suffix):

        matches = [
            obj for obj in collection.all_objects
            if obj.name.endswith(suffix)
        ]

        if len(matches) != 1:
            raise RuntimeError(
                f"Missing or ambiguous object: {suffix}"
            )

        return matches[0]

    @staticmethod
    def translate_world(obj, offset):

        matrix = obj.matrix_world.copy()

        matrix.translation += Vector(offset)

        obj.matrix_world = matrix

        bpy.context.view_layer.update()

    @classmethod
    def minimum_z(cls, obj):

        depsgraph = (
            bpy.context.evaluated_depsgraph_get()
        )

        evaluated = obj.evaluated_get(depsgraph)

        return min(
            (evaluated.matrix_world @ vertex.co).z
            for vertex in evaluated.data.vertices
        )

    @classmethod
    def apply(cls, collection, seat, contact):

        if not contact["pose"]["reachable"]:
            raise ValueError("Unreachable sitting pose")

        root = cls.require(
            collection, "Root_Controller"
        )

        upper_pelvis = cls.require(
            collection, "__Pelvis_Controller"
        )

        lower_pelvis = cls.require(
            collection, "Leg_Pelvis_Controller"
        )

        waist = cls.require(
            collection, "Body_Waist"
        )

        controllers = {}

        for side in ("Left", "Right"):

            for joint in ("Hip", "Knee", "Ankle"):

                name = f"{side}_{joint}_Controller"

                controllers[name] = cls.require(
                    collection, name
                )

        actor = {
            "leg_rig": SimpleNamespace(
                controllers=controllers
            )
        }

        modified = [
            root,
            upper_pelvis,
            lower_pelvis,
            *controllers.values()
        ]

        original = {
            obj.name: obj.matrix_basis.copy()
            for obj in modified
        }

        try:

            # Classroom chairs face negative Y.

            root.rotation_mode = "XYZ"
            root.rotation_euler = (0, 0, 0)

            bpy.context.view_layer.update()

            ik = AdvancedLegIKEngine(actor)

            left = controllers[
                "Left_Hip_Controller"
            ]

            right = controllers[
                "Right_Hip_Controller"
            ]

            hip_center = (
                left.matrix_world.translation
                + right.matrix_world.translation
            ) / 2

            seat_center = (
                seat.matrix_world.translation.copy()
            )

            desired_center = Vector((
                seat_center.x,
                seat_center.y,
                contact["world_hip_height"]
            ))

            horizontal = desired_center - hip_center
            horizontal.z = 0

            cls.translate_world(root, horizontal)

            hip_center = (
                left.matrix_world.translation
                + right.matrix_world.translation
            ) / 2

            vertical = Vector((
                0,
                0,
                desired_center.z - hip_center.z
            ))

            cls.translate_world(
                upper_pelvis, vertical
            )

            cls.translate_world(
                lower_pelvis, vertical
            )

            results = {}

            for side in ("Left", "Right"):

                leg = contact["pose"]["legs"][side]

                hip = controllers[
                    f"{side}_Hip_Controller"
                ]

                ankle = controllers[
                    f"{side}_Ankle_Controller"
                ]

                target = ankle.matrix_world.copy()

                target.translation = Vector((
                    hip.matrix_world.translation.x,
                    seat_center.y - leg["ankle"][0],
                    contact["ground_height"]
                    + leg["ankle"][1]
                ))

                result = ik.solve(side, target)

                if (
                    not result["reachable"]
                    or result["target_error"]
                    > cls.TOLERANCE
                ):

                    raise RuntimeError(
                        f"Seating IK failed: {side}"
                    )

                results[side] = result

            bpy.context.view_layer.update()

            waist_bottom = cls.minimum_z(waist)

            seat_top = max(
                (seat.matrix_world @ Vector(corner)).z
                for corner in seat.bound_box
            )

            clearance = waist_bottom - seat_top

            feet = {}

            for side in ("Left", "Right"):

                sole = cls.require(
                    collection,
                    f"{side}_Advanced_Sole"
                )

                feet[side] = (
                    cls.minimum_z(sole)
                    - contact["ground_height"]
                )

            return {
                "profile_version": cls.PROFILE_VERSION,
                "actor": collection.name,
                "seat": seat.name,
                "waist_clearance": clearance,
                "foot_clearances": feet,
                "pelvis_offset": tuple(vertical),
                "legs": results,
                "keyframes_created": 0,
                "failed": 0
            }

        except Exception:

            for obj in modified:

                obj.matrix_basis = original[obj.name]

            bpy.context.view_layer.update()

            raise
