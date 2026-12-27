import re

from universal_cartoon_material_engine import (
    UniversalCartoonMaterialEngine
)


class AdvancedClothingMaterialEngine:

    PROFILE_VERSION = 1

    MATERIAL_TYPES = {
        "Outfit_Shirt": "fabric",
        "Outfit_Pants": "fabric",
        "Outfit_Trim": "fabric",
        "Outfit_White": "fabric",
        "Formal_Tie": "tie",
        "Outfit_Shoes": "footwear",
        "Shoe Sole": "rubber"
    }

    PROFILES = {
        "fabric": {
            "Roughness": .85,
            "Metallic": 0.0,
            "Specular IOR Level": .22,
            "Sheen Weight": .18,
            "Sheen Roughness": .75,
            "Coat Weight": 0.0
        },
        "tie": {
            "Roughness": .65,
            "Metallic": 0.0,
            "Specular IOR Level": .30,
            "Sheen Weight": .22,
            "Sheen Roughness": .60,
            "Coat Weight": 0.0
        },
        "footwear": {
            "Roughness": .58,
            "Metallic": 0.0,
            "Specular IOR Level": .32,
            "Sheen Weight": .02,
            "Sheen Roughness": .80,
            "Coat Weight": .03
        },
        "rubber": {
            "Roughness": .90,
            "Metallic": 0.0,
            "Specular IOR Level": .15,
            "Sheen Weight": 0.0,
            "Sheen Roughness": .80,
            "Coat Weight": 0.0
        }
    }

    @classmethod
    def material_type(cls, material):

        name = re.sub(
            r"\.\d+$",
            "",
            material.name
        )

        return cls.MATERIAL_TYPES.get(name)

    @classmethod
    def supports(cls, material):

        return cls.material_type(material) is not None

    @classmethod
    def apply(cls, material):

        profile = cls.material_type(material)

        if profile is None:

            raise ValueError(
                f"Unsupported clothing material: {material.name}"
            )

        shader = (
            UniversalCartoonMaterialEngine.principled(
                material
            )
        )

        settings = cls.PROFILES[profile]

        original_color = tuple(
            shader.inputs["Base Color"].default_value
        )

        original_diffuse = tuple(
            material.diffuse_color
        )

        originals = {}

        for name in settings:

            socket = shader.inputs.get(name)

            if socket is None:

                raise RuntimeError(
                    f"Missing clothing shader socket: {name}"
                )

            if socket.is_linked:

                raise RuntimeError(
                    f"Protected linked clothing socket: {name}"
                )

            originals[name] = socket.default_value

        try:

            for name, value in settings.items():

                shader.inputs[name].default_value = value

            assert tuple(
                shader.inputs["Base Color"].default_value
            ) == original_color

            assert tuple(
                material.diffuse_color
            ) == original_diffuse

        except Exception:

            for name, value in originals.items():

                shader.inputs[name].default_value = value

            raise

        material["toonforge_material_profile"] = profile

        material["toonforge_clothing_version"] = (
            cls.PROFILE_VERSION
        )

        return {
            "material": material.name,
            "clothing_type": profile,
            "profile_version": cls.PROFILE_VERSION,
            "original_properties": originals,
            "applied_properties": {
                name: shader.inputs[name].default_value
                for name in settings
            },
            "base_color_preserved": True,
            "diffuse_color_preserved": True,
            "failed": 0
        }
