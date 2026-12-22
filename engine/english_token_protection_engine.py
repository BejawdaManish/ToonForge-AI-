import re


TOKEN_PATTERN = re.compile(
    r"[\x21-\x7E]+"
)


def extract_protected_tokens(text):

    if not isinstance(text, str):
        raise ValueError("Invalid dialogue type")

    tokens = []

    for index, match in enumerate(
        TOKEN_PATTERN.finditer(text)
    ):

        tokens.append({
            "index": index,
            "text": match.group(),
            "start": match.start(),
            "end": match.end()
        })

    return tokens


def protect_english_tokens(text):

    if not isinstance(text, str):
        raise ValueError("Invalid dialogue type")

    tokens = extract_protected_tokens(text)

    prefix = "TFPROTECTEDTOKEN"

    while prefix in text:
        prefix += "X"

    mapping = {}

    parts = []

    cursor = 0

    for token in tokens:

        placeholder = (
            f"{prefix}{token['index']:06d}END"
        )

        parts.append(
            text[cursor:token["start"]]
        )

        parts.append(placeholder)

        mapping[placeholder] = token["text"]

        cursor = token["end"]

    parts.append(text[cursor:])

    return {
        "source": text,
        "protected_text": "".join(parts),
        "tokens": tokens,
        "mapping": mapping,
        "prefix": prefix,
        "total_tokens": len(tokens)
    }


def restore_english_tokens(text, protection):

    if not isinstance(text, str):
        raise ValueError("Invalid protected text")

    mapping = protection["mapping"]

    if not mapping:
        return text

    pattern = re.compile(
        re.escape(protection["prefix"])
        + r"\d{6,}END"
    )

    detected = pattern.findall(text)

    expected = list(mapping)

    if detected != expected:

        raise ValueError(
            "Protected token integrity violation"
        )

    restored = pattern.sub(
        lambda match: mapping[match.group()],
        text
    )

    return restored
