import math

from dialogue_intent_recognition_engine import (
    DialogueIntentRecognitionEngine
)


class ContextualVocalDeliveryEngine:

    PROFILES = {
        "statement":    (0.00, 1.00),
        "question":     (0.30, 0.98),
        "apology":      (-0.35, 0.97),
        "agreement":    (0.15, 1.02),
        "disagreement": (-0.10, 0.99),
        "request":      (0.10, 0.98),
        "exclamation":  (0.40, 1.03),
        "uncertainty":  (0.15, 0.96),
        "explanation":  (0.00, 0.97)
    }

    @classmethod
    def evaluate(
        cls,
        text,
        strength=1.0,
        enabled=True
    ):

        strength = float(strength)

        if not math.isfinite(strength):
            raise ValueError("Invalid contextual delivery strength")

        strength = max(0.0, min(1.0, strength))

        if not enabled:
            strength = 0.0

        recognition = DialogueIntentRecognitionEngine.evaluate(
            text,
            enabled=enabled
        )

        intent = recognition["intent"]

        pitch, tempo = cls.PROFILES.get(
            intent,
            cls.PROFILES["statement"]
        )

        semitones = round(
            pitch * strength,
            6
        )

        tempo_ratio = round(
            1.0 + (tempo - 1.0) * strength,
            6
        )

        return {
            "intent": intent,
            "matched_rule": recognition["matched_rule"],
            "word_count": recognition["word_count"],
            "strength": strength,
            "semitones": semitones,
            "pitch_ratio": 2.0 ** (semitones / 12.0),
            "tempo_ratio": tempo_ratio,
            "enabled": bool(enabled),
            "active": (
                semitones != 0.0
                or tempo_ratio != 1.0
            )
        }
