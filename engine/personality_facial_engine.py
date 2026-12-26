import math
import os

from natural_facial_expression_profile_engine import (
    NaturalFacialExpressionProfileEngine
)

from universal_facial_engine import (
    NEUTRAL,
    EMOTIONS,
    apply_expression,
    blink_at
)


class PersonalityFacialEngine:

    def __init__(self, face, profile):

        self.face = face
        self.profile = profile

    def scale_expression(self, config, strength=1.0):

        if not math.isfinite(strength):

            raise ValueError("Invalid facial strength")

        if len(config) != len(NEUTRAL):

            raise ValueError("Invalid facial configuration")

        if not all(math.isfinite(v) for v in config):

            raise ValueError("Non-finite facial configuration")

        strength = max(0.0, min(1.0, strength))

        intensity = (
            self.profile.facial_intensity
            * strength
        )

        if not self.profile.enabled("facial_expressions"):

            intensity = 0.0

        if os.environ.get(
            "TOONFORGE_NATURAL_FACIAL_EXPRESSIONS", "0"
        ) == "1":

            adjusted = NaturalFacialExpressionProfileEngine.evaluate(
                self.profile.type,
                config,
                strength=1.0
            )

            return tuple(
                max(lower, min(upper,
                    base + (target - base) * intensity
                ))
                for base, target, (lower, upper) in zip(
                    NEUTRAL,
                    adjusted,
                    NaturalFacialExpressionProfileEngine.LIMITS
                )
            )

        return tuple(
            base + (target - base) * intensity
            for base, target in zip(NEUTRAL, config)
        )

    def apply_config(self, config, t, strength=1.0):

        if not math.isfinite(t) or t < 0:

            raise ValueError("Invalid facial animation time")

        adjusted = self.scale_expression(
            config,
            strength
        )

        blink = (
            blink_at(t)
            if self.profile.enabled("blinking")
            else 1.0
        )

        apply_expression(
            self.face,
            adjusted,
            blink
        )

        return adjusted

    def apply(self, emotion, t, strength=1.0):

        config = EMOTIONS.get(
            emotion,
            NEUTRAL
        )

        return self.apply_config(
            config,
            t,
            strength
        )

    def reset(self):

        apply_expression(
            self.face,
            NEUTRAL,
            blink=1.0
        )

    def statistics(self):

        return {
            "character": self.profile.character_id,
            "personality": self.profile.type,
            "facial_intensity": self.profile.facial_intensity,
            "expressions_enabled":
                self.profile.enabled("facial_expressions"),
            "blinking_enabled":
                self.profile.enabled("blinking")
        }
