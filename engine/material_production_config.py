import os


class MaterialProductionConfig:

    PROFILE_VERSION = 1

    FEATURES = {
        "advanced_materials":
            "TOONFORGE_ADVANCED_MATERIALS",

        "procedural_textures":
            "TOONFORGE_PROCEDURAL_TEXTURES"
    }

    @classmethod
    def validate(cls, settings):

        if not isinstance(settings, dict):

            raise ValueError(
                "Material settings must be a dictionary"
            )

        if set(settings) != set(cls.FEATURES):

            raise ValueError(
                "Invalid material configuration keys"
            )

        for name, value in settings.items():

            if type(value) is not bool:

                raise ValueError(
                    f"Invalid material setting: {name}"
                )

        if (
            settings["procedural_textures"]
            and not settings["advanced_materials"]
        ):

            raise ValueError(
                "Procedural textures require advanced materials"
            )

        return dict(settings)

    @classmethod
    def from_environment(cls):

        settings = {}

        for feature, variable in cls.FEATURES.items():

            value = os.environ.get(variable, "0")

            if value not in ("0", "1"):

                raise ValueError(
                    f"Invalid environment variable: {variable}"
                )

            settings[feature] = value == "1"

        return cls.validate(settings)

    @classmethod
    def explicitly_requested(cls):

        return any(
            variable in os.environ
            for variable in cls.FEATURES.values()
        )

    @classmethod
    def production_environment(cls, settings):

        settings = cls.validate(settings)

        environment = os.environ.copy()

        for feature, variable in cls.FEATURES.items():

            environment[variable] = (
                "1" if settings[feature] else "0"
            )

        return environment

    @classmethod
    def protect(
        cls,
        checkpoint,
        requested=None,
        existing=False
    ):

        key = "material_production"

        version_key = "material_production_version"

        if requested is not None:

            requested = cls.validate(requested)

        if key in checkpoint or version_key in checkpoint:

            if checkpoint.get(version_key) != cls.PROFILE_VERSION:

                raise RuntimeError(
                    "Material configuration version mismatch"
                )

            saved = cls.validate(
                checkpoint.get(key)
            )

            if requested is not None and requested != saved:

                raise RuntimeError(
                    "Material configuration mismatch"
                )

            return saved

        if existing:

            if requested is not None:

                raise RuntimeError(
                    "Cannot verify material configuration "
                    "for legacy checkpoint"
                )

            return None

        settings = (
            requested
            if requested is not None
            else {
                feature: False
                for feature in cls.FEATURES
            }
        )

        settings = cls.validate(settings)

        checkpoint[key] = dict(settings)

        checkpoint[version_key] = cls.PROFILE_VERSION

        return settings
