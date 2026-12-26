import re


class DialogueIntentRecognitionEngine:

    PATTERNS = {
        "apology": (
            r"\b(?:sorry|apologize|apologise|forgive me|my apologies)\b",
        ),
        "disagreement": (
            r"\b(?:i disagree|i don.t agree|not true|you.re wrong|"
            r"that.s wrong|absolutely not)\b",
        ),
        "request": (
            r"^(?:please|could you|would you|can you|kindly)\b",
        ),
        "uncertainty": (
            r"\b(?:maybe|perhaps|not sure|i wonder|i guess)\b",
        ),
        "agreement": (
            r"^(?:yes|exactly|correct|absolutely|of course|"
            r"that.s correct|i agree)\b",
        ),
        "explanation": (
            r"\b(?:because|therefore|the reason|that.s why|"
            r"which means|in other words)\b",
        )
    }

    HINDI_MARKERS = {
        "apology": ("माफ़ करना", "माफ करना", "माफ़ कीजिए"),
        "request": ("कृपया",),
        "uncertainty": ("शायद", "पता नहीं"),
        "disagreement": ("मैं सहमत नहीं", "यह गलत है"),
        "explanation": ("क्योंकि", "इसलिए"),
    }

    @classmethod
    def evaluate(cls, text, enabled=True):

        original = str(text).strip()

        normalized = original.lower().replace(
            "\u2019", "'"
        )

        normalized = re.sub(
            r"\s+", " ", normalized
        )

        ending = normalized.rstrip(
            "\"'\u201d\u2019)]}"
        ).rstrip()

        intent = "statement"
        matched_rule = "default"

        if enabled and normalized:

            if re.match(
                r"^(?:please|could you|would you|can you|kindly)\b",
                normalized
            ):

                intent = "request"
                matched_rule = "request_prefix"

            elif ending.endswith("?"):

                intent = "question"
                matched_rule = "question_mark"

            else:

                for category, patterns in cls.PATTERNS.items():

                    if any(
                        re.search(pattern, normalized)
                        for pattern in patterns
                    ):

                        intent = category
                        matched_rule = "english_pattern"
                        break

                if intent == "statement":

                    for category, markers in cls.HINDI_MARKERS.items():

                        if any(
                            marker in normalized
                            for marker in markers
                        ):

                            intent = category
                            matched_rule = "hindi_marker"
                            break

                if (
                    intent == "statement"
                    and ending.endswith("!")
                ):

                    intent = "exclamation"
                    matched_rule = "exclamation_mark"

        return {
            "intent": intent,
            "matched_rule": matched_rule,
            "word_count": len(normalized.split()),
            "enabled": bool(enabled)
        }
