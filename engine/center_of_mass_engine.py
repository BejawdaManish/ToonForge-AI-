import bpy
import math

from mathutils import Vector


BODY_MASS_WEIGHTS = {
    "head": 0.08,
    "torso": 0.50,
    "upper_arm": 0.027,
    "forearm": 0.016,
    "hand": 0.006,
    "thigh": 0.10,
    "calf": 0.0465,
    "foot": 0.0145
}


class CenterOfMassEngine:

    def __init__(self, actor):

        self.actor = actor
        self.root = actor["rig"]["root"]
        self.segments = self.resolve_segments()

    def resolve_segments(self):

        objects = self.actor["objects"]

        names = [
            ("Head", "head"),
            ("Body", "torso")
        ]

        for side in ("Left", "Right"):

            names.extend([
                (f"{side}_Upper_Arm", "upper_arm"),
                (f"{side}_Forearm", "forearm"),
                (f"{side}_Hand", "hand"),
                (f"{side}_Thigh", "thigh"),
                (f"{side}_Calf", "calf"),
                (f"{side}_Advanced_Sole", "foot")
            ])

        segments = []

        for name, category in names:

            obj = objects.get(name)

            if category == "hand":

                candidates = [
                    item
                    for item in self.actor["collection"].objects
                    if item.type == "MESH"
                    and side_matches(item, name)
                    and "palm" in item.name.lower()
                    and not item.hide_render
                ]

                if len(candidates) == 1:
                    obj = candidates[0]

            if obj is None or obj.type != "MESH":

                raise RuntimeError(
                    f"Missing mass segment: {name}"
                )

            segments.append({
                "name": name,
                "category": category,
                "object": obj,
                "mass": BODY_MASS_WEIGHTS[category]
            })

        return segments

    @staticmethod
    def segment_center(obj, depsgraph):

        evaluated = obj.evaluated_get(depsgraph)

        corners = [
            evaluated.matrix_world @ Vector(corner)
            for corner in evaluated.bound_box
        ]

        return sum(
            corners,
            Vector((0.0, 0.0, 0.0))
        ) / len(corners)

    def evaluate(self):

        bpy.context.view_layer.update()

        depsgraph = (
            bpy.context.evaluated_depsgraph_get()
        )

        weighted = Vector((0.0, 0.0, 0.0))

        total_mass = 0.0
        details = []

        for segment in self.segments:

            center = self.segment_center(
                segment["object"],
                depsgraph
            )

            mass = segment["mass"]

            weighted += center * mass
            total_mass += mass

            details.append({
                "name": segment["name"],
                "mass": mass,
                "center": tuple(center)
            })

        if total_mass <= 0.0:
            raise RuntimeError("Invalid total mass")

        center = weighted / total_mass

        local_center = (
            self.root.matrix_world.inverted()
            @ center
        )

        if not all(
            math.isfinite(v)
            for v in center
        ):
            raise RuntimeError("Invalid center of mass")

        return {
            "character": self.actor["character_id"],
            "world_center": tuple(center),
            "root_relative_center": tuple(local_center),
            "ground_projection": (
                center.x,
                center.y
            ),
            "total_mass": total_mass,
            "segments": details,
            "segment_count": len(details)
        }


def side_matches(obj, name):

    side = name.split("_")[0].lower()

    return side in obj.name.lower()
