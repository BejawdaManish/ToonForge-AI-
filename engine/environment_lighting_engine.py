from advanced_three_point_lighting_engine import (
    AdvancedThreePointLightingEngine
)

from universal_cinematic_lighting_engine import (
    UniversalCinematicLightingEngine
)


class EnvironmentLightingEngine:

    PROFILE_VERSION = 1

    PROFILES = {
        "classroom": {
            "preset": "balanced",
            "intensity": 1.0,
            "colors": (
                (1.0, .94, .86),
                (.86, .93, 1.0),
                (1.0, .96, .90)
            )
        },
        "living_room": {
            "preset": "soft",
            "intensity": .95,
            "colors": (
                (1.0, .87, .70),
                (.90, .93, 1.0),
                (1.0, .90, .75)
            )
        },
        "bedroom": {
            "preset": "soft",
            "intensity": .80,
            "colors": (
                (1.0, .90, .78),
                (.85, .90, 1.0),
                (1.0, .93, .85)
            )
        },
        "office": {
            "preset": "bright",
            "intensity": 1.0,
            "colors": (
                (1.0, .98, .93),
                (.93, .96, 1.0),
                (1.0, 1.0, 1.0)
            )
        },
        "gaming_room": {
            "preset": "dramatic",
            "intensity": .85,
            "colors": (
                (.85, .90, 1.0),
                (.72, .78, 1.0),
                (.88, .76, 1.0)
            )
        },
        "restaurant": {
            "preset": "soft",
            "intensity": .90,
            "colors": (
                (1.0, .83, .63),
                (.91, .89, 1.0),
                (1.0, .89, .70)
            )
        },
        "street": {
            "preset": "bright",
            "intensity": 1.15,
            "colors": (
                (1.0, .96, .89),
                (.85, .92, 1.0),
                (1.0, .95, .86)
            )
        },
        "park": {
            "preset": "bright",
            "intensity": 1.10,
            "colors": (
                (1.0, .94, .81),
                (.86, .93, 1.0),
                (1.0, .92, .76)
            )
        }
    }

    @classmethod
    def supported_environments(cls):

        return tuple(cls.PROFILES)

    @classmethod
    def build_profile(
        cls,
        environment,
        target=(0, 0, 2)
    ):

        if environment not in cls.PROFILES:

            raise ValueError(
                f"Unsupported environment: {environment}"
            )

        config = cls.PROFILES[environment]

        settings = (
            AdvancedThreePointLightingEngine.build_profile(
                profile=config["preset"],
                intensity=config["intensity"],
                target=target
            )
        )

        for index, role in enumerate(
            ("key", "fill", "rim")
        ):

            settings[role]["color"] = (
                config["colors"][index]
            )

        UniversalCinematicLightingEngine.validate_profile(
            settings
        )

        return settings

    @classmethod
    def apply(
        cls,
        scene,
        environment,
        target=(0, 0, 2)
    ):

        settings = cls.build_profile(
            environment,
            target
        )

        result = (
            UniversalCinematicLightingEngine.apply(
                scene,
                settings
            )
        )

        config = cls.PROFILES[environment]

        result["environment"] = environment

        result["lighting_preset"] = config["preset"]

        result["intensity"] = config["intensity"]

        result["environment_profile_version"] = (
            cls.PROFILE_VERSION
        )

        result["key_fill_ratio"] = round(
            settings["key"]["energy"]
            / settings["fill"]["energy"],
            4
        )

        return result
