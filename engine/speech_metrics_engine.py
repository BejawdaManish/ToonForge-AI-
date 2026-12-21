from speech_normalization_engine import (
    normalize_speech_text,
    tokenize_speech,
    compact_speech_text
)


def edit_distance(reference, hypothesis):
    previous = list(range(len(hypothesis) + 1))

    for i, ref in enumerate(reference, 1):
        current = [i]

        for j, hyp in enumerate(hypothesis, 1):
            cost = 0 if ref == hyp else 1

            current.append(min(
                previous[j] + 1,
                current[j - 1] + 1,
                previous[j - 1] + cost
            ))

        previous = current

    return previous[-1]


def calculate_wer(expected, detected):
    reference = tokenize_speech(expected)
    hypothesis = tokenize_speech(detected)

    if not reference:
        raise ValueError("Expected speech cannot be empty")

    errors = edit_distance(reference, hypothesis)

    return errors / len(reference)


def calculate_cer(expected, detected):
    reference = compact_speech_text(expected)
    hypothesis = compact_speech_text(detected)

    if not reference:
        raise ValueError("Expected speech cannot be empty")

    errors = edit_distance(reference, hypothesis)

    return errors / len(reference)


def calculate_speech_metrics(expected, detected):
    reference = tokenize_speech(expected)
    hypothesis = tokenize_speech(detected)

    wer = calculate_wer(expected, detected)
    cer = calculate_cer(expected, detected)

    return {
        "expected_words": len(reference),
        "detected_words": len(hypothesis),
        "word_count_difference": (
            len(hypothesis) - len(reference)
        ),
        "word_errors": edit_distance(
            reference, hypothesis
        ),
        "character_errors": edit_distance(
            compact_speech_text(expected),
            compact_speech_text(detected)
        ),
        "wer": round(wer, 6),
        "cer": round(cer, 6),
        "wer_percent": round(wer * 100, 2),
        "cer_percent": round(cer * 100, 2),
        "exact_match": (
            normalize_speech_text(expected)
            == normalize_speech_text(detected)
        ),
        "compact_match": (
            compact_speech_text(expected)
            == compact_speech_text(detected)
        )
    }
