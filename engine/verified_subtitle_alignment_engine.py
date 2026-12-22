from copy import deepcopy

from verified_dialogue_extraction_engine import (
    validate_number
)


def align_verified_dialogue(
    verified,
    timeline,
    duration_tolerance=0.002
):

    if verified["index"] != timeline["index"]:
        raise ValueError("Dialogue index mismatch")

    if verified["speaker"] != timeline["speaker"]:
        raise ValueError("Speaker mismatch")

    if verified["expected"] != timeline["text"]:
        raise ValueError("Dialogue text mismatch")

    if verified["timestamp_reference"] != "dialogue_local":
        raise ValueError("Invalid timestamp reference")

    start = validate_number(
        timeline["start"], "timeline start"
    )

    end = validate_number(
        timeline["end"], "timeline end"
    )

    duration = validate_number(
        verified["duration"], "audio duration"
    )

    tolerance = validate_number(
        duration_tolerance, "duration tolerance"
    )

    if tolerance < 0:
        raise ValueError("Invalid duration tolerance")

    if start < 0 or end <= start or duration <= 0:
        raise ValueError("Invalid timeline boundaries")

    if abs((end - start) - duration) > tolerance:
        raise ValueError("Audio timeline duration mismatch")

    words = []
    previous_end = start

    for word in verified["word_timestamps"]:

        local_start = validate_number(
            word["start"], "local word start"
        )

        local_end = validate_number(
            word["end"], "local word end"
        )

        if local_start < 0 or local_end <= local_start:
            raise ValueError("Invalid local word timing")

        if local_end > duration + 0.0001:
            raise ValueError("Word exceeds audio duration")

        absolute_start = start + local_start
        absolute_end = start + local_end

        if absolute_start < previous_end - 0.000001:
            raise ValueError("Overlapping aligned words")

        if absolute_end > end + 0.000001:
            raise ValueError("Word exceeds dialogue boundary")

        words.append({
            **deepcopy(word),
            "local_start": local_start,
            "local_end": local_end,
            "start": round(absolute_start, 6),
            "end": round(absolute_end, 6),
        })

        previous_end = absolute_end

    return {
        **deepcopy(verified),
        "dialogue_start": start,
        "dialogue_end": end,
        "dialogue_duration": end - start,
        "word_timestamps": words,
        "speech_start": words[0]["start"] if words else None,
        "speech_end": words[-1]["end"] if words else None,
        "timestamp_reference": "episode_absolute",
        "alignment_valid": True,
        "timing_source": "speech_recognition",
        "production_ready": False,
    }


def align_episode_dialogues(
    extracted,
    timeline,
    episode_duration
):

    episode_duration = validate_number(
        episode_duration, "episode duration"
    )

    if episode_duration <= 0:
        raise ValueError("Invalid episode duration")

    dialogues = extracted["dialogues"]

    if len(dialogues) != len(timeline):
        raise ValueError("Dialogue count mismatch")

    indexed = {}

    for dialogue in dialogues:

        index = dialogue["index"]

        if index in indexed:
            raise ValueError("Duplicate dialogue index")

        indexed[index] = dialogue

    results = []
    seen = set()
    previous_end = 0.0

    for entry in timeline:

        index = entry["index"]

        if index in seen:
            raise ValueError("Duplicate timeline index")

        seen.add(index)

        if index not in indexed:
            raise ValueError("Missing extracted dialogue")

        result = align_verified_dialogue(
            indexed[index],
            entry
        )

        if result["dialogue_start"] < previous_end - 0.000001:
            raise ValueError("Overlapping episode dialogues")

        if result["dialogue_end"] > episode_duration:
            raise ValueError("Dialogue exceeds episode duration")

        results.append(result)

        previous_end = result["dialogue_end"]

    return {
        "episode_duration": episode_duration,
        "total_dialogues": len(results),
        "aligned_dialogues": len(results),
        "aligned_words": sum(
            len(item["word_timestamps"])
            for item in results
        ),
        "exact_matches": sum(
            item["exact_match"] for item in results
        ),
        "review_required": sum(
            item["review_required"] for item in results
        ),
        "timestamp_reference": "episode_absolute",
        "dialogues": results,
        "production_ready": False,
    }
