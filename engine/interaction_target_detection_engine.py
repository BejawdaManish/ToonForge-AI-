import math

from environment_surface_detection_engine import (
    EnvironmentSurfaceDetectionEngine
)


class InteractionTargetDetectionEngine:

    PROFILE_VERSION = 1

    INTERACTION_TYPES = {
        "seating": ("sit",),
        "resting": ("rest",),
        "object_support": ("reach", "touch", "place")
    }

    SUPPORTED_ACTIONS = {
        "sit",
        "rest",
        "reach",
        "touch",
        "place"
    }

    @classmethod
    def collect(cls, scene, depsgraph):

        surfaces = (
            EnvironmentSurfaceDetectionEngine.collect(
                scene, depsgraph
            )
        )

        targets = []

        for surface in surfaces:

            category = surface["category"]

            actions = cls.INTERACTION_TYPES.get(
                category
            )

            if actions is None:
                continue

            bounds = surface["bounds"]

            targets.append({
                "target": surface["object"],
                "category": category,
                "actions": actions,
                "position": tuple(surface["center"]),
                "bounds": bounds,
                "width": bounds["size"][0],
                "depth": bounds["size"][1],
                "height": surface["surface_height"],
                "group": surface["group"]
            })

        return sorted(
            targets,
            key=lambda item: item["target"]
        )

    @classmethod
    def find_candidates(
        cls,
        targets,
        action,
        position,
        maximum_distance=5.0,
        minimum_width=0.0,
        minimum_depth=0.0,
        excluded_targets=None
    ):

        if action not in cls.SUPPORTED_ACTIONS:

            raise ValueError(
                f"Unsupported interaction: {action}"
            )

        if len(position) != 3 or not all(
            math.isfinite(value)
            for value in position
        ):

            raise ValueError(
                "Invalid actor position"
            )

        for value in (
            maximum_distance,
            minimum_width,
            minimum_depth
        ):

            if (
                isinstance(value, bool)
                or not math.isfinite(value)
                or value < 0
            ):

                raise ValueError(
                    "Invalid interaction limits"
                )

        excluded = set(
            excluded_targets or ()
        )

        candidates = []

        for target in targets:

            if target["target"] in excluded:
                continue

            if action not in target["actions"]:
                continue

            if target["width"] < minimum_width:
                continue

            if target["depth"] < minimum_depth:
                continue

            distance = math.dist(
                position,
                target["position"]
            )

            if distance > maximum_distance:
                continue

            candidates.append({
                **target,
                "action": action,
                "distance": distance,
                "horizontal_distance": math.hypot(
                    position[0] - target["position"][0],
                    position[1] - target["position"][1]
                ),
                "vertical_difference": (
                    target["position"][2] - position[2]
                )
            })

        return sorted(
            candidates,
            key=lambda item: (
                item["distance"],
                item["target"]
            )
        )

    @classmethod
    def nearest_target(
        cls,
        targets,
        action,
        position,
        **options
    ):

        candidates = cls.find_candidates(
            targets,
            action,
            position,
            **options
        )

        return (
            candidates[0]
            if candidates
            else None
        )

    @classmethod
    def statistics(cls, targets):

        categories = {}

        actions = {
            action: 0
            for action in sorted(
                cls.SUPPORTED_ACTIONS
            )
        }

        for target in targets:

            category = target["category"]

            categories[category] = (
                categories.get(category, 0) + 1
            )

            for action in target["actions"]:

                actions[action] += 1

        return {
            "profile_version": cls.PROFILE_VERSION,
            "total_targets": len(targets),
            "categories": categories,
            "actions": actions,
            "automatic_target_selection": True,
            "geometry_modified": False
        }
