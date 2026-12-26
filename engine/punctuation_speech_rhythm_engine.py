import math


class PunctuationSpeechRhythmEngine:

    ADJUSTMENTS = {
        "question": 0.08,
        "exclamation": -0.04,
        "ellipsis": 0.18,
        "comma": 0.04,
        "mixed": 0.06,
        "statement": 0.0,
        "none": 0.0
    }

    @classmethod
    def classify(cls, text):

        text = str(text).strip()
        text = text.rstrip("\"'\u201d\u2019)]}").rstrip()

        if not text:
            return "none"

        if text.endswith(("...", "\u2026")):
            return "ellipsis"

        if text.endswith(("?!", "!?")):
            return "mixed"

        if text.endswith("?"):
            return "question"

        if text.endswith("!"):
            return "exclamation"

        if text.endswith(","):
            return "comma"

        if text.endswith((".", "\u0964", "\u0965")):
            return "statement"

        return "none"

    @classmethod
    def evaluate(
        cls,
        text,
        strength=1.0,
        enabled=True
    ):

        strength = float(strength)

        if not math.isfinite(strength):
            raise ValueError("Invalid rhythm strength")

        strength = max(0.0, min(1.0, strength))

        category = cls.classify(text)

        adjustment = (
            cls.ADJUSTMENTS[category] * strength
            if enabled else 0.0
        )

        return {
            "category": category,
            "pause_adjustment": round(adjustment, 6),
            "enabled": bool(enabled)
        }
