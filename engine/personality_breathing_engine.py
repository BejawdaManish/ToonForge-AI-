import math

from natural_breathing_engine import NaturalBreathingEngine
from chest_breathing_engine import ChestBreathingEngine
from abdominal_breathing_engine import AbdominalBreathingEngine
from personality_standing_engine import resolve_standing_profile


class PersonalityBreathingEngine:

    PROFILES = {
        "friendly":     (1.00, 0.80, 0.80),
        "energetic":    (1.35, 1.00, 0.90),
        "confident":    (0.90, 0.85, 0.75),
        "intelligent":  (0.95, 0.65, 0.70),
        "calm":         (0.75, 0.70, 0.90),
        "strict":       (0.85, 0.60, 0.55),
        "adventurous":  (1.20, 0.95, 0.85)
    }

    RESPONSE_SPEED = 4.0

    def __init__(
        self,
        character,
        phase_offset=0.0
    ):

        self.character = character

        profile = resolve_standing_profile(character)

        self.personality = profile["personality"]

        (
            self.rate_multiplier,
            self.chest_strength,
            self.abdominal_strength
        ) = self.PROFILES[self.personality]

        self.breathing = NaturalBreathingEngine(
            motion_speed=self.rate_multiplier,
            phase_offset=phase_offset
        )

        self.chest = ChestBreathingEngine()

        self.abdomen = AbdominalBreathingEngine()

        self.strength = 0.0

    def evaluate(
        self,
        dt,
        intensity=1.0,
        rate_multiplier=1.0
    ):

        if not all(
            math.isfinite(v)
            for v in (dt, intensity, rate_multiplier)
        ):
            raise ValueError("Invalid breathing input")

        if dt <= 0 or rate_multiplier <= 0:
            raise ValueError("Invalid breathing timing")

        intensity = max(0.0, min(1.0, intensity))

        alpha = 1.0 - math.exp(
            -self.RESPONSE_SPEED * dt
        )

        self.strength += (
            intensity - self.strength
        ) * alpha

        cycle = self.breathing.evaluate(
            dt=dt,
            rate_multiplier=rate_multiplier
        )

        chest = self.chest.evaluate(
            expansion=cycle["expansion"],
            strength=self.chest_strength * self.strength
        )

        abdomen = self.abdomen.evaluate(
            phase=cycle["phase"],
            dt=dt,
            strength=(
                self.abdominal_strength * self.strength
            )
        )

        return {
            "character": self.character,
            "personality": self.personality,
            "strength": self.strength,
            "cycle": cycle,
            "chest": chest,
            "abdomen": abdomen
        }

    def reset(self):

        self.breathing.reset()
        self.abdomen.reset()
        self.strength = 0.0

    def statistics(self):

        return {
            "character": self.character,
            "personality": self.personality,
            "rate_multiplier": self.rate_multiplier,
            "chest_strength": self.chest_strength,
            "abdominal_strength": self.abdominal_strength,
            "personality_breathing": True,
            "smooth_intensity_transitions": True,
            "emotion_aware": False,
            "role_aware": False,
            "geometry_application": False
        }
