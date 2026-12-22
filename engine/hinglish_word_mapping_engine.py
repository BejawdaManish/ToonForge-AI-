from protected_hinglish_engine import (
    generate_protected_hinglish
)

from speech_normalization_engine import (
    tokenize_speech
)


def build_hinglish_word_mapping(
    text,
    model="qwen2.5:7b",
    use_ai=False
):

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Invalid dialogue")

    generated = generate_protected_hinglish(
        text,
        model=model,
        use_ai=use_ai
    )

    source_words = text.split()
    subtitle_words = generated["text"].split()

    mappings = []
    reasons = []

    if len(source_words) != len(subtitle_words):

        reasons.append("Word count mismatch")

    else:

        for index, (source, subtitle) in enumerate(
            zip(source_words, subtitle_words)
        ):

            source_tokens = tokenize_speech(source)
            subtitle_tokens = tokenize_speech(subtitle)

            if (
                len(source_tokens) != 1
                or len(subtitle_tokens) != 1
            ):

                reasons.append(
                    f"Ambiguous token boundary at index {index}"
                )

                continue

            if source.isascii() and source != subtitle:

                reasons.append(
                    f"English token changed at index {index}"
                )

                continue

            individual = generate_protected_hinglish(
                source,
                model=model,
                use_ai=False
            )

            if individual["text"] != subtitle:

                reasons.append(
                    f"Word mapping mismatch at index {index}"
                )

                continue

            mappings.append({
                "index": index,
                "source": source,
                "subtitle": subtitle,
                "normalized_source": source_tokens[0],
                "normalized_subtitle": subtitle_tokens[0],
                "english_preserved": (
                    source.isascii()
                    and source == subtitle
                ),
                "review_required": individual[
                    "review_required"
                ],
            })

    valid = (
        not reasons
        and len(mappings) == len(source_words)
    )

    return {
        "source": text,
        "subtitle": generated["text"],
        "source_word_count": len(source_words),
        "subtitle_word_count": len(subtitle_words),
        "mapped_words": len(mappings) if valid else 0,
        "mappings": mappings if valid else [],
        "mapping_valid": valid,
        "mapping_mode": (
            "one_to_one"
            if valid else "dialogue_level_fallback"
        ),
        "review_required": (
            generated["review_required"]
            or not valid
            or any(
                item["review_required"]
                for item in mappings
            )
        ),
        "review_reasons": reasons,
        "backend": generated["backend"],
        "timing_assigned": False,
        "production_ready": False,
    }
