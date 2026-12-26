import math


class EmotionalVoiceProfileEngine:

    PROFILES = {
        "neutral":   (1.00, 1.00, 1.00, 0.00),
        "happy":     (0.90, 1.08, 1.08, 0.10),
        "sad":       (1.18, 0.90, 0.90, 0.25),
        "angry":     (0.88, 1.05, 0.95, 0.08),
        "surprised": (0.92, 1.12, 1.10, 0.15),
        "confused":  (1.12, 1.02, 1.12, 0.30),
    }

    @classmethod
    def evaluate(
        cls,
        emotion="neutral",
        intensity=1.0,
        enabled=True
    ):

        intensity = float(intensity)

        if not math.isfinite(intensity):
            raise ValueError("Invalid emotional intensity")

        intensity = max(0.0, min(1.0, intensity))

        emotion = str(emotion).strip().lower()

        if emotion not in cls.PROFILES:
            emotion = "neutral"

        if not enabled:
            intensity = 0.0

        length, noise, width, silence = cls.PROFILES[emotion]

        return {
            "emotion": emotion,
            "intensity": intensity,
            "length_multiplier": 1.0 + (length - 1.0) * intensity,
            "noise_multiplier": 1.0 + (noise - 1.0) * intensity,
            "noise_width_multiplier": 1.0 + (width - 1.0) * intensity,
            "sentence_silence": silence * intensity,
            "enabled": bool(enabled)
        }
