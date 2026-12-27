import os

from detailed_environment_config import (
    DetailedEnvironmentConfig
)

from intelligent_placement_config import (
    IntelligentPlacementConfig
)


class EnvironmentProductionConfig:

    PROFILE_VERSION = 1

    FEATURES = {
        "detailed_environment":
            "TOONFORGE_DETAILED_ENVIRONMENT",

        "intelligent_placement":
            "TOONFORGE_INTELLIGENT_PLACEMENT"
    }

    @classmethod
    def validate(cls, settings):

        if not isinstance(settings, dict):

            raise ValueError(
                "Environment settings must be a dictionary"
            )

        if set(settings) != set(cls.FEATURES):

            raise ValueError(
                "Invalid environment configuration keys"
            )

        if any(
            type(value) is not bool
            for value in settings.values()
        ):

            raise ValueError(
                "Environment settings must be boolean"
            )

        return dict(settings)

    @classmethod
    def from_environment(cls):

        return cls.validate({
            "detailed_environment":
                DetailedEnvironmentConfig.enabled(),

            "intelligent_placement":
                IntelligentPlacementConfig.enabled()
        })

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

        if requested is not None:

            requested = cls.validate(requested)

        if "environment_configuration" in checkpoint:

            if checkpoint.get(
                "environment_configuration_version"
            ) != cls.PROFILE_VERSION:

                raise RuntimeError(
                    "Unsupported environment checkpoint version"
                )

            saved = cls.validate(
                checkpoint["environment_configuration"]
            )

            if requested is not None and requested != saved:

                raise RuntimeError(
                    "Environment configuration mismatch. "
                    "Resume using the original settings "
                    "or create a new episode."
                )

            return saved

        if existing:

            if requested is not None:

                raise RuntimeError(
                    "Legacy checkpoint has no verified "
                    "environment configuration. "
                    "Create a new episode to use explicit settings."
                )

            return None

        settings = cls.validate(
            requested
            if requested is not None
            else cls.from_environment()
        )

        checkpoint["environment_configuration"] = settings

        checkpoint["environment_configuration_version"] = (
            cls.PROFILE_VERSION
        )

        return settings
