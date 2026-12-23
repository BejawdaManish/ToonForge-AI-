import re


def validate_spoken_dialogue(text):

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Empty spoken dialogue")

    text = text.strip()

    if any(char in text for char in "\r\n"):
        raise ValueError("Multiline dialogue is not allowed")

    if re.search(r"[\(\)\[\]\{\}*]", text):
        raise ValueError("Stage directions are not allowed")

    if re.match(r"^[\w .'-]{1,40}:\s*", text):
        raise ValueError("Embedded speaker label is not allowed")

    if not 3 <= len(text.split()) <= 12:
        raise ValueError("Dialogue requires 3 to 12 words")

    return text


def is_valid_spoken_dialogue(text):

    try:
        validate_spoken_dialogue(text)
        return True
    except ValueError:
        return False
