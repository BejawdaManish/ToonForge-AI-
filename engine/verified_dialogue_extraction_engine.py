import math
from copy import deepcopy

from speech_normalization_engine import (
    normalize_speech_text,
    tokenize_speech,
)

from speech_metrics_engine import calculate_speech_metrics


def validate_number(value, name):

    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
    ):
        raise ValueError(f"Invalid {name}")

    return float(value)


def extract_verified_dialogue(record, dialogue):

    if not isinstance(record, dict):
        raise ValueError("Invalid verification record")

    if not isinstance(dialogue, dict):
        raise ValueError("Invalid dialogue")

    index = dialogue["index"]
    speaker = dialogue["speaker"]
    expected = dialogue["text"]

    if "index" in record and record["index"] != index:
        raise ValueError("Dialogue index mismatch")

    if "speaker" in record and record["speaker"] != speaker:
        raise ValueError("Speaker mismatch")

    if normalize_speech_text(record["expected"]) != (
        normalize_speech_text(expected)
    ):
        raise ValueError("Expected dialogue mismatch")

    duration = validate_number(
        record["duration"], "audio duration"
    )

    if duration <= 0:
        raise ValueError("Invalid audio duration")

    transcribed = record["transcribed"]

    metrics = calculate_speech_metrics(
        expected,
        transcribed
    )

    status = record["status"]

    if status not in (
        "EXACT_MATCH",
        "REVIEW_REQUIRED",
        "NO_SPEECH_DETECTED"
    ):
        raise ValueError("Unknown verification status")

    if status == "EXACT_MATCH" and not metrics["exact_match"]:
        raise ValueError("False exact-match status")

    timestamps = record["word_timestamps"]

    if not isinstance(timestamps, list):
        raise ValueError("Invalid word timestamps")

    words = []
    previous_end = 0.0

    for word_index, item in enumerate(timestamps):

        word = item["word"]

        if not isinstance(word, str) or not word.strip():
            raise ValueError("Invalid detected word")

        start = validate_number(item["start"], "word start")
        end = validate_number(item["end"], "word end")

        probability = validate_number(
            item["probability"],
            "word probability"
        )

        if start < 0 or end <= start:
            raise ValueError("Invalid word timing")

        if start < previous_end - 0.000001:
            raise ValueError("Overlapping word timestamps")

        if end > duration + 0.0001:
            raise ValueError("Word exceeds audio duration")

        if not 0 <= probability <= 1:
            raise ValueError("Invalid word probability")

        words.append({
            "index": word_index,
            "word": word.strip(),
            "start": start,
            "end": end,
            "probability": probability,
        })

        previous_end = end

    timestamp_text = " ".join(
        item["word"] for item in words
    )

    timestamp_match = (
        tokenize_speech(timestamp_text)
        == tokenize_speech(transcribed)
    )

    if not timestamp_match:
        raise ValueError("Timestamp transcription mismatch")

    if status == "EXACT_MATCH" and not words:
        raise ValueError("Exact match without timestamps")

    exact_match = (
        status == "EXACT_MATCH"
        and metrics["exact_match"]
        and timestamp_match
        and bool(words)
    )

    return {
        "index": index,
        "speaker": speaker,
        "expected": expected,
        "transcribed": transcribed,
        "audio": record.get("audio"),
        "duration": duration,
        "status": status,
        "exact_match": exact_match,
        "review_required": not exact_match,
        "review_reasons": deepcopy(
            record.get("review_reasons", [])
        ),
        "metrics": metrics,
        "word_count": len(words),
        "word_timestamps": words,
        "speech_start": words[0]["start"] if words else None,
        "speech_end": words[-1]["end"] if words else None,
        "timestamp_reference": "dialogue_local",
        "audio_identity_verified": False,
        "production_ready": False,
    }


def extract_episode_dialogues(report, timeline):

    records = report["dialogues"]

    if len(records) != len(timeline):
        raise ValueError("Dialogue count mismatch")

    indexed = {}

    for record in records:

        index = record["index"]

        if index in indexed:
            raise ValueError("Duplicate verification index")

        indexed[index] = record

    results = []
    seen = set()

    for dialogue in timeline:

        index = dialogue["index"]

        if index in seen:
            raise ValueError("Duplicate timeline index")

        seen.add(index)

        if index not in indexed:
            raise ValueError("Missing verification record")

        result = extract_verified_dialogue(
            indexed[index],
            dialogue
        )

        results.append(result)

    return {
        "total_dialogues": len(results),
        "exact_matches": sum(
            item["exact_match"] for item in results
        ),
        "review_required": sum(
            item["review_required"] for item in results
        ),
        "dialogues": results,
        "production_ready": False,
    }
