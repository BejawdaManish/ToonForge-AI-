from personality_standing_engine import CHARACTER_PERSONALITIES
from personality_voice_profile_engine import PersonalityVoiceProfileEngine


class CharacterVoicePersonalityEngine:

    @classmethod
    def resolve(cls, character):

        character = str(character).strip().lower()

        personality = CHARACTER_PERSONALITIES.get(
            character,
            "neutral"
        )

        if personality not in PersonalityVoiceProfileEngine.PROFILES:
            raise ValueError(
                f"Unsupported personality: {personality}"
            )

        return personality

    @classmethod
    def resolve_cast(cls, cast=None):

        if cast is None:
            cast = {}

        if not isinstance(cast, dict):
            raise ValueError("Invalid character cast")

        return {
            speaker: cls.resolve(cast.get(speaker, ""))
            for speaker in (cast.keys() if cast else ("A", "B"))
        }

    @classmethod
    def prepare_dialogue(cls, dialogue, cast=None):

        personalities = cls.resolve_cast(cast)

        return [
            {
                **line,
                "voice_personality": personalities.get(
                    line["speaker"],
                    "neutral"
                )
            }
            for line in dialogue
        ]
