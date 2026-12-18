import re
import unicodedata


class DialogueContextEngine:

    RULES = {
        "farewell": (
            "goodbye", "bye", "see you",
            "take care", "good night",
            "alvida", "phir milenge"
        ),

        "apology": (
            "sorry", "apologize", "apologise",
            "forgive me", "my mistake",
            "maaf karo", "maaf karna"
        ),

        "gratitude": (
            "thank you", "thanks",
            "grateful", "appreciate it",
            "shukriya", "dhanyavaad"
        ),

        "surprise": (
            "can't believe", "cannot believe",
            "no way", "unexpected",
            "oh my god", "unbelievable",
            "sach mein"
        ),

        "uncertainty": (
            "not sure", "maybe", "perhaps",
            "i don't know", "i do not know",
            "no idea", "possibly",
            "pata nahi", "shayad"
        ),

        "disagreement": (
            "disagree", "don't agree",
            "do not agree", "not correct",
            "that's wrong", "not true",
            "galat hai", "nahi maanta"
        ),

        "direction": (
            "look over there", "look here",
            "go there", "come here",
            "this way", "that way",
            "turn left", "turn right",
            "idhar dekho", "udhar dekho"
        ),

        "explanation": (
            "let me explain", "because",
            "for example", "in other words",
            "the reason is", "this means",
            "first of all", "samjho",
            "kyunki"
        ),

        "excitement": (
            "amazing", "awesome", "fantastic",
            "excited", "wonderful",
            "i have an idea", "let's go",
            "incredible", "great news",
            "bahut badhiya", "mazedaar"
        ),

        "emphasis": (
            "very important", "remember this",
            "must", "never forget",
            "pay attention", "make sure",
            "dhyan do", "zaroori"
        ),

        "agreement": (
            "i agree", "exactly",
            "absolutely", "that's right",
            "you are right", "correct",
            "bilkul", "sahi hai"
        ),

        "greeting": (
            "hello", "hi", "hey",
            "good morning", "good evening",
            "welcome", "namaste"
        )
    }

    QUESTION_WORDS = (
        "what", "why", "when", "where",
        "who", "which", "how",
        "can you", "could you",
        "would you", "do you",
        "are you", "is it",
        "kya", "kyun", "kaise",
        "kab", "kahan"
    )

    CONTEXTS = (
        *RULES.keys(),
        "question",
        "listening",
        "neutral"
    )

    @staticmethod
    def normalize(text):

        if not isinstance(text, str):
            raise TypeError(
                "Dialogue must be a string"
            )

        text = unicodedata.normalize(
            "NFKC", text
        )

        text = text.casefold()

        text = text.replace(
            "\u2019", "'"
        )

        return " ".join(text.split())

    @staticmethod
    def contains(text, phrase):

        pattern = (
            r"(?<!\w)"
            + re.escape(phrase)
            + r"(?!\w)"
        )

        return bool(
            re.search(pattern, text)
        )

    @classmethod
    def classify(
        cls,
        text,
        role="speaker"
    ):

        if role not in (
            "speaker", "listener"
        ):
            raise ValueError("Invalid role")

        normalized = cls.normalize(text)

        if role == "listener":

            return {
                "context": "listening",
                "matched_keywords": [],
                "role": role
            }

        if not normalized:

            return {
                "context": "neutral",
                "matched_keywords": [],
                "role": role
            }

        matches = {}

        for context, phrases in cls.RULES.items():

            found = [
                phrase
                for phrase in phrases
                if cls.contains(
                    normalized,
                    phrase
                )
            ]

            if found:
                matches[context] = found

        # Explicit dialogue intentions receive
        # priority over generic questions.

        priority = (
            "farewell",
            "apology",
            "gratitude",
            "surprise",
            "uncertainty",
            "disagreement",
            "direction",
            "explanation"
        )

        for context in priority:

            if context in matches:

                return {
                    "context": context,
                    "matched_keywords":
                        matches[context],
                    "role": role
                }

        question_matches = [
            phrase
            for phrase in cls.QUESTION_WORDS
            if (
                normalized == phrase
                or normalized.startswith(
                    phrase + " "
                )
            )
        ]

        if "?" in normalized or question_matches:

            return {
                "context": "question",
                "matched_keywords":
                    question_matches,
                "role": role
            }

        for context in cls.RULES:

            if context in matches:

                return {
                    "context": context,
                    "matched_keywords":
                        matches[context],
                    "role": role
                }

        return {
            "context": "neutral",
            "matched_keywords": [],
            "role": role
        }

    @classmethod
    def statistics(cls):

        return {
            "supported_contexts":
                len(cls.CONTEXTS),
            "rule_based_contexts":
                len(cls.RULES),
            "question_patterns":
                len(cls.QUESTION_WORDS),
            "keyword_patterns": sum(
                len(phrases)
                for phrases in cls.RULES.values()
            ),
            "external_api_required": False
        }
