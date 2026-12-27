import re

from universal_cartoon_material_engine import (
    UniversalCartoonMaterialEngine
)


class AdvancedEnvironmentMaterialEngine:

    PROFILE_VERSION = 1

    GROUPS = {
        "wood": (
            "DarkWood", "DeskWood", "Wood",
            "DeskSurface", "TableWood",
            "BenchWood", "FenceWood", "TreeBark"
        ),
        "metal": (
            "Metal", "LampMetal", "DeskMetal",
            "KitchenMetal", "TableMetal", "BenchMetal"
        ),
        "fabric": (
            "Curtain", "Rug", "SofaFabric",
            "Pillow", "ChairFabric", "AcousticPanel"
        ),
        "wall": (
            "ClassroomWall", "Wall",
            "Building_BOOK SHOP",
            "Building_CAFE", "Building_CITY MART"
        ),
        "floor": (
            "Floor", "Asphalt", "Pavement",
            "Path", "PathStone", "RoadWhite",
            "RoadYellow", "Roof"
        ),
        "plastic": (
            "ChairBlue", "ComputerBlack",
            "KeyboardKeys", "PlantPot",
            "PropPrimary", "PropSecondary",
            "PropDark", "PropAccent"
        ),
        "paper": (
            "BookGreen", "BookRed", "BookYellow",
            "FolderGreen", "FolderRed",
            "OfficeBlue", "Paper", "Chalk"
        ),
        "vegetation": (
            "Leaf", "LightLeaf", "TreeLeaf",
            "BushGreen", "FlowerRed", "FlowerYellow",
            "DecorationGreen", "Grass", "PropLeaf"
        ),
        "soil": ("Soil",),
        "ceramic": ("Ceramic",),
        "opaque_glass": (
            "WindowGlass", "BuildingGlass",
            "GlassBlue", "LampBulb"
        ),
        "screen": (
            "TVScreen", "MonitorScreen"
        ),
        "neutral": (
            "Black", "Blackboard", "Cream",
            "Cushion", "LampShade", "TVBlack",
            "Accent", "Blanket", "Handle",
            "WorkspaceAccent", "GamingBlack",
            "RGBBlue", "RGBPink", "RGBPurple",
            "RestaurantBlack", "RestaurantGold",
            "RestaurantGreen", "RestaurantRed",
            "RestaurantWhite", "BuildingDoor",
            "WindowFrame"
        )
    }

    PROFILES = {
        "wood": (.68, 0.0, .30),
        "metal": (.42, .65, .40),
        "fabric": (.88, 0.0, .20),
        "wall": (.94, 0.0, .15),
        "floor": (.82, 0.0, .22),
        "plastic": (.60, 0.0, .28),
        "paper": (.92, 0.0, .15),
        "vegetation": (.78, 0.0, .22),
        "soil": (.96, 0.0, .12),
        "ceramic": (.42, 0.0, .38),
        "opaque_glass": (.28, 0.0, .45),
        "screen": (.38, 0.0, .30),
        "neutral": (.76, 0.0, .25)
    }

    @classmethod
    def material_type(cls, material):

        name = re.sub(
            r"\.\d+$", "", material.name
        )

        if not name.startswith("Room_"):
            return None

        name = name.removeprefix("Room_")

        for profile, names in cls.GROUPS.items():

            if name in names:
                return profile

        return None

    @classmethod
    def supports(cls, material):

        return cls.material_type(material) is not None

    @classmethod
    def apply(cls, material):

        profile = cls.material_type(material)

        if profile is None:

            raise ValueError(
                f"Unsupported environment material: "
                f"{material.name}"
            )

        shader = (
            UniversalCartoonMaterialEngine.principled(
                material
            )
        )

        roughness, metallic, specular = (
            cls.PROFILES[profile]
        )

        settings = {
            "Roughness": roughness,
            "Metallic": metallic,
            "Specular IOR Level": specular
        }

        color = tuple(
            shader.inputs["Base Color"].default_value
        )

        diffuse = tuple(material.diffuse_color)

        originals = {}

        for name in settings:

            socket = shader.inputs.get(name)

            if socket is None or socket.is_linked:

                raise RuntimeError(
                    f"Protected shader socket: {name}"
                )

            originals[name] = socket.default_value

        try:

            for name, value in settings.items():

                shader.inputs[name].default_value = value

            assert tuple(
                shader.inputs["Base Color"].default_value
            ) == color

            assert tuple(
                material.diffuse_color
            ) == diffuse

        except Exception:

            for name, value in originals.items():

                shader.inputs[name].default_value = value

            raise

        material["toonforge_material_profile"] = profile

        material["toonforge_environment_material_version"] = (
            cls.PROFILE_VERSION
        )

        return {
            "material": material.name,
            "profile": profile,
            "original_properties": originals,
            "applied_properties": {
                name: shader.inputs[name].default_value
                for name in settings
            },
            "base_color_preserved": True,
            "failed": 0
        }
