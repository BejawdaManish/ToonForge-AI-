import os


class LightingProductionConfig:

    PROFILE_VERSION = 1

    DEFAULTS = {
        "enabled": False,
        "mood": "neutral",
        "separation": "balanced",
        "gpu_profile": "balanced"
    }

    FEATURES = {
        "enabled": "TOONFORGE_CINEMATIC_LIGHTING",
        "mood": "TOONFORGE_LIGHTING_MOOD",
        "separation": "TOONFORGE_LIGHTING_SEPARATION",
        "gpu_profile": "TOONFORGE_LIGHTING_GPU_PROFILE"
    }

    OPTIONS = {
        "mood": (
            "neutral", "warm", "cool",
            "daylight", "evening"
        ),
        "separation": (
            "subtle", "balanced", "strong"
        ),
        "gpu_profile": (
            "performance", "balanced", "quality"
        )
    }

    @classmethod
    def validate(cls, settings):

        if not isinstance(settings, dict):

            raise ValueError(
                "Lighting settings must be a dictionary"
            )

        if set(settings) != set(cls.DEFAULTS):

            raise ValueError(
                "Invalid lighting configuration fields"
            )

        if type(settings["enabled"]) is not bool:

            raise ValueError(
                "Lighting enabled must be boolean"
            )

        for key, options in cls.OPTIONS.items():

            if settings[key] not in options:

                raise ValueError(
                    f"Invalid lighting setting: {key}"
                )

        if not settings["enabled"]:

            for key in cls.OPTIONS:

                if settings[key] != cls.DEFAULTS[key]:

                    raise ValueError(
                        "Custom lighting requires cinematic lighting"
                    )

        return dict(settings)

    @classmethod
    def explicitly_requested(cls):

        return any(
            name in os.environ
            for name in cls.FEATURES.values()
        )

    @classmethod
    def from_environment(cls):

        settings = dict(cls.DEFAULTS)

        for key, name in cls.FEATURES.items():

            if name not in os.environ:

                continue

            value = os.environ[name]

            if key == "enabled":

                if value not in ("0", "1"):

                    raise ValueError(
                        f"Invalid boolean flag: {name}"
                    )

                settings[key] = value == "1"

            else:

                settings[key] = value

        return cls.validate(settings)

    @classmethod
    def production_environment(cls, settings):

        settings = cls.validate(settings)

        environment = dict(os.environ)

        for key, name in cls.FEATURES.items():

            value = settings[key]

            if key == "enabled":

                value = "1" if value else "0"

            environment[name] = value

        return environment

    @classmethod
    def protect(
        cls,
        checkpoint,
        requested=None,
        existing=False
    ):

        if requested is not None:

            requested = cls.validate(requested)

        has_settings = "lighting_production" in checkpoint

        has_version = (
            "lighting_production_version" in checkpoint
        )

        if has_settings != has_version:

            raise RuntimeError(
                "Incomplete lighting checkpoint"
            )

        if has_settings:

            if (
                checkpoint["lighting_production_version"]
                != cls.PROFILE_VERSION
            ):

                raise RuntimeError(
                    "Lighting checkpoint version mismatch"
                )

            saved = cls.validate(
                checkpoint["lighting_production"]
            )

            if requested is not None and requested != saved:

                raise RuntimeError(
                    "Lighting checkpoint configuration mismatch"
                )

            return saved

        if existing:

            if requested is not None:

                raise RuntimeError(
                    "Cannot change lighting on a legacy checkpoint"
                )

            return None

        settings = (
            requested
            if requested is not None
            else dict(cls.DEFAULTS)
        )

        checkpoint["lighting_production"] = dict(settings)

        checkpoint["lighting_production_version"] = (
            cls.PROFILE_VERSION
        )

        return settings
