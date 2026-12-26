import math


class PersonalityVoiceProfileEngine:

    PROFILES = {
        "energetic":   (0.92, 1.08, 1.10, 0.02),
        "calm":        (1.12, 0.92, 0.90, 0.12),
        "confident":   (0.98, 0.98, 0.95, 0.04),
        "friendly":    (1.00, 1.03, 1.05, 0.04),
        "intelligent": (1.06, 0.95, 0.92, 0.08),
        "strict":      (1.04, 0.90, 0.90, 0.06),
        "adventurous": (0.94, 1.10, 1.08, 0.03),
        "neutral":     (1.00, 1.00, 1.00, 0.00)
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
            raise ValueError("Invalid personality strength")

        strength = max(0.0, min(1.0, strength))

        personality = str(personality).strip().lower()

        if personality not in cls.PROFILES:
            personality = "neutral"

        if not enabled:
            strength = 0.0

        length, noise, width, silence = (
            cls.PROFILES[personality]
        )

        return {
            "personality": personality,
            "strength": strength,
            "length_multiplier": 1.0 + (length - 1.0) * strength,
            "noise_multiplier": 1.0 + (noise - 1.0) * strength,
            "noise_width_multiplier": 1.0 + (width - 1.0) * strength,
            "sentence_silence": silence * strength,
            "enabled": bool(enabled)
        }
