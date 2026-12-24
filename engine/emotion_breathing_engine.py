import math

from personality_breathing_engine import PersonalityBreathingEngine


class EmotionBreathingEngine:

    # Rate multiplier, movement intensity.

    PROFILES = {
        "neutral":   (1.00, 0.75),
        "talking":   (1.10, 0.65),
        "happy":     (1.20, 0.90),
        "angry":     (1.50, 1.00),
        "sad":       (0.80, 0.55),
        "confused":  (1.10, 0.70),
        "surprised": (1.40, 1.00),
        "defensive": (1.25, 0.85)
    }

    RESPONSE_SPEED = 3.5

    def __init__(
        self,
        character,
        phase_offset=0.0
    ):

        self.engine = PersonalityBreathingEngine(
            character,
            phase_offset=phase_offset
        )

        self.reset()

    def reset(self):

        self.engine.reset()

        self.rate_multiplier = 1.0
        self.intensity = 0.75

    @classmethod
    def resolve_emotion(cls, emotion):

        if not isinstance(emotion, str):
            raise ValueError("Invalid emotion")

        emotion = emotion.strip().lower()

        if emotion.startswith("listen_"):
            emotion = emotion[7:]

        if emotion == "idle":
            emotion = "neutral"

        if emotion not in cls.PROFILES:
            raise ValueError(
                f"Unknown breathing emotion: {emotion}"
            )

        return emotion

    def evaluate(
        self,
        dt,
        emotion="neutral",
        intensity=1.0
    ):

        if not all(
            math.isfinite(v)
            for v in (dt, intensity)
        ):
            raise ValueError("Invalid emotion input")

        if dt <= 0:
            raise ValueError("Invalid time step")

        intensity = max(0.0, min(1.0, intensity))

        emotion = self.resolve_emotion(emotion)

        target_rate, target_intensity = (
            self.PROFILES[emotion]
        )

        target_intensity *= intensity

        alpha = 1.0 - math.exp(
            -self.RESPONSE_SPEED * dt
        )

        self.rate_multiplier += (
            target_rate - self.rate_multiplier
        ) * alpha

        self.intensity += (
            target_intensity - self.intensity
        ) * alpha

        result = self.engine.evaluate(
            dt=dt,
            intensity=self.intensity,
            rate_multiplier=self.rate_multiplier
        )

        return {
            **result,
            "emotion": emotion,
            "emotion_rate_multiplier":
                self.rate_multiplier,
            "emotion_intensity":
                self.intensity,
            "target_rate_multiplier":
                target_rate,
            "target_intensity":
                target_intensity
        }

    def statistics(self):

        return {
            **self.engine.statistics(),
            "emotion_aware": True,
            "supported_emotions": len(self.PROFILES),
            "smooth_emotion_transitions": True,
            "continuous_breathing_phase": True,
            "role_aware": False
        }
