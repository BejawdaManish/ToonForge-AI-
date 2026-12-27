import bpy


class ArmProportionMeasurementEngine:

    PROFILE_VERSION = 1
    SIDES = ("Left", "Right")

    @staticmethod
    def require(collection, suffix):

        matches = [
            obj for obj in collection.all_objects
            if obj.name.endswith(suffix)
        ]

        if len(matches) != 1:
            raise ValueError(
                f"Expected one {suffix}, found {len(matches)}"
            )

        return matches[0]

    @staticmethod
    def is_descendant(obj, parent):

        current = obj.parent

        while current is not None:

            if current == parent:
                return True

            current = current.parent

        return False

    @classmethod
    def measure(cls, collection):

        bpy.context.view_layer.update()

        arms = {}

        for side in cls.SIDES:

            shoulder = cls.require(
                collection,
                f"Gesture_{side}_Shoulder"
            )

            elbow = cls.require(
                collection,
                f"Gesture_{side}_Elbow"
            )

            wrist = cls.require(
                collection,
                f"Gesture_{side}_Wrist"
            )

            palm = cls.require(
                collection,
                f"{side}_AdvancedHand_Palm"
            )

            if not cls.is_descendant(elbow, shoulder):
                raise ValueError("Invalid elbow hierarchy")

            if not cls.is_descendant(wrist, elbow):
                raise ValueError("Invalid wrist hierarchy")

            if not cls.is_descendant(palm, wrist):
                raise ValueError("Invalid palm hierarchy")

            s = shoulder.matrix_world.translation.copy()
            e = elbow.matrix_world.translation.copy()
            w = wrist.matrix_world.translation.copy()
            p = palm.matrix_world.translation.copy()

            upper = (e - s).length
            forearm = (w - e).length

            if min(upper, forearm) <= 0.000001:
                raise ValueError("Invalid arm proportions")

            palm_offset = (
                wrist.matrix_world.inverted() @ p
            )

            arms[side] = {
                "shoulder": list(s),
                "elbow": list(e),
                "wrist": list(w),
                "palm": list(p),
                "upper_arm_length": upper,
                "forearm_length": forearm,
                "maximum_wrist_reach": upper + forearm,
                "minimum_wrist_reach": abs(
                    upper - forearm
                ),
                "palm_dimensions": list(palm.dimensions),
                "wrist_to_palm_distance": (p - w).length,
                "palm_local_offset": list(palm_offset),
                "palm_attached": True
            }

        return {
            "profile_version": cls.PROFILE_VERSION,
            "actor": collection.name,
            "arms": arms,
            "geometry_modified": False,
            "failed": 0
        }
