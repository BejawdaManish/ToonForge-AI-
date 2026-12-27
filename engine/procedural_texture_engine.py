from universal_cartoon_material_engine import (
    UniversalCartoonMaterialEngine
)


class ProceduralTextureEngine:

    PROFILE_VERSION = 1

    PREFIX = "TF_Texture_"

    # Scale, detail, bump strength, bump distance
    PROFILES = {
        "fabric": (85.0, 2.0, .12, .008),
        "wood": (12.0, 2.0, .14, .015),
        "wall": (45.0, 2.0, .08, .008),
        "floor": (35.0, 2.0, .12, .012),
        "vegetation": (18.0, 2.0, .10, .012),
        "soil": (30.0, 3.0, .18, .020),
        "rubber": (65.0, 2.0, .10, .008)
    }

    @classmethod
    def supports(cls, profile):

        return profile in cls.PROFILES

    @classmethod
    def apply(cls, material, profile):

        if not cls.supports(profile):

            raise ValueError(
                f"Unsupported texture profile: {profile}"
            )

        shader = (
            UniversalCartoonMaterialEngine.principled(
                material
            )
        )

        tree = material.node_tree

        nodes = tree.nodes

        links = tree.links

        normal = shader.inputs["Normal"]

        color = tuple(
            shader.inputs["Base Color"].default_value
        )

        existing = [
            node for node in nodes
            if node.name.startswith(cls.PREFIX)
        ]

        if existing:

            if (
                material.get("toonforge_texture_profile")
                != profile
                or material.get("toonforge_texture_version")
                != cls.PROFILE_VERSION
            ):

                raise RuntimeError(
                    "Existing texture profile mismatch"
                )

            bump = nodes.get(cls.PREFIX + "Bump")

            if (
                bump is None
                or not normal.is_linked
                or normal.links[0].from_node != bump
            ):

                raise RuntimeError(
                    "Existing texture connection invalid"
                )

            return {
                "material": material.name,
                "profile": profile,
                "nodes_added": 0,
                "already_applied": True,
                "failed": 0
            }

        if normal.is_linked:

            raise RuntimeError(
                "Protected normal connection"
            )

        scale, detail, strength, distance = (
            cls.PROFILES[profile]
        )

        created = []

        def create(node_type, name, location):

            node = nodes.new(node_type)

            created.append(node)

            node.name = cls.PREFIX + name

            node.label = "ToonForge " + name

            node.location = location

            return node

        try:

            coordinates = create(
                "ShaderNodeTexCoord",
                "Coordinates",
                (-850, -200)
            )

            mapping = create(
                "ShaderNodeVectorMath",
                "Mapping",
                (-650, -200)
            )

            mapping.operation = "MULTIPLY"

            mapping.inputs[1].default_value = (
                (2.0, 18.0, 18.0)
                if profile == "wood"
                else (1.0, 1.0, 1.0)
            )

            noise = create(
                "ShaderNodeTexNoise",
                "Noise",
                (-430, -200)
            )

            noise.noise_dimensions = "3D"

            noise.inputs["Scale"].default_value = scale

            noise.inputs["Detail"].default_value = detail

            noise.inputs["Roughness"].default_value = .55

            bump = create(
                "ShaderNodeBump",
                "Bump",
                (-180, -200)
            )

            bump.inputs["Strength"].default_value = strength

            bump.inputs["Distance"].default_value = distance

            links.new(
                coordinates.outputs["Object"],
                mapping.inputs[0]
            )

            links.new(
                mapping.outputs["Vector"],
                noise.inputs["Vector"]
            )

            links.new(
                noise.outputs["Fac"],
                bump.inputs["Height"]
            )

            links.new(
                bump.outputs["Normal"],
                normal
            )

            assert tuple(
                shader.inputs["Base Color"].default_value
            ) == color

        except Exception:

            for node in reversed(created):

                nodes.remove(node)

            raise

        material["toonforge_texture_profile"] = profile

        material["toonforge_texture_version"] = (
            cls.PROFILE_VERSION
        )

        return {
            "material": material.name,
            "profile": profile,
            "nodes_added": len(created),
            "base_color_preserved": True,
            "already_applied": False,
            "failed": 0
        }
