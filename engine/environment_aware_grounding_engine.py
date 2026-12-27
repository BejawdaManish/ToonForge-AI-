import math
import bpy

from ground_detection_engine import (
    GroundDetectionEngine
)

from environment_surface_detection_engine import (
    EnvironmentSurfaceDetectionEngine
)


class EnvironmentAwareGroundingEngine:

    PROFILE_VERSION = 1

    CONTACT_TOLERANCE = .005

    MAX_CORRECTION = .15

    @classmethod
    def collect_ground(cls, scene):

        depsgraph = (
            bpy.context.evaluated_depsgraph_get()
        )

        surfaces = (
            EnvironmentSurfaceDetectionEngine.collect(
                scene,
                depsgraph
            )
        )

        objects = [
            scene.objects[item["object"]]
            for item in surfaces
            if item["walkable"]
        ]

        if not objects:

            raise RuntimeError(
                "No walkable ground meshes detected"
            )

        return GroundDetectionEngine(
            ground_objects=objects
        )

    @classmethod
    def collect_actor(cls, collection):

        objects = list(collection.all_objects)

        roots = [
            obj for obj in objects
            if obj.name.endswith("Root_Controller")
        ]

        if len(roots) != 1:

            raise RuntimeError(
                "Expected one actor root controller"
            )

        root = roots[0]

        soles = {}

        for side in ("Left", "Right"):

            matches = [
                obj for obj in objects
                if obj.name.endswith(
                    f"{side}_Advanced_Sole"
                )
                and obj.type == "MESH"
            ]

            if len(matches) != 1:

                raise RuntimeError(
                    f"Missing or ambiguous {side} sole"
                )

            sole = matches[0]

            parent = sole.parent

            while parent is not None and parent != root:

                parent = parent.parent

            if parent != root:

                raise RuntimeError(
                    "Sole is outside actor root hierarchy"
                )

            soles[side.lower()] = sole

        return root, soles

    @classmethod
    def inspect_sole(cls, sole, detector):

        depsgraph = (
            bpy.context.evaluated_depsgraph_get()
        )

        evaluated = sole.evaluated_get(
            depsgraph
        )

        vertices = [
            evaluated.matrix_world @ vertex.co
            for vertex in evaluated.data.vertices
        ]

        if not vertices:

            raise RuntimeError(
                "Empty sole geometry"
            )

        minimum = min(
            vertex.z for vertex in vertices
        )

        contact_vertices = [
            vertex for vertex in vertices
            if vertex.z <= minimum + .005
        ]

        contacts = []

        for vertex in contact_vertices:

            result = detector.detect(
                vertex,
                maximum_distance=2.0,
                upward_clearance=.15
            )

            if result["detected"]:

                contacts.append(result)

        if not contacts:

            return {
                "sole": sole.name,
                "detected": False,
                "minimum_z": minimum,
                "clearance": None,
                "state": "unsupported"
            }

        nearest = min(
            contacts,
            key=lambda item: item["clearance"]
        )

        clearance = nearest["clearance"]

        if clearance < -cls.CONTACT_TOLERANCE:

            state = "penetrating"

        elif clearance > cls.CONTACT_TOLERANCE:

            state = "airborne"

        else:

            state = "grounded"

        return {
            "sole": sole.name,
            "detected": True,
            "minimum_z": minimum,
            "surface": nearest["surface"],
            "ground_height": nearest["ground_height"],
            "clearance": clearance,
            "penetration": max(0.0, -clearance),
            "state": state,
            "contact_samples": len(contacts)
        }

    @classmethod
    def inspect_actor(cls, collection, detector):

        root, soles = cls.collect_actor(
            collection
        )

        return {
            "actor": collection.name,
            "root": root.name,
            "feet": {
                side: cls.inspect_sole(
                    sole, detector
                )
                for side, sole in soles.items()
            }
        }

    @classmethod
    def correct_static_actor(
        cls,
        collection,
        detector,
        allow_lowering=False
    ):

        if type(allow_lowering) is not bool:

            raise ValueError(
                "allow_lowering must be boolean"
            )

        root, soles = cls.collect_actor(
            collection
        )

        if (
            root.parent is not None
            or root.animation_data is not None
            or root.constraints
        ):

            raise RuntimeError(
                "Root is not safe for static correction"
            )

        before = cls.inspect_actor(
            collection, detector
        )

        feet = list(
            before["feet"].values()
        )

        if not all(
            foot["detected"] for foot in feet
        ):

            raise RuntimeError(
                "Unsupported foot position"
            )

        clearance = min(
            foot["clearance"]
            for foot in feet
        )

        correction = 0.0

        if clearance < -cls.CONTACT_TOLERANCE:

            correction = -clearance

        elif (
            allow_lowering
            and clearance > cls.CONTACT_TOLERANCE
        ):

            correction = -clearance

        if (
            not math.isfinite(correction)
            or abs(correction) > cls.MAX_CORRECTION
        ):

            raise RuntimeError(
                "Grounding correction exceeds safe limit"
            )

        original = root.location.copy()

        try:

            root.location.z += correction

            bpy.context.view_layer.update()

            after = cls.inspect_actor(
                collection, detector
            )

            for foot in after["feet"].values():

                if not foot["detected"]:

                    raise RuntimeError(
                        "Ground support lost"
                    )

                if (
                    foot["clearance"]
                    < -cls.CONTACT_TOLERANCE
                ):

                    raise RuntimeError(
                        "Ground penetration remains"
                    )

        except Exception:

            root.location = original

            bpy.context.view_layer.update()

            raise

        return {
            "profile_version": cls.PROFILE_VERSION,
            "actor": collection.name,
            "correction_z": correction,
            "before": before,
            "after": after,
            "failed": 0
        }
