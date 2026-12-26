import math


class AdaptiveSpeakingSpeedEngine:

    MIN_TEMPO = 0.94
    MAX_TEMPO = 1.04

    @classmethod
    def evaluate(
        cls,
        text,
        strength=1.0,
        enabled=True
    ):

        strength = float(strength)

        if not math.isfinite(strength):
            raise ValueError("Invalid speaking speed strength")

        strength = max(0.0, min(1.0, strength))

        if not enabled:
            strength = 0.0

        word_count = len(str(text).strip().split())

        target = 1.0

        if 1 <= word_count <= 3:
            target = 1.04

        elif word_count <= 6 and word_count > 0:
            target = 1.02

        elif word_count >= 18:
            target = 0.94

        elif word_count >= 12:
            target = 0.97

        tempo = 1.0 + (target - 1.0) * strength

        tempo = round(
            max(
                cls.MIN_TEMPO,
                min(cls.MAX_TEMPO, tempo)
            ),
            6
        )

        return {
            "word_count": word_count,
            "strength": strength,
            "tempo_ratio": tempo,
            "enabled": bool(enabled),
            "active": tempo != 1.0
        }
