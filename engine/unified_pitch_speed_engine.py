from emotional_pitch_profile_engine import (
    EmotionalPitchProfileEngine
)

from personality_pitch_profile_engine import (
    PersonalityPitchProfileEngine
)

from adaptive_speaking_speed_engine import (
    AdaptiveSpeakingSpeedEngine
)


class UnifiedPitchSpeedEngine:

    MIN_SEMITONES = -2.0
    MAX_SEMITONES = 2.0

    @classmethod
    def evaluate(
        cls,
        text,
        emotion="neutral",
        personality="neutral",
        emotional_enabled=True,
        personality_enabled=True,
        adaptive_speed_enabled=True,
        enabled=True
    ):

        emotional = EmotionalPitchProfileEngine.evaluate(
            emotion,
            enabled=enabled and emotional_enabled
        )

        personal = PersonalityPitchProfileEngine.evaluate(
            personality,
            enabled=enabled and personality_enabled
        )

        speed = AdaptiveSpeakingSpeedEngine.evaluate(
            text,
            enabled=enabled and adaptive_speed_enabled
        )

        semitones = (
            emotional["semitones"]
            + personal["semitones"]
        )

        semitones = round(
            max(
                cls.MIN_SEMITONES,
                min(cls.MAX_SEMITONES, semitones)
            ),
            6
        )

        pitch = 2.0 ** (semitones / 12.0)

        tempo = speed["tempo_ratio"]

        return {
            "emotion": emotional["emotion"],
            "personality": personal["personality"],
            "word_count": speed["word_count"],
            "emotional_semitones": emotional["semitones"],
            "personality_semitones": personal["semitones"],
            "semitones": semitones,
            "pitch_ratio": pitch,
            "tempo_ratio": tempo,
            "enabled": bool(enabled),
            "active": pitch != 1.0 or tempo != 1.0
        }
