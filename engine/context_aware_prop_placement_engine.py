import math

from environment_spatial_mapping_engine import (
    EnvironmentSpatialMappingEngine
)

from intelligent_furniture_placement_engine import (
    IntelligentFurniturePlacementEngine
)


class ContextAwarePropPlacementEngine:

    PROFILES = {
        "classroom": (
            "book", "notebook", "pencil", "eraser"
        ),
        "living_room": (
            "magazine", "cup", "plant", "vase"
        ),
        "bedroom": (
            "book", "clock", "lamp", "plant"
        ),
        "office": (
            "folder", "notebook", "pen", "cup"
        ),
        "gaming_room": (
            "controller", "headphone", "figurine"
        ),
        "restaurant": (
            "plate", "glass", "napkin", "vase"
        ),
        "street": (
            "sign", "bin", "planter"
        ),
        "park": (
            "flower", "sign", "bin", "planter"
        )
    }

    @classmethod
    def recommended_props(cls, environment):

        if environment not in cls.PROFILES:

            raise ValueError(
                f"Unsupported environment: {environment}"
            )

        return cls.PROFILES[environment]

    @classmethod
    def supports_prop(cls, environment, prop):

        return prop in cls.recommended_props(
            environment
        )

    @staticmethod
    def surface_region(
        support,
        edge_margin=.05,
        max_height=1.0
    ):

        spatial = EnvironmentSpatialMappingEngine

        spatial.validate_bounds(support)

        if (
            not math.isfinite(edge_margin)
            or edge_margin < 0
            or not math.isfinite(max_height)
            or max_height <= 0
        ):

            raise ValueError("Invalid surface configuration")

        lower = (
            support["min"][0] + edge_margin,
            support["min"][1] + edge_margin,
            support["max"][2]
        )

        upper = (
            support["max"][0] - edge_margin,
            support["max"][1] - edge_margin,
            support["max"][2] + max_height
        )

        if any(
            lower[i] >= upper[i]
            for i in range(3)
        ):

            raise ValueError("Supporting surface too small")

        return spatial.from_points((lower, upper))

    @classmethod
    def plan(
        cls,
        environment,
        prop,
        size,
        support,
        safe_zones,
        occupied,
        edge_margin=.05,
        spacing=.05,
        step=.10
    ):

        if not cls.supports_prop(environment, prop):

            return {
                "accepted": False,
                "reason": "context_mismatch",
                "prop": prop
            }

        if len(size) != 3 or not all(
            math.isfinite(v) and v > 0
            for v in size
        ):

            raise ValueError("Invalid prop dimensions")

        spatial = EnvironmentSpatialMappingEngine
        furniture = IntelligentFurniturePlacementEngine

        region = cls.surface_region(
            support,
            edge_margin=edge_margin
        )

        x, y, _ = region["center"]
        z = region["min"][2]

        bounds = spatial.from_points((
            (
                x - size[0] / 2,
                y - size[1] / 2,
                z
            ),
            (
                x + size[0] / 2,
                y + size[1] / 2,
                z + size[2]
            )
        ))

        result = furniture.find_position(
            bounds,
            safe_zones,
            occupied,
            region,
            spacing=spacing,
            max_distance=math.hypot(
                region["size"][0],
                region["size"][1]
            ),
            step=step
        )

        result["environment"] = environment
        result["prop"] = prop
        result["surface_region"] = region

        if result["accepted"]:

            result["grounded"] = (
                abs(
                    result["bounds"]["min"][2]
                    - support["max"][2]
                ) < 1e-6
            )

        return result
