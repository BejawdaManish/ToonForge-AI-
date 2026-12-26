import math


class EmotionalPitchProfileEngine:

    PROFILES = {
        "neutral": 0.0,
        "happy": 1.2,
        "sad": -1.0,
        "angry": 0.6,
        "surprised": 1.8,
        "confused": 0.4
    }

    MIN_SEMITONES = -2.0
    MAX_SEMITONES = 2.0

    @classmethod
    def evaluate(
        cls,
        emotion="neutral",
        intensity=1.0,
        enabled=True
    ):

        intensity = float(intensity)

        if not math.isfinite(intensity):
            raise ValueError("Invalid pitch intensity")

        intensity = max(0.0, min(1.0, intensity))

        emotion = str(emotion).strip().lower()

        if emotion not in cls.PROFILES:
            emotion = "neutral"

        if not enabled:
            intensity = 0.0

        semitones = cls.PROFILES[emotion] * intensity

        semitones = max(
            cls.MIN_SEMITONES,
            min(cls.MAX_SEMITONES, semitones)
        )

        pitch_ratio = 2.0 ** (semitones / 12.0)

        return {
            "emotion": emotion,
            "intensity": intensity,
            "semitones": semitones,
            "pitch_ratio": pitch_ratio,
            "enabled": bool(enabled),
            "active": semitones != 0.0
        }
