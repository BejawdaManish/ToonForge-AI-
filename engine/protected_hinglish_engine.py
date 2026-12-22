from subtitle_character_normalization_engine import (
    normalize_special_characters
)

from english_token_protection_engine import (
    protect_english_tokens
)

from english_token_integrity_engine import (
    restore_validated_tokens
)

from unified_hinglish_engine import (
    generate_hinglish
)


def generate_protected_hinglish(
    text,
    model="qwen2.5:7b",
    use_ai=True
):

    if not isinstance(text, str) or not text.strip():

        raise ValueError("Invalid dialogue")

    normalization = normalize_special_characters(
        text
    )

    if normalization["unsupported_characters"]:

        raise ValueError(
            "Unsupported subtitle characters: "
            + repr(
                normalization["unsupported_characters"]
            )
        )

    normalized_text = normalization["text"]

    protection = protect_english_tokens(
        normalized_text
    )

    result = generate_hinglish(
        protection["protected_text"],
        model=model,
        use_ai=use_ai
    )

    restoration = restore_validated_tokens(
        result["text"],
        protection
    )

    baseline_restoration = restore_validated_tokens(
        result["baseline"],
        protection
    )

    final_text = restoration["text"]

    if not final_text.strip():

        raise ValueError("Empty subtitle output")

    if not final_text.isascii():

        raise ValueError("Non-ASCII subtitle output")

    return {
        **result,
        "source": text,
        "normalized_source": normalized_text,
        "text": final_text,
        "baseline": baseline_restoration["text"],
        "english_tokens": protection["tokens"],
        "english_token_count": protection["total_tokens"],
        "restored_tokens": restoration["restored_tokens"],
        "token_integrity": restoration["validation"],
        "normalization": normalization,
        "normalization_changes": normalization["total_changes"],
        "review_required": (
            result["review_required"]
            or normalization["review_required"]
        )
    }
