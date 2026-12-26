import re
import unicodedata


class HindiTextNormalizationEngine:

    PUNCTUATION = str.maketrans({
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2026": "...",
        "\u0965": "\u0964",
        "\u00a0": " ",
        "\u200b": None,
        "\ufeff": None
    })

    DIGITS = str.maketrans({
        chr(0x0966 + index): str(index)
        for index in range(10)
    })

    @classmethod
    def normalize(cls, text, enabled=True):

        if not isinstance(text, str) or not text.strip():
            raise ValueError("Empty Hindi dialogue")

        if not enabled:
            return {
                "source": text,
                "text": text,
                "enabled": False,
                "modified": False
            }

        result = unicodedata.normalize("NFC", text)

        result = result.translate(cls.PUNCTUATION)
        result = result.translate(cls.DIGITS)

        result = " ".join(result.split())

        result = re.sub(
            r"\s+([,!?;:.\u0964])",
            r"\1",
            result
        )

        if not result:
            raise ValueError("Empty normalized dialogue")

        if any(
            unicodedata.category(char) == "Cc"
            for char in result
        ):
            raise ValueError("Unsupported control character")

        return {
            "source": text,
            "text": result,
            "enabled": True,
            "modified": result != text,
            "hindi_present": bool(
                re.search(r"[\u0904-\u0939\u0958-\u0961]", result)
            ),
            "latin_present": bool(
                re.search(r"[A-Za-z]", result)
            ),
            "word_count": len(result.split())
        }
