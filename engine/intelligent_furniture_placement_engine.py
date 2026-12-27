import math

from environment_spatial_mapping_engine import (
    EnvironmentSpatialMappingEngine
)

from character_safe_zone_engine import (
    CharacterSafeZoneEngine
)


class IntelligentFurniturePlacementEngine:

    DEFAULT_SPACING = .15

    @staticmethod
    def translate(bounds, offset):

        spatial = EnvironmentSpatialMappingEngine

        spatial.validate_bounds(bounds)

        if len(offset) != 3 or not all(
            math.isfinite(v) for v in offset
        ):

            raise ValueError("Invalid placement offset")

        return spatial.from_points((
            tuple(
                bounds["min"][i] + offset[i]
                for i in range(3)
            ),
            tuple(
                bounds["max"][i] + offset[i]
                for i in range(3)
            )
        ))

    @staticmethod
    def inside_region(bounds, region):

        spatial = EnvironmentSpatialMappingEngine

        spatial.validate_bounds(bounds)
        spatial.validate_bounds(region)

        return all(
            bounds["min"][i] >= region["min"][i]
            and bounds["max"][i] <= region["max"][i]
            for i in range(3)
        )

    @classmethod
    def evaluate(
        cls,
        bounds,
        safe_zones,
        occupied,
        region,
        spacing=DEFAULT_SPACING
    ):

        spatial = EnvironmentSpatialMappingEngine

        if not math.isfinite(spacing) or spacing < 0:

            raise ValueError("Invalid furniture spacing")

        if not cls.inside_region(bounds, region):

            return {
                "safe": False,
                "reason": "outside_region"
            }

        if not CharacterSafeZoneEngine.is_safe(
            bounds, safe_zones
        ):

            return {
                "safe": False,
                "reason": "character_clearance"
            }

        for name, other in occupied.items():

            if spatial.overlaps(
                bounds, other, margin=spacing
            ):

                return {
                    "safe": False,
                    "reason": "furniture_clearance",
                    "conflict": name
                }

        return {
            "safe": True,
            "reason": "accepted"
        }

    @staticmethod
    def candidate_offsets(
        max_distance=3.0,
        step=.25
    ):

        if (
            not math.isfinite(max_distance)
            or not math.isfinite(step)
            or max_distance < 0
            or step <= 0
        ):

            raise ValueError("Invalid search configuration")

        count = int(max_distance / step)

        candidates = []

        for ix in range(-count, count + 1):

            for iy in range(-count, count + 1):

                dx = ix * step
                dy = iy * step

                distance = math.hypot(dx, dy)

                if distance <= max_distance + 1e-9:

                    candidates.append(
                        (distance, dx, dy)
                    )

        candidates.sort()

        return [
            (dx, dy, 0.0)
            for _, dx, dy in candidates
        ]

    @classmethod
    def find_position(
        cls,
        bounds,
        safe_zones,
        occupied,
        region,
        spacing=DEFAULT_SPACING,
        max_distance=3.0,
        step=.25
    ):

        checked = 0

        for offset in cls.candidate_offsets(
            max_distance, step
        ):

            checked += 1

            candidate = cls.translate(
                bounds, offset
            )

            result = cls.evaluate(
                candidate,
                safe_zones,
                occupied,
                region,
                spacing
            )

            if result["safe"]:

                return {
                    "accepted": True,
                    "offset": offset,
                    "bounds": candidate,
                    "candidates_checked": checked,
                    "relocated": any(
                        abs(v) > 1e-9
                        for v in offset
                    )
                }

        return {
            "accepted": False,
            "offset": None,
            "bounds": None,
            "candidates_checked": checked,
            "relocated": False,
            "reason": "no_safe_position"
        }

    @classmethod
    def plan_group(
        cls,
        objects,
        depsgraph,
        safe_zones,
        occupied,
        region,
        **options
    ):

        objects = list(objects)

        if not objects:

            raise ValueError("Empty furniture group")

        spatial = EnvironmentSpatialMappingEngine

        bounds = spatial.merge(
            spatial.object_bounds(obj, depsgraph)
            for obj in objects
        )

        result = cls.find_position(
            bounds,
            safe_zones,
            occupied,
            region,
            **options
        )

        result["objects"] = [
            obj.name for obj in objects
        ]

        return result
