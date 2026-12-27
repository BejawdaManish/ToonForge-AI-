from environment_lighting_engine import (
    EnvironmentLightingEngine
)

from universal_cinematic_lighting_engine import (
    UniversalCinematicLightingEngine
)


class CharacterBackgroundSeparationEngine:

    PROFILE_VERSION = 1

    PROFILES = {
        "subtle": {
            "key": 1.0,
            "fill": .95,
            "rim": 1.10,
            "rim_size": .95
        },
        "balanced": {
            "key": 1.05,
            "fill": .85,
            "rim": 1.25,
            "rim_size": .85
        },
        "strong": {
            "key": 1.10,
            "fill": .75,
            "rim": 1.40,
            "rim_size": .75
        }
    }

    @classmethod
    def supported_profiles(cls):

        return tuple(cls.PROFILES)

    @classmethod
    def build_profile(
        cls,
        environment,
        profile="balanced",
        target=(0, 0, 2)
    ):

        if profile not in cls.PROFILES:

            raise ValueError(
                f"Unsupported separation profile: {profile}"
            )

        settings = EnvironmentLightingEngine.build_profile(
            environment,
            target
        )

        factors = cls.PROFILES[profile]

        for role in ("key", "fill", "rim"):

            settings[role]["energy"] *= factors[role]

        settings["rim"]["size"] *= (
            factors["rim_size"]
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
        profile="balanced",
        target=(0, 0, 2)
    ):

        baseline = EnvironmentLightingEngine.build_profile(
            environment,
            target
        )

        settings = cls.build_profile(
            environment,
            profile,
            target
        )

        result = UniversalCinematicLightingEngine.apply(
            scene,
            settings
        )

        result["environment"] = environment

        result["separation_profile"] = profile

        result["separation_version"] = (
            cls.PROFILE_VERSION
        )

        result["original_key_fill_ratio"] = round(
            baseline["key"]["energy"]
            / baseline["fill"]["energy"],
            4
        )

        result["enhanced_key_fill_ratio"] = round(
            settings["key"]["energy"]
            / settings["fill"]["energy"],
            4
        )

        result["original_rim_energy"] = (
            baseline["rim"]["energy"]
        )

        result["enhanced_rim_energy"] = (
            settings["rim"]["energy"]
        )

        result["rim_energy_increase_percent"] = round(
            (
                settings["rim"]["energy"]
                / baseline["rim"]["energy"] - 1
            ) * 100,
            4
        )

        result["additional_lights"] = 0

        return result
