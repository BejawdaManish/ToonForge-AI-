import os


class EmotionalLipSyncConfig:

    ENVIRONMENT_VARIABLE = "TOONFORGE_EMOTIONAL_LIPSYNC"

    @classmethod
    def enabled(cls, override=None):

        if override is not None:

            if not isinstance(override, bool):
                raise ValueError("Expected boolean override")

            return override

        value = os.getenv(
            cls.ENVIRONMENT_VARIABLE,
            "0"
        )

        if value not in ("0", "1"):
            raise ValueError(
                "Invalid emotional lip-sync feature flag"
            )

        return value == "1"
