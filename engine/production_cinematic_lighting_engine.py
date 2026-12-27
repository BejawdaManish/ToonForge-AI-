from lighting_production_config import (
    LightingProductionConfig
)

from adaptive_lighting_engine import (
    AdaptiveLightingEngine
)

from gpu_lighting_optimization_engine import (
    GPULightingOptimizationEngine
)


class ProductionCinematicLightingEngine:

    PROFILE_VERSION = 1

    @classmethod
    def apply(cls, scene, environment):

        settings = (
            LightingProductionConfig.from_environment()
        )

        report = {
            "enabled": settings["enabled"],
            "profile_version": cls.PROFILE_VERSION,
            "environment": environment,
            "settings": settings,
            "lighting": None,
            "gpu": None,
            "failed": 0
        }

        if not settings["enabled"]:

            report["reason"] = "disabled"

            return report

        lighting = AdaptiveLightingEngine.apply(
            scene,
            environment,
            mood=settings["mood"],
            separation=settings["separation"]
        )

        gpu = GPULightingOptimizationEngine.apply(
            scene,
            settings["gpu_profile"]
        )

        if lighting["failed"] or gpu["failed"]:

            raise RuntimeError(
                "Production cinematic lighting failed"
            )

        report["lighting"] = lighting

        report["gpu"] = gpu

        report["reason"] = "enabled"

        return report
