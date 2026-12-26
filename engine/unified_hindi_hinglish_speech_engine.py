from copy import deepcopy

from mixed_language_speech_delivery_engine import (
    MixedLanguageSpeechDeliveryEngine
)


class UnifiedHindiHinglishSpeechEngine:

    PROFILE_VERSION = 1

    @classmethod
    def prepare_dialogue(
        cls,
        dialogue,
        language="hi",
        backend="piper",
        enabled=True,
        strict=False
    ):

        if not isinstance(dialogue, list) or not dialogue:
            raise ValueError("Empty or invalid dialogue")

        if language not in {"en", "hi"}:
            raise ValueError("Unsupported language")

        if backend not in {"piper", "indic-parler"}:
            raise ValueError("Unsupported backend")

        if backend == "indic-parler" and language != "hi":
            raise ValueError("Indic Parler requires Hindi")

        active = enabled and language == "hi"

        prepared = []
        reports = []

        modified_lines = 0
        review_lines = 0
        total_converted_words = 0
        total_pronunciation_corrections = 0

        for index, line in enumerate(dialogue):

            if not isinstance(line, dict):
                raise ValueError(
                    f"Invalid dialogue line: {index}"
                )

            speaker = line.get("speaker")
            text = line.get("text")

            if not isinstance(speaker, str) or not speaker.strip():
                raise ValueError(
                    f"Invalid speaker: {index}"
                )

            if not isinstance(text, str) or not text.strip():
                raise ValueError(
                    f"Invalid dialogue text: {index}"
                )

            result = MixedLanguageSpeechDeliveryEngine.prepare(
                text,
                language=language,
                backend=backend,
                enabled=active
            )

            if result["modified"]:
                modified_lines += 1

            if result["review_required"]:

                review_lines += 1

                if strict and active:

                    raise ValueError(
                        f"Speech review required at line {index + 1}: "
                        f"{result.get('unresolved_words', [])}"
                    )

            stages = result["stages"]

            converted_words = stages.get(
                "transliteration", {}
            ).get("converted_words", 0)

            corrections = stages.get(
                "pronunciation", {}
            ).get("corrections", 0)

            total_converted_words += converted_words
            total_pronunciation_corrections += corrections

            prepared_line = deepcopy(line)

            if active:

                prepared_line["_speech_text"] = (
                    result["speech_text"]
                )

            prepared.append(prepared_line)

            reports.append({
                "index": index,
                "speaker": speaker,
                "source_text": text,
                "speech_text": result["speech_text"],
                "modified": result["modified"],
                "review_required": result["review_required"],
                "unresolved_words": result.get(
                    "unresolved_words", []
                ),
                "detected_language": result.get(
                    "detected_language", language
                ),
                "converted_words": converted_words,
                "pronunciation_corrections": corrections,
                "strategy": result["strategy"]
            })

        return {
            "profile_version": cls.PROFILE_VERSION,
            "enabled": active,
            "language": language,
            "backend": backend,
            "strict": strict,
            "dialogue": prepared,
            "total_lines": len(dialogue),
            "modified_lines": modified_lines,
            "review_lines": review_lines,
            "review_required": review_lines > 0,
            "total_converted_words": total_converted_words,
            "total_pronunciation_corrections":
                total_pronunciation_corrections,
            "line_reports": reports
        }
