import os
import json


class AdvancedVoiceConfig:

    PROFILE_VERSION = 1

    FEATURES = {
        "emotional_voice": "TOONFORGE_EMOTIONAL_VOICE",
        "personality_voice": "TOONFORGE_PERSONALITY_VOICE",
        "natural_speech_rhythm": "TOONFORGE_NATURAL_SPEECH_RHYTHM",
        "pitch_speed": "TOONFORGE_PITCH_SPEED",
        "contextual_voice": "TOONFORGE_CONTEXTUAL_VOICE",
        "audio_mastering": "TOONFORGE_AUDIO_MASTERING",
        "hindi_hinglish": "TOONFORGE_HINDI_HINGLISH_SPEECH",
        "emotional_lipsync": "TOONFORGE_EMOTIONAL_LIPSYNC"
    }

    @classmethod
    def defaults(cls, enabled=True):

        if type(enabled) is not bool:
            raise ValueError("Expected boolean configuration")

        return {
            name: enabled
            for name in cls.FEATURES
        }

    @classmethod
    def validate(cls, settings):

        if not isinstance(settings, dict):
            raise ValueError("Voice settings must be a dictionary")

        if set(settings) != set(cls.FEATURES):
            raise ValueError("Invalid advanced voice feature keys")

        for name, value in settings.items():

            if type(value) is not bool:
                raise ValueError(
                    f"Invalid boolean setting: {name}"
                )

        return dict(settings)

    @classmethod
    def from_environment(cls, environment=None):

        environment = (
            os.environ
            if environment is None
            else environment
        )

        settings = {}

        for name, variable in cls.FEATURES.items():

            value = environment.get(variable, "0")

            if value not in ("0", "1"):
                raise ValueError(
                    f"Invalid environment setting: {variable}"
                )

            settings[name] = value == "1"

        return settings

    @classmethod
    def resolve(cls, settings, language="en"):

        settings = cls.validate(settings)

        if language not in ("en", "hi"):
            raise ValueError("Unsupported language")

        if language != "hi":
            settings["hindi_hinglish"] = False

        if not settings["pitch_speed"]:
            settings["contextual_voice"] = False

        return settings

    @classmethod
    def production_environment(
        cls,
        settings,
        language="en",
        environment=None
    ):

        resolved = cls.resolve(settings, language)

        result = dict(
            os.environ
            if environment is None
            else environment
        )

        for name, variable in cls.FEATURES.items():

            result[variable] = (
                "1" if resolved[name] else "0"
            )

        return result

    @classmethod
    def serialize(cls, settings):

        return json.dumps(
            cls.validate(settings),
            sort_keys=True,
            separators=(",", ":")
        )

    @classmethod
    def deserialize(cls, value):

        return cls.validate(json.loads(value))
