from material_production_config import (
    MaterialProductionConfig
)

from unified_advanced_material_engine import (
    UnifiedAdvancedMaterialEngine
)


class ProductionAdvancedMaterialEngine:

    @classmethod
    def apply(cls, scene):

        settings = (
            MaterialProductionConfig.from_environment()
        )

        report = {
            "enabled": settings["advanced_materials"],
            "textures_enabled": settings["procedural_textures"],
            "profile_version": (
                UnifiedAdvancedMaterialEngine.PROFILE_VERSION
                if settings["advanced_materials"]
                else None
            ),
            "reason": "disabled",
            "enhancement": None
        }

        if not settings["advanced_materials"]:

            return report

        materials = {}

        for obj in scene.objects:

            for slot in obj.material_slots:

                material = slot.material

                if material is None:
                    continue

                materials[material.as_pointer()] = material

        result = UnifiedAdvancedMaterialEngine.apply(
            materials.values(),
            textures=settings["procedural_textures"]
        )

        if result["failed"] != 0:

            raise RuntimeError(
                "Advanced material enhancement failed"
            )

        report["reason"] = "enabled"

        report["enhancement"] = result

        return report
