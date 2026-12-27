import os


class DetailedEnvironmentConfig:

    ENVIRONMENT_VARIABLE = "TOONFORGE_DETAILED_ENVIRONMENT"

    @classmethod
    def enabled(cls, override=None):

        if override is not None:

            if type(override) is not bool:

                raise ValueError(
                    "Detailed environment override must be boolean"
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
