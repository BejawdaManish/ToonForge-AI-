import re

from deterministic_hinglish_engine import (
    deterministic_hinglish,
    transliterate_word
)


LOANWORDS = {
    "डॉक्टर": "doctor",
    "ऑफिस": "office",
    "बॉल": "ball",
    "कंप्यूटर": "computer",
    "फ़ोन": "phone",
    "फोन": "phone",
    "ट्रेन": "train",
    "स्कूल": "school",
    "मोबाइल": "mobile",
    "इंटरनेट": "internet",
    "वीडियो": "video",
    "गेम": "game",
    "प्रोजेक्ट": "project",
    "लैपटॉप": "laptop",
    "टीचर": "teacher",
    "स्टूडेंट": "student",
}


COMMON_PRONUNCIATIONS = {
    "में": "mein",
    "कहाँ": "kahan",
    "चाहिए": "chahiye",
    "गई": "gayi",
    "जाएंगे": "jayenge",
    "कृपया": "kripya",
    "हम": "hum",
    "कह": "keh",
    "तुम्हें": "tumhein",
}


DEVANAGARI_WORD = re.compile(
    r"[\u0900-\u0963\u0971-\u097F]+"
)


def refine_word(word):

    if word in LOANWORDS:
        return LOANWORDS[word]

    if word in COMMON_PRONUNCIATIONS:
        return COMMON_PRONUNCIATIONS[word]

    result = transliterate_word(word)

    if result.endswith("ee"):
        result = result[:-2] + "i"

    if result.endswith("aa"):
        result = result[:-2] + "a"

    result = result.replace("chchh", "chh")

    return result


def natural_hinglish(text):

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Empty dialogue")

    text = text.replace("\u0964", ".")
    text = text.replace("\u0965", ".")

    for index in range(10):

        text = text.replace(
            chr(0x0966 + index),
            str(index)
        )

    result = DEVANAGARI_WORD.sub(
        lambda match: refine_word(match.group()),
        text
    )

    result = " ".join(result.split())

    if not result.isascii():
        raise ValueError(
            "Unsupported subtitle characters"
        )

    return result
