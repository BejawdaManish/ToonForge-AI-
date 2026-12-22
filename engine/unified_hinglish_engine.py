import re

from hinglish_pronunciation_engine import (
    natural_hinglish,
    refine_word
)

from hinglish_ai_refinement_engine import (
    request_refinements
)

from hinglish_word_validation_engine import (
    validate_refinements,
    PROTECTED_WORDS
)


HINDI_WORD = re.compile(
    r"[\u0900-\u0963\u0971-\u097F]+"
)


def render_subtitle(text, mapping):

    result = HINDI_WORD.sub(
        lambda match: mapping[match.group()],
        text
    )

    result = result.replace("\u0964", ".")
    result = result.replace("\u0965", ".")

    for index in range(10):

        result = result.replace(
            chr(0x0966 + index),
            str(index)
        )

    result = " ".join(result.split())

    if not result or not result.isascii():
        raise ValueError("Invalid subtitle output")

    return result


def generate_hinglish(
    text,
    model="qwen2.5:7b",
    use_ai=True
):

    baseline = natural_hinglish(text)

    words = list(dict.fromkeys(
        HINDI_WORD.findall(text)
    ))

    unknown_words = [
        word for word in words
        if word not in PROTECTED_WORDS
    ]

    candidates = {
        word: PROTECTED_WORDS.get(
            word,
            refine_word(word)
        )
        for word in words
    }

    backend = "deterministic"
    error = None

    if use_ai and unknown_words:

        try:

            refined = request_refinements(
                unknown_words,
                model
            )

            if set(refined) != set(unknown_words):
                raise ValueError(
                    "Refinement vocabulary mismatch"
                )

            candidates.update(refined)

            backend = "hybrid_validated"

        except Exception as exc:

            backend = "deterministic_fallback"
            error = str(exc)

    validation = validate_refinements(
        candidates
    )

    subtitle = render_subtitle(
        text,
        validation["words"]
    )

    return {
        "source": text,
        "text": subtitle,
        "baseline": baseline,
        "backend": backend,
        "total_words": len(words),
        "protected_words": validation["protected"],
        "unknown_words": len(unknown_words),
        "rejected_words": validation["rejected"],
        "review_required": (
            validation["review_required"]
        ),
        "word_reports": validation["reports"],
        "error": error
    }
