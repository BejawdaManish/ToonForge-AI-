from emotional_voice_profile_engine import (
    EmotionalVoiceProfileEngine
)

from personality_voice_profile_engine import (
    PersonalityVoiceProfileEngine
)


class UnifiedVoiceDeliveryEngine:

    LIMITS = {
        "length_multiplier": (0.80, 1.30),
        "noise_multiplier": (0.80, 1.25),
        "noise_width_multiplier": (0.80, 1.25),
        "sentence_silence": (0.00, 0.40)
    }

    @classmethod
    def evaluate(
        cls,
        emotion="neutral",
        personality="neutral",
        emotional_intensity=1.0,
        personality_strength=1.0,
        emotional_enabled=True,
        personality_enabled=True
    ):

        emotional = EmotionalVoiceProfileEngine.evaluate(
            emotion,
            emotional_intensity,
            emotional_enabled
        )

        personal = PersonalityVoiceProfileEngine.evaluate(
            personality,
            personality_strength,
            personality_enabled
        )

        result = {
            "emotion": emotional["emotion"],
            "personality": personal["personality"],
            "emotional_enabled": bool(emotional_enabled),
            "personality_enabled": bool(personality_enabled)
        }

        for channel in (
            "length_multiplier",
            "noise_multiplier",
            "noise_width_multiplier"
        ):

            value = emotional[channel] * personal[channel]

            minimum, maximum = cls.LIMITS[channel]

            result[channel] = max(
                minimum,
                min(maximum, value)
            )

        silence = (
            emotional["sentence_silence"]
            + personal["sentence_silence"]
        )

        result["sentence_silence"] = max(
            0.0,
            min(0.40, silence)
        )

        result["active"] = any(
            result[channel] != default
            for channel, default in (
                ("length_multiplier", 1.0),
                ("noise_multiplier", 1.0),
                ("noise_width_multiplier", 1.0),
                ("sentence_silence", 0.0)
            )
        )

        return result
