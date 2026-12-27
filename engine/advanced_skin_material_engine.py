import re

from universal_cartoon_material_engine import (
    UniversalCartoonMaterialEngine
)


class AdvancedSkinMaterialEngine:

    PROFILE_VERSION = 1

    SUPPORTED_MATERIALS = (
        "Skin",
        "Skin Shadow"
    )

    PROFILES = {
        "Skin": {
            "Roughness": .68,
            "Specular IOR Level": .25,
            "Metallic": 0.0,
            "Subsurface Weight": .045,
            "Subsurface Scale": .035,
            "Coat Weight": 0.0
        },
        "Skin Shadow": {
            "Roughness": .72,
            "Specular IOR Level": .22,
            "Metallic": 0.0,
            "Subsurface Weight": .035,
            "Subsurface Scale": .035,
            "Coat Weight": 0.0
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

        return (
            cls.material_type(material)
            in cls.SUPPORTED_MATERIALS
        )

    @classmethod
    def apply(cls, material):

        if not cls.supports(material):

            raise ValueError(
                f"Unsupported skin material: {material.name}"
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
                    f"Missing skin shader socket: {name}"
                )

            if socket.is_linked:

                raise RuntimeError(
                    f"Protected linked skin socket: {name}"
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

        material["toonforge_material_profile"] = "skin"

        material["toonforge_skin_version"] = (
            cls.PROFILE_VERSION
        )

        return {
            "material": material.name,
            "skin_type": cls.material_type(material),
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
