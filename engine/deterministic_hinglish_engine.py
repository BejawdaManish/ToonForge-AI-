import re

from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate


DEVANAGARI = re.compile(r"[\u0900-\u097F]+")


WORD_OVERRIDES = {
    "सर": "sir",
    "आज": "aaj",
    "मैं": "main",
    "मैंने": "maine",
    "कॉलेज": "college",
    "देर": "der",
    "आया": "aaya",
    "मुझे": "mujhe",
    "सीखनी": "seekhni",
    "भाई": "bhai",
    "मेरा": "mera",
    "काम": "kaam",
    "नहीं": "nahi",
    "कर": "kar",
    "रहा": "raha",
    "है": "hai",
    "हैं": "hain",
    "था": "tha",
    "तुमने": "tumne",
    "किया": "kiya",
    "क्या": "kya",
    "हमारी": "hamari",
    "की": "ki",
    "मेरे": "mere",
    "पास": "paas",
    "सिर्फ": "sirf",
    "रुपये": "rupaye",
    "क्योंकि": "kyonki",
    "सो": "so",
    "गया": "gaya",
    "जल्दी": "jaldi",
    "चलो": "chalo",
}


def transliterate_word(word):

    if word in WORD_OVERRIDES:
        return WORD_OVERRIDES[word]

    result = transliterate(
        word,
        sanscript.DEVANAGARI,
        sanscript.ITRANS
    )

    replacements = [
        ("a\u0949", "o"),
        ("\u0949", "o"),
        ("\u0911", "o"),
        ("RRi", "ri"),
        ("R^i", "ri"),
        (".Dh", "rh"),
        (".D", "r"),
        (".N", "n"),
        ("j~n", "gy"),
        ("kSh", "ksh"),
        ("Sh", "sh"),
        ("Ch", "chh"),
        ("K", "kh"),
        ("G", "g"),
        ("A", "aa"),
        ("I", "ee"),
        ("U", "oo"),
        ("M", "n"),
        ("H", "h"),
        ("T", "t"),
        ("D", "d"),
        ("N", "n"),
    ]

    for old, new in replacements:
        result = result.replace(old, new)

    if result.endswith("a") and not result.endswith("aa"):
        result = result[:-1]

    return result.lower()


def deterministic_hinglish(text):

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Empty dialogue")

    text = text.replace("\u0964", ".")
    text = text.replace("\u0965", ".")

    for index in range(10):
        text = text.replace(
            chr(0x0966 + index),
            str(index)
        )

    result = DEVANAGARI.sub(
        lambda match: transliterate_word(match.group()),
        text
    )

    result = " ".join(result.split())

    if not result.isascii():
        raise ValueError(
            "Unsupported transliteration characters"
        )

    if not result:
        raise ValueError("Empty transliteration")

    return result
