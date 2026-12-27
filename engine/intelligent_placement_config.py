import os

from detailed_environment_config import (
    DetailedEnvironmentConfig
)


class IntelligentPlacementConfig:

    PROFILE_VERSION = 1

    ENVIRONMENT_VARIABLE = (
        "TOONFORGE_INTELLIGENT_PLACEMENT"
    )

    SUPPORTED_ENVIRONMENTS = (
        "classroom",
        "living_room",
        "bedroom",
        "office",
        "gaming_room",
        "restaurant",
        "street",
        "park",
    )

    @classmethod
    def enabled(cls, override=None):

        if override is not None:

            if type(override) is not bool:

                raise ValueError(
                    "Placement override must be boolean"
                )

            return override

        value = os.environ.get(
            cls.ENVIRONMENT_VARIABLE, "0"
        )

        if value not in ("0", "1"):

            raise ValueError(
                f"Invalid {cls.ENVIRONMENT_VARIABLE}: {value}"
            )

        return value == "1"

    @classmethod
    def resolve(cls, environment):

        requested = cls.enabled()

        detailed = DetailedEnvironmentConfig.enabled()

        supported = (
            environment in cls.SUPPORTED_ENVIRONMENTS
        )

        active = requested and detailed and supported

        if not requested:

            reason = "disabled"

        elif not detailed:

            reason = "requires_detailed_environment"

        elif not supported:

            reason = "environment_not_registered"

        else:

            reason = "enabled"

        return {
            "requested": requested,
            "enabled": active,
            "supported": supported,
            "reason": reason,
            "profile_version": (
                cls.PROFILE_VERSION if active else None
            )
        }
