import re
from copy import deepcopy


def normalize_word(word):

    return re.sub(
        r"^[.,!?;:]+|[.,!?;:]+$",
        "",
        word
    ).casefold()


def validate_manual_word_correspondence(
    automatic_text,
    manual_text
):

    for text in (automatic_text, manual_text):

        if not isinstance(text, str) or not text.strip():
            raise ValueError("Invalid subtitle text")

        if any(char in text for char in ("{", "}", "\\")):
            raise ValueError("Unsafe subtitle text")

        if any(ord(char) < 32 for char in text):
            raise ValueError("Invalid control character")

    automatic_words = automatic_text.split()
    manual_words = manual_text.split()

    result = {
        "automatic_text": automatic_text,
        "manual_text": manual_text,
        "automatic_word_count": len(automatic_words),
        "manual_word_count": len(manual_words),
        "word_correspondence_verified": False,
        "word_highlighting_allowed": False,
        "mapping": [],
        "review_required": True,
        "production_ready": False
    }

    if len(automatic_words) != len(manual_words):

        return {
            **result,
            "reason": "Word count mismatch"
        }

    mapping = []

    for index, (automatic, manual) in enumerate(
        zip(automatic_words, manual_words)
    ):

        normalized = normalize_word(automatic)

        if not normalized or (
            normalized != normalize_word(manual)
        ):

            return {
                **result,
                "reason": f"Word mismatch at index {index}"
            }

        mapping.append({
            "index": index,
            "automatic_word": automatic,
            "manual_word": manual,
            "normalized_word": normalized
        })

    return {
        **result,
        "word_correspondence_verified": True,
        "mapping": mapping,
        "reason": None
    }


def transfer_manual_word_timings(
    automatic_text,
    manual_text,
    timed_words,
    verified_timing=False
):

    correspondence = validate_manual_word_correspondence(
        automatic_text,
        manual_text
    )

    result = {
        **correspondence,
        "timed_words": [],
        "timing_transferred": False,
        "timing_modified": False
    }

    if verified_timing is not True:

        return {
            **result,
            "reason": "Verified speech timing required"
        }

    if not correspondence["word_correspondence_verified"]:
        return result

    mapping = correspondence["mapping"]

    if len(timed_words) != len(mapping):

        return {
            **result,
            "reason": "Timed word count mismatch"
        }

    transferred = []

    for index, (timed, mapped) in enumerate(
        zip(timed_words, mapping)
    ):

        word_key = (
            "subtitle_word"
            if "subtitle_word" in timed
            else "word"
        )

        if (
            "subtitle_word" in timed
            and "word" in timed
            and timed["subtitle_word"] != timed["word"]
        ):

            return {
                **result,
                "reason": "Conflicting timed word fields"
            }

        if timed.get(word_key) != mapped["automatic_word"]:

            return {
                **result,
                "reason": f"Timed word mismatch at index {index}"
            }

        updated = deepcopy(timed)

        updated[word_key] = mapped["manual_word"]

        if "word" in updated and "subtitle_word" in updated:
            updated["word"] = mapped["manual_word"]


        transferred.append(updated)

    return {
        **result,
        "timed_words": transferred,
        "timing_transferred": True,
        "word_highlighting_allowed": True,
        "reason": None
    }
