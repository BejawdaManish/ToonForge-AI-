import re
import math


class IntelligentDialogueEmphasisEngine:

    INTENSIFIERS = {
        "very", "really", "extremely",
        "absolutely", "definitely",
        "completely", "totally",
        "especially", "never", "always",
        "बहुत", "बिल्कुल", "बेहद"
    }

    MAX_EMPHASIS = 1.0
    MAX_PITCH_ADJUSTMENT = 0.30
    MAX_TEMPO_REDUCTION = 0.02

    @classmethod
    def evaluate(
        cls,
        text,
        strength=1.0,
        enabled=True
    ):

        strength = float(strength)

        if not math.isfinite(strength):
            raise ValueError("Invalid emphasis strength")

        strength = max(0.0, min(1.0, strength))

        if not enabled:
            strength = 0.0

        text = str(text).strip()

        words = re.findall(
            r"[^\W_]+",
            text,
            flags=re.UNICODE
        )

        normalized = [
            word.lower()
            for word in words
        ]

        emphasis_words = []

        for word in words:

            if (
                word.lower() in cls.INTENSIFIERS
                or (
                    len(word) >= 3
                    and word.isupper()
                )
            ):

                if word not in emphasis_words:
                    emphasis_words.append(word)

        # Preserve complete Hindi words containing vowel marks.
        for marker in ("बहुत", "बिल्कुल", "बेहद"):

            if marker in text and marker not in emphasis_words:
                emphasis_words.append(marker)

        repetition = any(
            current == previous
            for previous, current in zip(
                normalized,
                normalized[1:]
            )
        )

        ending = text.rstrip(
            "\"'\u201d\u2019)]}"
        ).rstrip()

        punctuation_score = 0.0

        if ending.endswith(("?!", "!?")):
            punctuation_score = 0.35

        elif ending.endswith(("!!", "??")):
            punctuation_score = 0.30

        elif ending.endswith("!"):
            punctuation_score = 0.15

        word_score = min(
            0.60,
            len(emphasis_words) * 0.20
        )

        repetition_score = (
            0.25 if repetition else 0.0
        )

        emphasis = min(
            cls.MAX_EMPHASIS,
            word_score
            + repetition_score
            + punctuation_score
        ) * strength

        pitch_adjustment = round(
            emphasis * cls.MAX_PITCH_ADJUSTMENT,
            6
        )

        tempo_ratio = round(
            1.0 - emphasis * cls.MAX_TEMPO_REDUCTION,
            6
        )

        return {
            "emphasis_words": emphasis_words if enabled else [],
            "repetition": repetition if enabled else False,
            "emphasis": round(emphasis, 6),
            "pitch_adjustment": pitch_adjustment,
            "tempo_ratio": tempo_ratio,
            "enabled": bool(enabled),
            "active": emphasis > 0.0
        }
