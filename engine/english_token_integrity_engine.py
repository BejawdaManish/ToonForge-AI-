import re

from english_token_protection_engine import (
    restore_english_tokens
)


def validate_token_integrity(text, protection):

    if not isinstance(text, str):
        raise ValueError("Invalid subtitle text")

    mapping = protection["mapping"]
    prefix = protection["prefix"]

    expected = list(mapping)

    pattern = re.compile(
        re.escape(prefix) + r"\d{6,}END"
    )

    detected = pattern.findall(text)

    missing = [
        token for token in expected
        if token not in detected
    ]

    duplicates = [
        token for token in dict.fromkeys(detected)
        if detected.count(token) > 1
    ]

    unexpected = [
        token for token in detected
        if token not in mapping
    ]

    reordered = (
        not missing
        and not duplicates
        and not unexpected
        and detected != expected
    )

    remaining = pattern.sub("", text)

    malformed = prefix.lower() in remaining.lower()

    valid = (
        not missing
        and not duplicates
        and not unexpected
        and not reordered
        and not malformed
        and detected == expected
    )

    return {
        "valid": valid,
        "expected_count": len(expected),
        "detected_count": len(detected),
        "missing": missing,
        "duplicates": duplicates,
        "unexpected": unexpected,
        "reordered": reordered,
        "malformed": malformed,
        "review_required": not valid
    }


def restore_validated_tokens(text, protection):

    report = validate_token_integrity(
        text,
        protection
    )

    if not report["valid"]:

        raise ValueError(
            f"Token integrity validation failed: {report}"
        )

    restored = restore_english_tokens(
        text,
        protection
    )

    return {
        "text": restored,
        "validation": report,
        "restored_tokens": report["expected_count"]
    }
