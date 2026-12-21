import unicodedata


def normalize_speech_text(text):
    if not isinstance(text, str):
        raise TypeError("Speech text must be a string")

    text = unicodedata.normalize("NFC", text)
    text = text.casefold()

    normalized = []

    for char in text:
        category = unicodedata.category(char)

        if category == "Cf":
            continue

        if category.startswith("P"):
            normalized.append(" ")
        elif char.isspace():
            normalized.append(" ")
        else:
            normalized.append(char)

    return " ".join("".join(normalized).split())


def tokenize_speech(text):
    return normalize_speech_text(text).split()


def compact_speech_text(text):
    return normalize_speech_text(text).replace(" ", "")
