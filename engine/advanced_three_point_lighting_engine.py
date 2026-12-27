import math

from universal_cinematic_lighting_engine import (
    UniversalCinematicLightingEngine
)


class AdvancedThreePointLightingEngine:

    PROFILE_VERSION = 1

    PROFILES = {
        "balanced": {
            "energy": (1200, 400, 850),
            "size": (4.0, 5.0, 3.0)
        },
        "soft": {
            "energy": (1100, 550, 700),
            "size": (5.5, 6.0, 4.0)
        },
        "dramatic": {
            "energy": (1400, 250, 1000),
            "size": (3.0, 4.0, 2.5)
        },
        "bright": {
            "energy": (1500, 650, 900),
            "size": (5.0, 5.5, 3.5)
        }
    }

    LOCATIONS = {
        "key": (-4, -5, 7),
        "fill": (4, -3, 5),
        "rim": (0, 3, 6)
    }

    COLORS = {
        "key": (1.0, 0.94, 0.86),
        "fill": (0.86, 0.93, 1.0),
        "rim": (1.0, 0.96, 0.90)
    }

    @classmethod
    def supported_profiles(cls):

        return tuple(cls.PROFILES)

    @classmethod
    def build_profile(
        cls,
        profile="balanced",
        intensity=1.0,
        target=(0, 0, 2)
    ):

        if profile not in cls.PROFILES:

            raise ValueError(
                f"Unsupported lighting profile: {profile}"
            )

        if isinstance(intensity, bool):

            raise ValueError(
                "Invalid lighting intensity"
            )

        intensity = float(intensity)

        if (
            not math.isfinite(intensity)
            or not 0.5 <= intensity <= 1.5
        ):

            raise ValueError(
                "Lighting intensity must be between 0.5 and 1.5"
            )

        target = (
            UniversalCinematicLightingEngine.vector(target)
        )

        offset = target - (
            UniversalCinematicLightingEngine.vector(
                (0, 0, 2)
            )
        )

        settings = cls.PROFILES[profile]

        result = {}

        for index, role in enumerate(
            ("key", "fill", "rim")
        ):

            location = (
                UniversalCinematicLightingEngine.vector(
                    cls.LOCATIONS[role]
                ) + offset
            )

            result[role] = {
                "location": tuple(location),
                "target": tuple(target),
                "energy": (
                    settings["energy"][index] * intensity
                ),
                "size": settings["size"][index],
                "color": cls.COLORS[role]
            }

        UniversalCinematicLightingEngine.validate_profile(
            result
        )

        return result

    @classmethod
    def apply(
        cls,
        scene,
        profile="balanced",
        intensity=1.0,
        target=(0, 0, 2)
    ):

        settings = cls.build_profile(
            profile=profile,
            intensity=intensity,
            target=target
        )

        result = UniversalCinematicLightingEngine.apply(
            scene,
            settings
        )

        result["lighting_profile"] = profile

        result["intensity"] = float(intensity)

        result["target"] = list(
            settings["key"]["target"]
        )

        result["key_fill_ratio"] = round(
            settings["key"]["energy"]
            / settings["fill"]["energy"],
            4
        )

        result["rim_key_ratio"] = round(
            settings["rim"]["energy"]
            / settings["key"]["energy"],
            4
        )

        return result
