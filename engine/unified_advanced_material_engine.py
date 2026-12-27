import re

from collections import Counter

from advanced_skin_material_engine import (
    AdvancedSkinMaterialEngine
)

from advanced_hair_material_engine import (
    AdvancedHairMaterialEngine
)

from advanced_clothing_material_engine import (
    AdvancedClothingMaterialEngine
)

from advanced_environment_material_engine import (
    AdvancedEnvironmentMaterialEngine
)

from procedural_texture_engine import (
    ProceduralTextureEngine
)


class UnifiedAdvancedMaterialEngine:

    PROFILE_VERSION = 1

    ENGINES = {
        "skin": AdvancedSkinMaterialEngine,
        "hair": AdvancedHairMaterialEngine,
        "clothing": AdvancedClothingMaterialEngine,
        "environment": AdvancedEnvironmentMaterialEngine
    }

    SAFE_ENVIRONMENT_TEXTURES = {
        "DarkWood", "DeskWood", "Wood",
        "TableWood", "BenchWood", "FenceWood",
        "TreeBark", "Curtain", "Rug",
        "SofaFabric", "ClassroomWall", "Wall",
        "Building_BOOK SHOP", "Building_CAFE",
        "Building_CITY MART", "Floor",
        "Asphalt", "Pavement", "Path",
        "PathStone", "Leaf", "LightLeaf",
        "TreeLeaf", "BushGreen", "Grass",
        "Soil"
    }

    @classmethod
    def classify(cls, material):

        matches = [
            category
            for category, engine in cls.ENGINES.items()
            if engine.supports(material)
        ]

        if len(matches) > 1:

            raise RuntimeError(
                f"Ambiguous material: {material.name}"
            )

        return matches[0] if matches else None

    @classmethod
    def texture_profile(cls, material, category):

        if category == "clothing":

            profile = (
                AdvancedClothingMaterialEngine
                .material_type(material)
            )

        elif category == "environment":

            name = re.sub(
                r"\.\d+$", "", material.name
            ).removeprefix("Room_")

            if name not in cls.SAFE_ENVIRONMENT_TEXTURES:

                return None

            profile = (
                AdvancedEnvironmentMaterialEngine
                .material_type(material)
            )

        else:

            return None

        if ProceduralTextureEngine.supports(profile):

            return profile

        return None

    @classmethod
    def apply(cls, materials, textures=True):

        if type(textures) is not bool:

            raise ValueError(
                "Textures must be a boolean"
            )

        results = []

        protected = []

        categories = Counter()

        texture_profiles = Counter()

        seen = set()

        for material in materials:

            pointer = material.as_pointer()

            if pointer in seen:

                continue

            seen.add(pointer)

            if material.users == 0:

                continue

            category = cls.classify(material)

            if category is None:

                protected.append(material.name)

                continue

            engine = cls.ENGINES[category]

            result = engine.apply(material)

            texture_result = None

            if textures:

                profile = cls.texture_profile(
                    material, category
                )

                if profile is not None:

                    texture_result = (
                        ProceduralTextureEngine.apply(
                            material, profile
                        )
                    )

                    texture_profiles[profile] += 1

            categories[category] += 1

            results.append({
                "material": material.name,
                "category": category,
                "surface": result,
                "texture": texture_result
            })

        return {
            "profile_version": cls.PROFILE_VERSION,
            "textures_enabled": textures,
            "enhanced_materials": len(results),
            "protected_materials": len(protected),
            "textured_materials": sum(
                texture_profiles.values()
            ),
            "categories": dict(categories),
            "texture_profiles": dict(texture_profiles),
            "protected_names": protected,
            "materials": results,
            "failed": 0
        }
