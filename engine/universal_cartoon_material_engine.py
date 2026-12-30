import math


class UniversalCartoonMaterialEngine:

    PROFILE_VERSION = 1

    PROFILES = {
        "skin": {
            "Roughness": .65,
            "Metallic": 0.0,
            "Specular IOR Level": .28
        },
        "hair": {
            "Roughness": .48,
            "Metallic": 0.0,
            "Specular IOR Level": .32
        },
        "fabric": {
            "Roughness": .85,
            "Metallic": 0.0,
            "Specular IOR Level": .22
        },
        "wood": {
            "Roughness": .68,
            "Metallic": 0.0,
            "Specular IOR Level": .30
        },
        "metal": {
            "Roughness": .38,
            "Metallic": .80
        },
        "plastic": {
            "Roughness": .55,
            "Metallic": 0.0,
            "Specular IOR Level": .32
        },
        "wall": {
            "Roughness": .92,
            "Metallic": 0.0,
            "Specular IOR Level": .18
        },
        "floor": {
            "Roughness": .78,
            "Metallic": 0.0,
            "Specular IOR Level": .25
        },
        "rubber": {
            "Roughness": .88,
            "Metallic": 0.0,
            "Specular IOR Level": .18
        },
        "paper": {
            "Roughness": .94,
            "Metallic": 0.0,
            "Specular IOR Level": .15
        }
    }

    @classmethod
    def supported_profiles(cls):

        return tuple(cls.PROFILES)

    @classmethod
    def principled(cls, material):

        if not material.use_nodes:
            raise ValueError("Node material required")

        if material.node_tree is None:
            raise ValueError("Material node tree missing")

        nodes = [
            node
            for node in material.node_tree.nodes
            if node.type == "BSDF_PRINCIPLED"
        ]

        if len(nodes) != 1:
            raise ValueError(
                "Exactly one Principled shader required"
            )

        return nodes[0]

    @classmethod
    def apply(cls, material, profile):

        if profile not in cls.PROFILES:
            raise ValueError(
                f"Unsupported material profile: {profile}"
            )

        shader = cls.principled(material)

        settings = cls.PROFILES[profile]

        original_color = tuple(
            shader.inputs["Base Color"].default_value
        )

        originals = {}

        for name, value in settings.items():

            socket = shader.inputs.get(name)

            if socket is None:
                raise RuntimeError(
                    f"Shader socket missing: {name}"
                )

            if socket.is_linked:
                raise RuntimeError(
                    f"Protected linked socket: {name}"
                )

            if not math.isfinite(value):
                raise ValueError("Non-finite material value")

            if not 0.0 <= value <= 1.0:
                raise ValueError("Invalid material value")

            originals[name] = socket.default_value

        try:

            for name, value in settings.items():

                shader.inputs[name].default_value = value

            if tuple(
                shader.inputs["Base Color"].default_value
            ) != original_color:

                raise RuntimeError("Base colour changed")

        except Exception:

            for name, value in originals.items():

                shader.inputs[name].default_value = value

            raise

        material["toonforge_material_profile"] = profile

        material["toonforge_material_version"] = (
            cls.PROFILE_VERSION
        )

        return {
            "material": material.name,
            "profile": profile,
            "profile_version": cls.PROFILE_VERSION,
            "original_properties": originals,
            "applied_properties": {
                name: shader.inputs[name].default_value
                for name in settings
            },
            "base_color_preserved": True,
            "failed": 0
        }
