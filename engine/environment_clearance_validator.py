import math

from environment_spatial_mapping_engine import (
    EnvironmentSpatialMappingEngine
)

from character_safe_zone_engine import (
    CharacterSafeZoneEngine
)


class EnvironmentClearanceValidator:

    SUPPORT_NAMES = {
        "Floor",
        "FloorSeam",
        "FloorCrossSeam",
        "StreetGround",
        "ParkGround",
        "WalkingPath",
        "RoadMarking",
        "Sidewalk",
        "PavementSeam",
        "Rug",
        "BedroomRug"
    }

    @classmethod
    def classify(cls, name, bounds):

        spatial = EnvironmentSpatialMappingEngine

        spatial.validate_bounds(bounds)

        base = name.removeprefix(
            "Room_"
        ).split(".")[0]

        if (
            base in cls.SUPPORT_NAMES
            and bounds["max"][2] <= .05
        ):

            return "ground_support"

        return "obstacle"

    @classmethod
    def validate_environment(
        cls,
        mapping,
        safe_zones
    ):

        checked = 0
        supports = []
        safe_objects = []
        conflicts = []

        for name, item in mapping.items():

            if not item["environment_object"]:

                continue

            checked += 1

            bounds = item["bounds"]

            category = cls.classify(
                name, bounds
            )

            if category == "ground_support":

                supports.append(name)
                continue

            detected = CharacterSafeZoneEngine.conflicts(
                bounds, safe_zones
            )

            if detected:

                conflicts.append({
                    "object": name,
                    "category": category,
                    "conflicting_parts": len(detected),
                    "details": detected
                })

            else:

                safe_objects.append(name)

        return {
            "environment_objects": checked,
            "ground_support_objects": len(supports),
            "safe_obstacle_objects": len(safe_objects),
            "potential_conflicts": len(conflicts),
            "supports": supports,
            "safe_objects": safe_objects,
            "conflicts": conflicts,
            "passed": not conflicts
        }

    @classmethod
    def validate_groups(
        cls,
        groups,
        safe_zones,
        spacing=.15
    ):

        spatial = EnvironmentSpatialMappingEngine

        if not math.isfinite(spacing) or spacing < 0:

            raise ValueError("Invalid group spacing")

        groups = list(groups.items())

        character_conflicts = []
        furniture_conflicts = []
        pair_checks = 0

        for index, (name, bounds) in enumerate(groups):

            spatial.validate_bounds(bounds)

            conflicts = CharacterSafeZoneEngine.conflicts(
                bounds, safe_zones
            )

            if conflicts:

                character_conflicts.append({
                    "group": name,
                    "conflicts": conflicts
                })

            for other_name, other in groups[index + 1:]:

                pair_checks += 1

                if spatial.overlaps(
                    bounds,
                    other,
                    margin=spacing
                ):

                    furniture_conflicts.append({
                        "first": name,
                        "second": other_name,
                        "distance": spatial.distance(
                            bounds, other
                        )
                    })

        return {
            "groups": len(groups),
            "pair_checks": pair_checks,
            "spacing": spacing,
            "character_conflicts": character_conflicts,
            "furniture_conflicts": furniture_conflicts,
            "passed": not (
                character_conflicts
                or furniture_conflicts
            )
        }
