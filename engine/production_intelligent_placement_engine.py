from intelligent_placement_config import (
    IntelligentPlacementConfig
)

from environment_spatial_mapping_engine import (
    EnvironmentSpatialMappingEngine
)

from unified_intelligent_placement_engine import (
    UnifiedIntelligentPlacementEngine
)


class ProductionIntelligentPlacementEngine:

    PROFILES = {
        "classroom": {
            "minimum": (-8, -5, -0.05),
            "maximum": (8, 4.25, 6),
            "margin": .25,
            "spacing": .05,
            "max_distance": 6.0,
            "step": .25
        },
        "living_room": {
            "minimum": (-8, -5, -0.05),
            "maximum": (8, 4.2, 6),
            "margin": .25,
            "spacing": .05,
            "max_distance": 6.0,
            "step": .25
        },
        "bedroom": {
            "minimum": (-8, -5, -0.05),
            "maximum": (8, 4.25, 6),
            "margin": .25,
            "spacing": .05,
            "max_distance": 6.0,
            "step": .25
        },
        "office": {
            "minimum": (-8, -5, -0.05),
            "maximum": (8, 4.25, 6),
            "margin": .25,
            "spacing": .05,
            "max_distance": 6.0,
            "step": .25
        },
        "gaming_room": {
            "minimum": (-8, -5, -0.05),
            "maximum": (8, 4.25, 6),
            "margin": .25,
            "spacing": .05,
            "max_distance": 6.0,
            "step": .25
        },
        "restaurant": {
            "minimum": (-8, -5, -0.05),
            "maximum": (8, 4.25, 6),
            "margin": .25,
            "spacing": .05,
            "max_distance": 6.0,
            "step": .25
        },
        "street": {
            "minimum": (-12, 2.3, -0.05),
            "maximum": (12, 5.5, 8),
            "margin": .25,
            "spacing": .05,
            "max_distance": 6.0,
            "step": .25
        },
        "park": {
            "minimum": (-12, 1.6, -0.05),
            "maximum": (12, 6.9, 8),
            "margin": .25,
            "spacing": .05,
            "max_distance": 6.0,
            "step": .25
        },
    }

    @classmethod
    def apply(cls, scene, environment):

        config = IntelligentPlacementConfig.resolve(
            environment
        )

        if not config["enabled"]:

            return {
                **config,
                "placement": None
            }

        profile = cls.PROFILES[environment]

        region = (
            EnvironmentSpatialMappingEngine.from_points((
                profile["minimum"],
                profile["maximum"]
            ))
        )

        result = UnifiedIntelligentPlacementEngine.optimize(
            scene,
            region,
            margin=profile["margin"],
            spacing=profile["spacing"],
            max_distance=profile["max_distance"],
            step=profile["step"]
        )

        return {
            **config,
            "profile": profile,
            "placement": result
        }
