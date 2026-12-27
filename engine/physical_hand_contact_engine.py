import bpy

from mathutils import Vector

from arm_proportion_measurement_engine import (
    ArmProportionMeasurementEngine
)

from universal_arm_ik_engine import (
    UniversalArmIKEngine
)

from object_reachability_engine import (
    ObjectReachabilityEngine
)


class PhysicalHandContactEngine:

    PROFILE_VERSION = 1

    CONTACT_CLEARANCE = .002
    TOLERANCE = .0001

    @staticmethod
    def mesh_points(obj):

        depsgraph = (
            bpy.context.evaluated_depsgraph_get()
        )

        evaluated = obj.evaluated_get(depsgraph)

        mesh = evaluated.to_mesh()

        try:

            points = [
                evaluated.matrix_world @ vertex.co
                for vertex in mesh.vertices
            ]

            if not points:
                raise ValueError("Empty contact mesh")

            return points

        finally:

            evaluated.to_mesh_clear()

    @classmethod
    def contact_geometry(cls, palm):

        points = cls.mesh_points(palm)

        center = sum(
            points, Vector((0, 0, 0))
        ) / len(points)

        minimum = Vector(tuple(
            min(p[i] for p in points)
            for i in range(3)
        ))

        maximum = Vector(tuple(
            max(p[i] for p in points)
            for i in range(3)
        ))

        return {
            "center": center,
            "minimum": minimum,
            "maximum": maximum,
            "vertices": len(points)
        }

    @classmethod
    def apply(
        cls,
        collection,
        side,
        surface,
        contact_position=None
    ):

        if "touch" not in surface["actions"]:
            raise ValueError("Unsupported contact surface")

        if side not in ("Left", "Right"):
            raise ValueError("Invalid hand side")

        engine = UniversalArmIKEngine(collection)

        joints = engine.joints[side]

        wrist = joints["Wrist"]

        palm = ArmProportionMeasurementEngine.require(
            collection,
            f"{side}_AdvancedHand_Palm"
        )

        bounds = surface["bounds"]

        position = Vector(
            ObjectReachabilityEngine.vector(
                contact_position
                if contact_position is not None
                else surface["position"]
            )
        )

        position.z = surface["height"]

        for axis in (0, 1):

            if not (
                bounds["min"][axis]
                <= position[axis]
                <= bounds["max"][axis]
            ):
                raise ValueError(
                    "Contact outside surface"
                )

        original = {
            name: obj.matrix_basis.copy()
            for name, obj in joints.items()
        }

        try:

            # Align the palm thickness axis vertically.
            normal = (
                palm.matrix_world.to_3x3()
                @ Vector((0, 1, 0))
            ).normalized()

            vertical = Vector((0, 0, 1))

            if normal.dot(vertical) < 0:

                vertical.negate()

            engine.rotate_world(
                wrist,
                normal.rotation_difference(vertical)
            )

            geometry = cls.contact_geometry(palm)

            offset = (
                geometry["center"]
                - wrist.matrix_world.translation
            )

            bottom_offset = (
                geometry["minimum"].z
                - wrist.matrix_world.translation.z
            )

            target = Vector((
                position.x - offset.x,
                position.y - offset.y,
                position.z
                + cls.CONTACT_CLEARANCE
                - bottom_offset
            ))

            report = engine.solve(
                side,
                target,
                preserve_wrist_orientation=True
            )

            if not report["reachable"]:

                for name, obj in joints.items():

                    obj.matrix_basis = original[name]

                bpy.context.view_layer.update()

                return {
                    "actor": collection.name,
                    "side": side,
                    "reachable": False,
                    "reason": report["reason"]
                }

            geometry = cls.contact_geometry(palm)

            clearance = (
                geometry["minimum"].z
                - position.z
            )

            contact_error = abs(
                clearance - cls.CONTACT_CLEARANCE
            )

            horizontal_error = (
                Vector((
                    geometry["center"].x,
                    geometry["center"].y
                ))
                - Vector((
                    position.x,
                    position.y
                ))
            ).length

            footprint_inside = all(
                geometry["minimum"][axis]
                >= bounds["min"][axis] - cls.TOLERANCE
                and
                geometry["maximum"][axis]
                <= bounds["max"][axis] + cls.TOLERANCE
                for axis in (0, 1)
            )

            if (
                contact_error > cls.TOLERANCE
                or horizontal_error > cls.TOLERANCE
                or not footprint_inside
            ):

                raise RuntimeError(
                    "Palm contact validation failed"
                )

            return {
                "profile_version": cls.PROFILE_VERSION,
                "actor": collection.name,
                "side": side,
                "surface": surface["target"],
                "reachable": True,
                "contact_position": list(position),
                "palm_center": list(
                    geometry["center"]
                ),
                "clearance": clearance,
                "contact_error": contact_error,
                "horizontal_error": horizontal_error,
                "footprint_inside": footprint_inside,
                "vertices_checked": geometry["vertices"],
                "ik": report,
                "failed": 0
            }

        except Exception:

            for name, obj in joints.items():

                obj.matrix_basis = original[name]

            bpy.context.view_layer.update()

            raise
