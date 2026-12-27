import math

from character_background_separation_engine import (
    CharacterBackgroundSeparationEngine
)

from universal_cinematic_lighting_engine import (
    UniversalCinematicLightingEngine
)


class AdaptiveLightingEngine:

    PROFILE_VERSION = 1

    MOODS = {
        "neutral": {
            "temperatures": (5500, 6500, 5500),
            "intensity": 1.0,
            "blend": 0.0
        },
        "warm": {
            "temperatures": (3800, 6000, 4200),
            "intensity": .95,
            "blend": .35
        },
        "cool": {
            "temperatures": (7000, 8500, 6500),
            "intensity": .95,
            "blend": .35
        },
        "daylight": {
            "temperatures": (5500, 7000, 6000),
            "intensity": 1.10,
            "blend": .30
        },
        "evening": {
            "temperatures": (3200, 6500, 3800),
            "intensity": .80,
            "blend": .45
        }
    }

    @classmethod
    def supported_moods(cls):

        return tuple(cls.MOODS)

    @staticmethod
    def temperature_to_rgb(kelvin):

        if isinstance(kelvin, bool):

            raise ValueError(
                "Invalid colour temperature"
            )

        kelvin = float(kelvin)

        if (
            not math.isfinite(kelvin)
            or not 2700 <= kelvin <= 8500
        ):

            raise ValueError(
                "Temperature must be 2700-8500 K"
            )

        t = kelvin / 100.0

        if t <= 66:

            red = 255.0

            green = (
                99.4708025861 * math.log(t)
                - 161.1195681661
            )

        else:

            red = (
                329.698727446
                * (t - 60) ** -.1332047592
            )

            green = (
                288.1221695283
                * (t - 60) ** -.0755148492
            )

        if t >= 66:

            blue = 255.0

        elif t <= 19:

            blue = 0.0

        else:

            blue = (
                138.5177312231
                * math.log(t - 10)
                - 305.0447927307
            )

        srgb = tuple(
            max(0.0, min(255.0, value)) / 255.0
            for value in (red, green, blue)
        )

        # Convert display RGB to linear RGB.

        return tuple(
            value / 12.92
            if value <= .04045
            else ((value + .055) / 1.055) ** 2.4
            for value in srgb
        )

    @classmethod
    def build_profile(
        cls,
        environment,
        mood="neutral",
        separation="balanced",
        target=(0, 0, 2)
    ):

        if mood not in cls.MOODS:

            raise ValueError(
                f"Unsupported lighting mood: {mood}"
            )

        settings = (
            CharacterBackgroundSeparationEngine.build_profile(
                environment,
                separation,
                target
            )
        )

        config = cls.MOODS[mood]

        for index, role in enumerate(
            ("key", "fill", "rim")
        ):

            temperature = config["temperatures"][index]

            tint = cls.temperature_to_rgb(
                temperature
            )

            blend = config["blend"]

            original = settings[role]["color"]

            settings[role]["color"] = tuple(
                base * (1.0 - blend) + color * blend
                for base, color in zip(original, tint)
            )

            settings[role]["energy"] *= (
                config["intensity"]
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
        mood="neutral",
        separation="balanced",
        target=(0, 0, 2)
    ):

        settings = cls.build_profile(
            environment,
            mood,
            separation,
            target
        )

        result = UniversalCinematicLightingEngine.apply(
            scene,
            settings
        )

        config = cls.MOODS[mood]

        result["environment"] = environment

        result["mood"] = mood

        result["separation_profile"] = separation

        result["adaptive_profile_version"] = (
            cls.PROFILE_VERSION
        )

        result["temperatures"] = dict(
            zip(
                ("key", "fill", "rim"),
                config["temperatures"]
            )
        )

        result["temperature_blend"] = config["blend"]

        result["intensity_multiplier"] = (
            config["intensity"]
        )

        return result
