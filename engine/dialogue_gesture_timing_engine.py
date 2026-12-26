import math
import re


class DialogueGestureTimingEngine:

    CONTEXT_BIAS = {
        "question": -0.10,
        "explanation": -0.04,
        "emphasis": 0.10,
        "excitement": 0.12,
        "surprise": 0.12,
        "apology": -0.08,
        "uncertainty": -0.06,
        "agreement": 0.06,
        "disagreement": 0.08
    }

    @classmethod
    def evaluate(
        cls,
        elapsed,
        duration,
        dialogue,
        context="neutral",
        role="speaker",
        strength=1.0,
        enabled=True
    ):

        if not all(
            math.isfinite(v)
            for v in (elapsed, duration, strength)
        ):
            raise ValueError("Invalid dialogue timing")

        if duration <= 0:
            raise ValueError("Invalid duration")

        if not isinstance(dialogue, str):
            raise ValueError("Invalid dialogue")

        progress = max(
            0.0, min(1.0, elapsed / duration)
        )

        words = re.findall(r"\b\w+\b", dialogue)
        word_count = len(words)

        strength = max(0.0, min(1.0, strength))

        bias = 0.0

        if enabled and role == "speaker" and word_count:

            bias = cls.CONTEXT_BIAS.get(context, 0.0)

            if word_count <= 3:
                bias += 0.05

            elif word_count >= 12:
                bias -= 0.04

            if dialogue.rstrip().endswith("?"):
                bias -= 0.03

            elif dialogue.rstrip().endswith("!"):
                bias += 0.03

            bias = max(-0.15, min(0.15, bias))
            bias *= strength

        envelope = (
            16.0
            * progress ** 2
            * (1.0 - progress) ** 2
        )

        adjusted = max(
            0.0,
            min(1.0, progress + bias * envelope)
        )

        return {
            "original_progress": progress,
            "adjusted_progress": adjusted,
            "adjusted_time": adjusted * duration,
            "duration": duration,
            "word_count": word_count,
            "timing_bias": bias
        }
