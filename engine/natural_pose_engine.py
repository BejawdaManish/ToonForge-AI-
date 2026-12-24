import math
import bpy

SIDES = ("Left", "Right")

JOINT_LIMITS = {
    "arms": 1.40,
    "elbows": 2.10,
    "hands": 0.70
}


class NaturalPoseEngine:

    def __init__(self, rig):

        self.rig = rig

        self.controls = [
            *rig["arms"].values(),
            *rig["elbows"].values(),
            *rig["hands"].values()
        ]

        self.validate_rig()

    def validate_rig(self):

        if len(self.controls) != 6:
            raise RuntimeError(
                "Expected six arm controllers"
            )

        if len({obj.name for obj in self.controls}) != 6:
            raise RuntimeError(
                "Duplicate arm controllers"
            )

        for side in SIDES:

            shoulder = self.rig["arms"][side]
            elbow = self.rig["elbows"][side]
            wrist = self.rig["hands"][side]

            allowed_parents = [self.rig["root"]]

            for key in ("pelvis", "torso"):

                parent = self.rig.get(key)

                if parent is not None:
                    allowed_parents.append(parent)

            if shoulder.parent not in allowed_parents:

                raise RuntimeError(
                    f"Invalid shoulder hierarchy: "
                    f"{shoulder.name}, "
                    f"parent={shoulder.parent}"
                )

            ancestor = shoulder.parent
            visited = set()

            while ancestor is not None:

                if ancestor.name in visited:
                    raise RuntimeError("Cyclic shoulder hierarchy")

                visited.add(ancestor.name)

                if ancestor == self.rig["root"]:
                    break

                ancestor = ancestor.parent

            if ancestor != self.rig["root"]:
                raise RuntimeError(
                    "Shoulder disconnected from actor root"
                )

            if elbow.parent != shoulder:
                raise RuntimeError("Invalid elbow hierarchy")

            if wrist.parent != elbow:
                raise RuntimeError("Invalid wrist hierarchy")

            for obj in (shoulder, elbow, wrist):

                if obj.rotation_mode != "XYZ":
                    raise RuntimeError(
                        f"Unsupported rotation mode: {obj.name}"
                    )

    def reset(self):

        for obj in self.controls:
            obj.rotation_euler = (0, 0, 0)

        bpy.context.view_layer.update()

    def get_rest_pose(self, strength=1.0):

        if not math.isfinite(strength):
            raise ValueError("Invalid pose strength")

        strength = max(0.0, min(1.0, strength))

        pose = {}

        for side in SIDES:

            sign = -1 if side == "Left" else 1

            rotations = {
                "arms": (0, sign * 12, 0),
                "elbows": (0, sign * 8, 0),
                "hands": (0, -sign * 4, 0)
            }

            for group, degrees in rotations.items():

                obj = self.rig[group][side]

                pose[obj.name] = tuple(
                    math.radians(value) * strength
                    for value in degrees
                )

        return pose

    def apply(self, strength=1.0):

        pose = self.get_rest_pose(strength)

        for group, limit in JOINT_LIMITS.items():

            for side in SIDES:

                obj = self.rig[group][side]

                rotation = pose[obj.name]

                if not all(
                    math.isfinite(v) and abs(v) <= limit
                    for v in rotation
                ):
                    raise RuntimeError(
                        f"Invalid rotation: {obj.name}"
                    )

                obj.rotation_euler = rotation

        bpy.context.view_layer.update()

        return pose


    def get_standing_pose(self, strength=1.0, asymmetry=0.35):

        if not all(
            math.isfinite(v)
            for v in (strength, asymmetry)
        ):
            raise ValueError("Invalid standing pose parameters")

        strength = max(0.0, min(1.0, strength))
        asymmetry = max(-1.0, min(1.0, asymmetry))

        pose = {}

        for side in SIDES:

            sign = -1 if side == "Left" else 1
            variation = sign * asymmetry

            rotations = {
                "arms": (
                    2.0 + variation * 3.0,
                    sign * (9.0 + variation * 2.0),
                    variation * 2.0
                ),
                "elbows": (
                    -3.0 + variation * 2.0,
                    -sign * (9.0 + variation * 2.0),
                    0.0
                ),
                "hands": (
                    2.0,
                    -sign * 4.0,
                    variation * 2.0
                )
            }

            for group, degrees in rotations.items():

                obj = self.rig[group][side]

                pose[obj.name] = tuple(
                    math.radians(value) * strength
                    for value in degrees
                )

        return pose

    def apply_standing(self, strength=1.0, asymmetry=0.35):

        pose = self.get_standing_pose(
            strength,
            asymmetry
        )

        for group, limit in JOINT_LIMITS.items():

            for side in SIDES:

                obj = self.rig[group][side]
                rotation = pose[obj.name]

                if not all(
                    math.isfinite(v) and abs(v) <= limit
                    for v in rotation
                ):
                    raise RuntimeError(
                        f"Invalid standing rotation: {obj.name}"
                    )

                obj.rotation_euler = rotation

        bpy.context.view_layer.update()

        return pose

    def statistics(self):

        return {
            "controllers": len(self.controls),
            "shoulders": 2,
            "elbows": 2,
            "wrists": 2,
            "pose_type": "relaxed"
        }
