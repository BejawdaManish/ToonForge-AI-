import math

from environment_spatial_mapping_engine import (
    EnvironmentSpatialMappingEngine
)


class EnvironmentSurfaceDetectionEngine:

    PROFILE_VERSION = 1

    SURFACE_TYPES = {
        "Floor": "ground",
        "StreetGround": "ground",
        "ParkGround": "ground",
        "Sidewalk": "walkable",
        "WalkingPath": "walkable",
        "Rug": "soft_ground",
        "BedroomRug": "soft_ground",
        "ChairSeat": "seating",
        "SeatCushion": "seating",
        "BenchSeat": "seating",
        "Mattress": "resting",
        "DeskTop": "object_support",
        "CoffeeTable": "object_support",
        "DiningTable": "object_support",
        "CounterTop": "object_support",
        "Nightstand": "object_support",
        "WallShelf": "object_support",
        "OfficeShelf": "object_support",
        "GamingShelf": "object_support",
        "TVCabinet": "object_support",
        "FilingCabinet": "object_support"
    }

    WALKABLE_TYPES = {
        "ground",
        "walkable",
        "soft_ground"
    }

    @classmethod
    def classify(cls, name):

        if not name.startswith("Room_"):
            return None

        base = name.removeprefix(
            "Room_"
        ).split(".")[0]

        return cls.SURFACE_TYPES.get(base)

    @classmethod
    def collect(cls, scene, depsgraph):

        spatial = EnvironmentSpatialMappingEngine

        surfaces = []

        for obj in scene.objects:

            if obj.type != "MESH" or obj.hide_render:
                continue

            category = cls.classify(obj.name)

            if category is None:
                continue

            bounds = spatial.object_bounds(
                obj, depsgraph
            )

            if min(bounds["size"][:2]) <= 0:
                continue

            surfaces.append({
                "object": obj.name,
                "category": category,
                "bounds": bounds,
                "surface_height": bounds["max"][2],
                "center": (
                    bounds["center"][0],
                    bounds["center"][1],
                    bounds["max"][2]
                ),
                "walkable": category in cls.WALKABLE_TYPES,
                "group": obj.get(
                    "toonforge_environment_group"
                )
            })

        return sorted(
            surfaces,
            key=lambda item: item["object"]
        )

    @classmethod
    def ground_at(
        cls,
        surfaces,
        position,
        maximum_step_up=0.15
    ):

        if len(position) != 3 or not all(
            math.isfinite(v) for v in position
        ):
            raise ValueError("Invalid query position")

        if (
            not math.isfinite(maximum_step_up)
            or maximum_step_up < 0
        ):
            raise ValueError("Invalid step height")

        x, y, z = position

        candidates = []

        for surface in surfaces:

            if not surface["walkable"]:
                continue

            bounds = surface["bounds"]
            height = surface["surface_height"]

            if height > z + maximum_step_up:
                continue

            if (
                bounds["min"][0] <= x <= bounds["max"][0]
                and
                bounds["min"][1] <= y <= bounds["max"][1]
            ):
                candidates.append(surface)

        if not candidates:

            return {
                "detected": False,
                "object": None,
                "ground_height": None,
                "clearance": None,
                "normal": None
            }

        selected = max(
            candidates,
            key=lambda item: item["surface_height"]
        )

        height = selected["surface_height"]

        return {
            "detected": True,
            "object": selected["object"],
            "category": selected["category"],
            "ground_height": height,
            "clearance": z - height,
            "normal": (0.0, 0.0, 1.0)
        }

    @classmethod
    def statistics(cls, surfaces):

        categories = {}

        for surface in surfaces:

            category = surface["category"]

            categories[category] = (
                categories.get(category, 0) + 1
            )

        return {
            "profile_version": cls.PROFILE_VERSION,
            "total_surfaces": len(surfaces),
            "walkable_surfaces": sum(
                item["walkable"] for item in surfaces
            ),
            "categories": categories,
            "world_space_detection": True,
            "bounding_box_detection": True,
            "mesh_raycast_detection": False
        }
