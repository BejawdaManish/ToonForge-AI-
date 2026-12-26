import math


class PersonalityPitchProfileEngine:

    PROFILES = {
        "energetic": 0.50,
        "calm": -0.50,
        "confident": -0.30,
        "friendly": 0.30,
        "intelligent": -0.20,
        "strict": -0.40,
        "adventurous": 0.40,
        "neutral": 0.0
    }

    @classmethod
    def evaluate(
        cls,
        personality="neutral",
        strength=1.0,
        enabled=True
    ):

        strength = float(strength)

        if not math.isfinite(strength):
            raise ValueError("Invalid personality pitch strength")

        strength = max(0.0, min(1.0, strength))

        personality = str(personality).strip().lower()

        if personality not in cls.PROFILES:
            personality = "neutral"

        if not enabled:
            strength = 0.0

        semitones = cls.PROFILES[personality] * strength

        return {
            "personality": personality,
            "strength": strength,
            "semitones": semitones,
            "pitch_ratio": 2.0 ** (semitones / 12.0),
            "enabled": bool(enabled),
            "active": semitones != 0.0
        }
