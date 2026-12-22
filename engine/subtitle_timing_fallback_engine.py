from copy import deepcopy

from subtitle_word_grouping_engine import (
    build_subtitle_word_groups
)

from verified_word_timestamp_engine import (
    transfer_verified_word_timestamps
)

from verified_dialogue_extraction_engine import (
    validate_number
)


def resolve_subtitle_timing(dialogue):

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

    if dialogue.get("timestamp_reference") != "episode_absolute":

        raise ValueError("Invalid timestamp reference")

    grouping = build_subtitle_word_groups(
        dialogue["expected"]
    )

    result = {
        "index": dialogue["index"],
        "speaker": dialogue["speaker"],
        "source": dialogue["expected"],
        "subtitle": grouping["subtitle"],
        "start": start,
        "end": end,
        "duration": round(end - start, 6),
        "audio_sha256": dialogue.get("audio_sha256"),
        "grouping": grouping,
        "timed_words": [],
        "timed_word_count": 0,
        "word_level_enabled": False,
        "dialogue_level_enabled": True,
        "review_required": True,
        "timing_mode": "dialogue_level_fallback",
        "timestamp_reference": "episode_absolute",
        "timing_source": "dialogue_timeline",
        "production_ready": False,
    }

    def fallback(reason):

        return {
            **result,
            "fallback_reason": reason
        }

    if dialogue.get("audio_identity_verified") is not True:

        raise ValueError("Unverified audio identity")

    if dialogue.get("alignment_valid") is not True:

        raise ValueError("Invalid dialogue alignment")

    if dialogue.get("word_level_timing_eligible") is not True:

        return fallback("Speech verification requires review")

    if not grouping["grouping_valid"]:

        return fallback("Invalid subtitle grouping")

    if grouping["complex_groups"]:

        return fallback("Complex word grouping requires review")

    transferred = transfer_verified_word_timestamps(
        dialogue
    )

    if not transferred["timing_assigned"]:

        return fallback(
            transferred["fallback_reason"]
            or "Word timing unavailable"
        )

    if transferred["subtitle"] != grouping["subtitle"]:

        return fallback("Subtitle reconstruction mismatch")

    return {
        **result,
        "timed_words": deepcopy(
            transferred["timed_words"]
        ),
        "timed_word_count": transferred["timed_word_count"],
        "word_level_enabled": True,
        "dialogue_level_enabled": True,
        "review_required": (
            transferred["review_required"]
            or grouping["review_required"]
        ),
        "timing_mode": "verified_word_level",
        "timing_source": "verified_speech_recognition",
        "fallback_reason": None,
    }
