from protected_hinglish_engine import (
    generate_protected_hinglish
)

from speech_normalization_engine import (
    tokenize_speech
)


def build_subtitle_word_groups(
    text,
    model="qwen2.5:7b"
):

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Invalid dialogue")

    generated = generate_protected_hinglish(
        text,
        model=model,
        use_ai=False
    )

    groups = []
    speech_index = 0
    reasons = []

    for index, source in enumerate(text.split()):

        converted = generate_protected_hinglish(
            source,
            model=model,
            use_ai=False
        )

        subtitle = converted["text"]

        source_tokens = tokenize_speech(source)
        subtitle_tokens = tokenize_speech(subtitle)

        count = len(source_tokens)

        if not count:

            group_type = "punctuation_only"

        elif count == 1 and len(subtitle_tokens) == 1:

            group_type = "one_to_one"

        elif count > 1 and len(subtitle_tokens) == 1:

            group_type = "many_to_one"

        elif count == 1 and len(subtitle_tokens) > 1:

            group_type = "one_to_many"

        else:

            group_type = "compound"

        if source.isascii() and source != subtitle:

            reasons.append(
                f"English token changed at group {index}"
            )

        if count and not subtitle_tokens:

            reasons.append(
                f"Missing subtitle token at group {index}"
            )

        groups.append({
            "index": index,
            "source": source,
            "subtitle": subtitle,
            "source_tokens": source_tokens,
            "subtitle_tokens": subtitle_tokens,
            "source_token_count": count,
            "subtitle_token_count": len(subtitle_tokens),
            "speech_indices": list(
                range(speech_index, speech_index + count)
            ),
            "group_type": group_type,
            "review_required": converted["review_required"],
            "timing_assigned": False,
        })

        speech_index += count

    reconstructed = " ".join(
        group["subtitle"]
        for group in groups
    )

    if reconstructed != generated["text"]:

        reasons.append("Subtitle reconstruction mismatch")

    reconstructed_tokens = [
        token
        for group in groups
        for token in group["source_tokens"]
    ]

    if reconstructed_tokens != tokenize_speech(text):

        reasons.append("Source token reconstruction mismatch")

    if not reconstructed_tokens:

        reasons.append("No speech tokens")

    valid = not reasons

    return {
        "source": text,
        "subtitle": generated["text"],
        "groups": groups if valid else [],
        "total_groups": len(groups) if valid else 0,
        "source_token_count": speech_index,
        "grouping_valid": valid,
        "complex_groups": sum(
            group["group_type"] != "one_to_one"
            for group in groups
        ),
        "review_required": (
            generated["review_required"]
            or not valid
            or any(
                group["review_required"]
                or group["group_type"] not in {
                    "one_to_one",
                    "punctuation_only"
                }
                for group in groups
            )
        ),
        "review_reasons": reasons,
        "timing_assigned": False,
        "production_ready": False,
    }
