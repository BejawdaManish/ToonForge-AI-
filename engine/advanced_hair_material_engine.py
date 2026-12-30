import re

from universal_cartoon_material_engine import (
    UniversalCartoonMaterialEngine
)


class AdvancedHairMaterialEngine:

    PROFILE_VERSION = 1

    PROFILES = {
        "Hair_Material": {
            "Roughness": .52,
            "Metallic": 0.0,
            "Specular IOR Level": .30,
            "Coat Weight": .04,
            "Coat Roughness": .60,
            "Sheen Weight": .08,
            "Sheen Roughness": .65
        },
        "Facial_Hair_Material": {
            "Roughness": .72,
            "Metallic": 0.0,
            "Specular IOR Level": .20,
            "Coat Weight": 0.0,
            "Coat Roughness": .75,
            "Sheen Weight": .04,
            "Sheen Roughness": .80
        }
    }

    @classmethod
    def material_type(cls, material):

        return re.sub(
            r"\.\d+$",
            "",
            material.name
        )

    @classmethod
    def supports(cls, material):

        return cls.material_type(material) in cls.PROFILES

    @classmethod
    def apply(cls, material):

        if not cls.supports(material):

            raise ValueError(
                f"Unsupported hair material: {material.name}"
            )

        shader = (
            UniversalCartoonMaterialEngine.principled(
                material
            )
        )

        settings = cls.PROFILES[
            cls.material_type(material)
        ]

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
                    f"Missing hair shader socket: {name}"
                )

            if socket.is_linked:

                raise RuntimeError(
                    f"Protected linked hair socket: {name}"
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

        material["toonforge_material_profile"] = "hair"

        material["toonforge_hair_version"] = (
            cls.PROFILE_VERSION
        )

        return {
            "material": material.name,
            "hair_type": cls.material_type(material),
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
