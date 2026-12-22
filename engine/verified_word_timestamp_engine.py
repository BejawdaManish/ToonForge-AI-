from copy import deepcopy

from hinglish_word_mapping_engine import (
    build_hinglish_word_mapping
)

from speech_normalization_engine import (
    tokenize_speech
)

from verified_dialogue_extraction_engine import (
    validate_number
)


def transfer_verified_word_timestamps(dialogue):

    mapping = build_hinglish_word_mapping(
        dialogue["expected"],
        use_ai=False
    )

    result = {
        "index": dialogue["index"],
        "speaker": dialogue["speaker"],
        "source": dialogue["expected"],
        "subtitle": mapping["subtitle"],
        "mapping": mapping,
        "audio_sha256": dialogue.get("audio_sha256"),
        "timed_words": [],
        "timed_word_count": 0,
        "timing_assigned": False,
        "review_required": True,
        "timing_mode": "dialogue_level_fallback",
        "timestamp_reference": "episode_absolute",
        "production_ready": False,
    }

    def fallback(reason):

        return {
            **result,
            "fallback_reason": reason
        }

    if dialogue.get("word_level_timing_eligible") is not True:

        return fallback("Dialogue not eligible")

    if (
        dialogue.get("status") != "EXACT_MATCH"
        or dialogue.get("exact_match") is not True
        or dialogue.get("review_required") is not False
        or dialogue.get("audio_identity_verified") is not True
        or dialogue.get("alignment_valid") is not True
    ):

        return fallback("Verification requirements not satisfied")

    if dialogue.get("timestamp_reference") != "episode_absolute":

        return fallback("Invalid timestamp reference")

    if not mapping["mapping_valid"]:

        return fallback("Invalid word mapping")

    expected_tokens = tokenize_speech(
        dialogue["expected"]
    )

    detected_tokens = tokenize_speech(
        dialogue["transcribed"]
    )

    if expected_tokens != detected_tokens:

        return fallback("Transcription mismatch")

    words = dialogue["word_timestamps"]
    mapped = mapping["mappings"]

    if (
        len(words) != len(mapped)
        or len(words) != len(expected_tokens)
        or not words
    ):

        return fallback("Word count mismatch")

    start = validate_number(
        dialogue["dialogue_start"],
        "dialogue start"
    )

    end = validate_number(
        dialogue["dialogue_end"],
        "dialogue end"
    )

    if start < 0 or end <= start:

        raise ValueError("Invalid dialogue boundaries")

    timed_words = []
    previous_end = start
    tolerance = 0.000002

    for index, (word, item) in enumerate(
        zip(words, mapped)
    ):

        if word["index"] != index or item["index"] != index:

            return fallback("Word index mismatch")

        tokens = tokenize_speech(word["word"])

        if tokens != [item["normalized_source"]]:

            return fallback("Source word mismatch")

        word_start = validate_number(
            word["start"],
            "word start"
        )

        word_end = validate_number(
            word["end"],
            "word end"
        )

        probability = validate_number(
            word["probability"],
            "word probability"
        )

        if not 0 <= probability <= 1:

            raise ValueError("Invalid word probability")

        if word_end <= word_start:

            raise ValueError("Invalid word duration")

        if word_start < start - tolerance:

            raise ValueError("Word before dialogue")

        if word_end > end + tolerance:

            raise ValueError("Word exceeds dialogue")

        if word_start < previous_end - tolerance:

            raise ValueError("Overlapping word timestamps")

        timed_words.append({
            "index": index,
            "source_word": item["source"],
            "detected_word": word["word"],
            "subtitle_word": item["subtitle"],
            "start": word_start,
            "end": word_end,
            "duration": round(
                word_end - word_start, 6
            ),
            "probability": probability,
            "review_required": item["review_required"],
            "timing_source": "verified_speech_recognition",
        })

        previous_end = word_end

    return {
        **result,
        "timed_words": timed_words,
        "timed_word_count": len(timed_words),
        "timing_assigned": True,
        "timing_mode": "verified_word_level",
        "review_required": mapping["review_required"],
        "fallback_reason": None,
    }
