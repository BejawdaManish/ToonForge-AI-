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



# Natural Hinglish vocabulary extensions.

LOANWORDS.update({
    "नंबर": "number",
    "नम्बर": "number",
    "रिजल्ट": "result",
    "रिज़ल्ट": "result",
    "रिसल्ट": "result",
    "एग्जाम": "exam",
    "टेस्ट": "test",
    "मार्क्स": "marks",
    "क्लास": "class",
    "होमवर्क": "homework",
    "मीटिंग": "meeting",
    "मैनेजर": "manager",
    "इंटरव्यू": "interview",
    "पासवर्ड": "password",
    "मैसेज": "message",
    "चैट": "chat",
    "सेकंड": "second",
    "मिनट": "minute",
    "टाइम": "time",
    "पार्टी": "party",
})

COMMON_PRONUNCIATIONS.update({
    "बताओ": "batao",
    "दुनिया": "duniya",
    "सबसे": "sabse",
    "तेज": "tez",
    "तेज़": "tez",
    "पापा": "papa",
    "मम्मी": "mummy",
    "ऐसा": "aisa",
    "क्यों": "kyun",
    "पहले": "pehle",
    "डांटते": "daantte",
    "डाँटते": "daantte",
    "लेकिन": "lekin",
    "तुम्हारे": "tumhare",
    "कितने": "kitne",
    "आए": "aaye",
    "आये": "aaye",
    "इसलिए": "isliye",
    "इसीलिए": "isiliye",
    "तो": "toh",
    "डर": "darr",
    "हूं": "hoon",
    "हूँ": "hoon",
    "गुस्सा": "gussa",
})



# Additional natural Hinglish vocabulary.

LOANWORDS.update({
    "लेट": "late",
    "ट्रैफिक": "traffic",
    "ट्रैफ़िक": "traffic",
    "सर": "sir",
    "बस": "bus",
    "टिकट": "ticket",
    "ब्रेक": "break",
    "लंच": "lunch",
    "बॉस": "boss",
    "फाइल": "file",
    "कैमरा": "camera",
    "चार्जर": "charger",
    "बैटरी": "battery",
    "प्लान": "plan"
})

COMMON_PRONUNCIATIONS.update({
    "सपने": "sapne",
    "सपना": "sapna",
    "असली": "asli",
    "नकली": "nakli",
    "तुम्हारा": "tumhara",
    "तुम्हारी": "tumhari",
    "हमारा": "hamara",
    "हमारी": "hamari",
    "वो": "woh",
    "वह": "woh",
    "अपना": "apna",
    "अपने": "apne",
    "अपनी": "apni"
})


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
