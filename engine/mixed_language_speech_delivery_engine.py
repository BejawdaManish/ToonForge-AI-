import re

from hindi_text_normalization_engine import (
    HindiTextNormalizationEngine
)

from hinglish_language_detection_engine import (
    HinglishLanguageDetectionEngine
)

from context_aware_transliteration_engine import (
    ContextAwareTransliterationEngine
)

from hindi_pronunciation_correction_engine import (
    HindiPronunciationCorrectionEngine
)


class MixedLanguageSpeechDeliveryEngine:

    SUPPORTED_BACKENDS = frozenset({
        "piper",
        "indic-parler"
    })

    @classmethod
    def prepare(
        cls,
        text,
        language="hi",
        backend="piper",
        enabled=True
    ):

        if not isinstance(text, str) or not text.strip():
            raise ValueError("Empty dialogue")

        if language not in {"en", "hi"}:
            raise ValueError("Unsupported language")

        if backend not in cls.SUPPORTED_BACKENDS:
            raise ValueError("Unsupported backend")

        if backend == "indic-parler" and language != "hi":
            raise ValueError(
                "Indic Parler requires Hindi production"
            )

        if not enabled or language == "en":

            return {
                "source": text,
                "speech_text": text,
                "language": language,
                "backend": backend,
                "enabled": False,
                "modified": False,
                "review_required": False,
                "strategy": "original_text",
                "stages": {}
            }

        normalization = (
            HindiTextNormalizationEngine.normalize(text)
        )

        detection = (
            HinglishLanguageDetectionEngine.detect(
                normalization["text"]
            )
        )

        transliteration = (
            ContextAwareTransliterationEngine.transliterate(
                normalization["text"]
            )
        )

        convert_loanwords = backend == "piper"

        pronunciation = (
            HindiPronunciationCorrectionEngine.correct(
                transliteration["text"],
                language="hi",
                convert_loanwords=convert_loanwords
            )
        )

        speech_text = pronunciation["text"]

        remaining = (
            HinglishLanguageDetectionEngine.detect(
                speech_text
            )
        )

        unresolved_words = []

        for token in remaining["tokens"]:

            category = token["language"]

            if backend == "piper":

                if category in {
                    "roman_hindi",
                    "english",
                    "ambiguous",
                    "unknown"
                }:
                    unresolved_words.append(
                        token["text"]
                    )

            elif category in {
                "roman_hindi",
                "ambiguous",
                "unknown"
            }:

                unresolved_words.append(
                    token["text"]
                )

        unresolved_words = list(
            dict.fromkeys(unresolved_words)
        )

        hindi_present = bool(
            re.search(
                r"[\u0904-\u0939\u0958-\u0961]",
                speech_text
            )
        )

        latin_present = bool(
            re.search(
                r"[A-Za-z]",
                speech_text
            )
        )

        review_required = (
            bool(unresolved_words)
            or not hindi_present
        )

        strategy = (
            "hindi_phonetic_preparation"
            if backend == "piper"
            else "native_mixed_language"
        )

        return {
            "source": text,
            "speech_text": speech_text,
            "language": language,
            "backend": backend,
            "enabled": True,
            "modified": speech_text != text,
            "detected_language": detection["language"],
            "strategy": strategy,
            "hindi_present": hindi_present,
            "latin_present": latin_present,
            "unresolved_words": unresolved_words,
            "review_required": review_required,
            "stages": {
                "normalization": normalization,
                "detection": detection,
                "transliteration": transliteration,
                "pronunciation": pronunciation
            }
        }
