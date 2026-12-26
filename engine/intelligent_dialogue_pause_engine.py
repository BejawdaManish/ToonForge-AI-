import math

from audio_enhancement_engine import dialogue_pause


class IntelligentDialoguePauseEngine:

    MIN_PAUSE = 0.12
    MAX_PAUSE = 0.90

    @classmethod
    def evaluate(
        cls,
        line,
        index,
        total,
        enabled=True,
        strength=1.0
    ):

        if total < 1 or not 0 <= index < total:
            raise ValueError("Invalid dialogue position")

        strength = float(strength)

        if not math.isfinite(strength):
            raise ValueError("Invalid pause strength")

        strength = max(0.0, min(1.0, strength))

        baseline = dialogue_pause(
            line,
            index,
            total
        )

        if not enabled or strength == 0.0:
            return baseline

        # Preserve existing ending and punchline timing.
        if index >= total - 2:
            return baseline

        text = str(line.get("text", "")).strip()

        word_count = len(text.split())

        if word_count == 0:
            return baseline

        adjustment = 0.0

        if word_count <= 3:
            adjustment -= 0.06

        elif word_count <= 6:
            adjustment -= 0.02

        elif word_count >= 15:
            adjustment += 0.12

        elif word_count >= 10:
            adjustment += 0.06

        pause = baseline + adjustment * strength

        return round(
            max(
                cls.MIN_PAUSE,
                min(cls.MAX_PAUSE, pause)
            ),
            6
        )
