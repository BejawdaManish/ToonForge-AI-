import math

from emotion_breathing_engine import EmotionBreathingEngine


class ConversationalBreathingEngine:

    ROLE_PROFILES = {
        "speaker": 0.45,
        "listener": 0.75,
        "idle": 1.00
    }

    RESPONSE_SPEED = 5.0

    def __init__(
        self,
        character,
        phase_offset=0.0
    ):

        self.engine = EmotionBreathingEngine(
            character,
            phase_offset=phase_offset
        )

        self.reset()

    def reset(self):

        self.engine.reset()

        self.role_strength = 0.0

    def evaluate(
        self,
        dt,
        role="idle",
        emotion="neutral",
        intensity=1.0
    ):

        if not all(
            math.isfinite(v)
            for v in (dt, intensity)
        ):
            raise ValueError("Invalid breathing input")

        if dt <= 0:
            raise ValueError("Invalid time step")

        if role not in self.ROLE_PROFILES:
            raise ValueError(
                f"Invalid breathing role: {role}"
            )

        intensity = max(
            0.0, min(1.0, intensity)
        )

        target_strength = (
            self.ROLE_PROFILES[role]
            * intensity
        )

        alpha = 1.0 - math.exp(
            -self.RESPONSE_SPEED * dt
        )

        self.role_strength += (
            target_strength - self.role_strength
        ) * alpha

        result = self.engine.evaluate(
            dt=dt,
            emotion=emotion,
            intensity=self.role_strength
        )

        return {
            **result,
            "role": role,
            "role_strength": self.role_strength,
            "target_role_strength": target_strength,
            "role_aware": True
        }

    def statistics(self):

        return {
            **self.engine.statistics(),
            "role_aware": True,
            "supported_roles": 3,
            "smooth_role_transitions": True,
            "continuous_breathing_phase": True,
            "geometry_application": False,
            "phoneme_synchronization": False
        }
