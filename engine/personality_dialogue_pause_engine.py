import math


class PersonalityDialoguePauseEngine:

    ADJUSTMENTS = {
        "energetic": -0.06,
        "calm": 0.10,
        "confident": -0.03,
        "friendly": 0.02,
        "intelligent": 0.08,
        "strict": 0.04,
        "adventurous": -0.04,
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
            raise ValueError("Invalid personality pause strength")

        strength = max(0.0, min(1.0, strength))

        personality = str(personality).strip().lower()

        if personality not in cls.ADJUSTMENTS:
            personality = "neutral"

        adjustment = (
            cls.ADJUSTMENTS[personality] * strength
            if enabled else 0.0
        )

        return {
            "personality": personality,
            "pause_adjustment": round(adjustment, 6),
            "enabled": bool(enabled)
        }
