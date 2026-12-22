import math
from pathlib import Path

from subtitle_audio_provenance_engine import (
    validate_bound_audio
)

from verified_dialogue_extraction_engine import (
    validate_number
)


def validate_synchronization(
    report,
    timeline,
    audio_directory,
    tolerance=0.000002
):

    audio_directory = Path(audio_directory)

    tolerance = validate_number(
        tolerance, "tolerance"
    )

    if not 0 <= tolerance <= 0.00001:
        raise ValueError("Invalid tolerance")

    duration = validate_number(
        report["episode_duration"],
        "episode duration"
    )

    if duration <= 0:
        raise ValueError("Invalid episode duration")

    if report["timestamp_reference"] != "episode_absolute":
        raise ValueError("Invalid timestamp reference")

    dialogues = report["dialogues"]

    if not dialogues or len(dialogues) != len(timeline):
        raise ValueError("Dialogue count mismatch")

    if report["total_dialogues"] != len(dialogues):
        raise ValueError("Incorrect dialogue total")

    if report["aligned_dialogues"] != len(dialogues):
        raise ValueError("Incorrect alignment total")

    total_words = 0
    exact_matches = 0
    review_required = 0
    verified_audio = 0
    previous_end = 0.0
    seen = set()

    for dialogue, entry in zip(dialogues, timeline):

        index = dialogue["index"]

        if type(index) is not int or index < 0:
            raise ValueError("Invalid dialogue index")

        if index in seen:
            raise ValueError("Duplicate dialogue index")

        seen.add(index)

        if index != entry["index"]:
            raise ValueError("Dialogue index mismatch")

        if dialogue["speaker"] != entry["speaker"]:
            raise ValueError("Speaker mismatch")

        if dialogue["expected"] != entry["text"]:
            raise ValueError("Dialogue text mismatch")

        if dialogue["timestamp_reference"] != "episode_absolute":
            raise ValueError("Invalid dialogue timestamp reference")

        if dialogue["alignment_valid"] is not True:
            raise ValueError("Invalid alignment status")

        if dialogue["audio_identity_verified"] is not True:
            raise ValueError("Unverified audio identity")

        validate_bound_audio(
            dialogue,
            audio_directory / f"line_{index}.wav"
        )

        verified_audio += 1

        start = validate_number(
            dialogue["dialogue_start"],
            "dialogue start"
        )

        end = validate_number(
            dialogue["dialogue_end"],
            "dialogue end"
        )

        expected_start = validate_number(
            entry["start"], "timeline start"
        )

        expected_end = validate_number(
            entry["end"], "timeline end"
        )

        if abs(start - expected_start) > tolerance:
            raise ValueError("Dialogue start mismatch")

        if abs(end - expected_end) > tolerance:
            raise ValueError("Dialogue end mismatch")

        if start < 0 or end <= start:
            raise ValueError("Invalid dialogue boundaries")

        if start < previous_end - tolerance:
            raise ValueError("Overlapping dialogues")

        if end > duration + tolerance:
            raise ValueError("Dialogue exceeds episode")

        previous_end = end

        words = dialogue["word_timestamps"]

        if len(words) != dialogue["word_count"]:
            raise ValueError("Word count mismatch")

        previous_word_end = start

        for word_index, word in enumerate(words):

            if word["index"] != word_index:
                raise ValueError("Word index mismatch")

            word_start = validate_number(
                word["start"], "word start"
            )

            word_end = validate_number(
                word["end"], "word end"
            )

            local_start = validate_number(
                word["local_start"], "local start"
            )

            local_end = validate_number(
                word["local_end"], "local end"
            )

            if local_start < 0 or local_end <= local_start:
                raise ValueError("Invalid local word timing")

            if word_start < start - tolerance:
                raise ValueError("Word before dialogue")

            if word_end > end + tolerance:
                raise ValueError("Word exceeds dialogue")

            if word_end <= word_start:
                raise ValueError("Invalid word duration")

            if word_start < previous_word_end - tolerance:
                raise ValueError("Overlapping words")

            if abs(word_start - (start + local_start)) > tolerance:
                raise ValueError("Incorrect absolute start")

            if abs(word_end - (start + local_end)) > tolerance:
                raise ValueError("Incorrect absolute end")

            previous_word_end = word_end
            total_words += 1

        if words:

            speech_start = validate_number(
                dialogue["speech_start"], "speech start"
            )

            speech_end = validate_number(
                dialogue["speech_end"], "speech end"
            )

            if abs(speech_start - words[0]["start"]) > tolerance:
                raise ValueError("Speech start mismatch")

            if abs(speech_end - words[-1]["end"]) > tolerance:
                raise ValueError("Speech end mismatch")

        else:

            if (
                dialogue["speech_start"] is not None
                or dialogue["speech_end"] is not None
            ):
                raise ValueError("Invalid empty speech boundaries")

        exact = dialogue["exact_match"]
        review = dialogue["review_required"]

        if type(exact) is not bool or type(review) is not bool:
            raise ValueError("Invalid verification flags")

        if exact == review:
            raise ValueError("Inconsistent verification status")

        if exact:

            if (
                dialogue["status"] != "EXACT_MATCH"
                or dialogue["metrics"]["exact_match"] is not True
                or not words
            ):
                raise ValueError("False exact match")

            exact_matches += 1

        else:

            if dialogue["status"] == "EXACT_MATCH":
                raise ValueError("Inconsistent exact-match status")

            review_required += 1

    if total_words != report["aligned_words"]:
        raise ValueError("Incorrect aligned word total")

    if exact_matches != report["exact_matches"]:
        raise ValueError("Incorrect exact-match total")

    if review_required != report["review_required"]:
        raise ValueError("Incorrect review total")

    return {
        "valid": True,
        "total_dialogues": len(dialogues),
        "validated_words": total_words,
        "verified_audio": verified_audio,
        "exact_matches": exact_matches,
        "review_required": review_required,
        "timing_integrity": True,
        "audio_integrity": True,
        "all_dialogues_exact": review_required == 0,
        "production_ready": False,
    }
