import math

from environment_spatial_mapping_engine import (
    EnvironmentSpatialMappingEngine
)


class DecorativeSupportSurfaceEngine:

    PROFILES = {
        "classroom": ("DeskTop",),
        "living_room": ("CoffeeTable", "TVCabinet"),
        "bedroom": ("Nightstand", "WallShelf"),
        "office": ("DeskTop", "FilingCabinet", "OfficeShelf"),
        "gaming_room": ("DeskTop", "GamingShelf"),
        "restaurant": ("DiningTable", "CounterTop"),
        "street": ("Sidewalk",),
        "park": ("ParkGround",)
    }

    @classmethod
    def collect(cls, scene, environment, depsgraph):

        if environment not in cls.PROFILES:

            raise ValueError(
                f"Unsupported environment: {environment}"
            )

        spatial = EnvironmentSpatialMappingEngine

        mapping = spatial.scene_map(
            scene, depsgraph
        )

        surfaces = []

        for name, item in mapping.items():

            if not item["environment_object"]:
                continue

            base = name.removeprefix(
                "Room_"
            ).split(".")[0]

            if base not in cls.PROFILES[environment]:
                continue

            obj = scene.objects[name]

            if obj.type != "MESH":
                continue

            bounds = item["bounds"]

            minimum = list(bounds["min"])
            maximum = list(bounds["max"])

            if base == "DiningTable":

                # Inscribed square within circular tabletop.

                cx, cy, _ = bounds["center"]

                radius = min(
                    bounds["size"][:2]
                ) / 2

                half = radius / math.sqrt(2)

                minimum[0] = cx - half
                maximum[0] = cx + half

                minimum[1] = cy - half
                maximum[1] = cy + half

            elif base == "Sidewalk":

                minimum[0] = max(minimum[0], -12)
                maximum[0] = min(maximum[0], 12)

                minimum[1] = max(minimum[1], 2.30)
                maximum[1] = min(maximum[1], 5.20)

            elif base == "ParkGround":

                minimum[0] = max(minimum[0], -12)
                maximum[0] = min(maximum[0], 12)

                minimum[1] = max(minimum[1], 1.60)
                maximum[1] = min(maximum[1], 6.90)

            if any(
                minimum[i] >= maximum[i]
                for i in (0, 1)
            ):
                continue

            support = spatial.from_points((
                minimum, maximum
            ))

            if (
                support["size"][0] < .30
                or support["size"][1] < .25
            ):
                continue

            surfaces.append({
                "object": name,
                "surface_type": base,
                "bounds": support,
                "group": obj.get(
                    "toonforge_environment_group"
                ),
                "category": obj.get(
                    "toonforge_environment_category"
                ),
                "ground_surface": base in (
                    "Sidewalk", "ParkGround"
                )
            })

        return sorted(
            surfaces,
            key=lambda item: item["object"]
        )
