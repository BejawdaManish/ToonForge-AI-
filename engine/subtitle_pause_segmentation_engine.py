from subtitle_phrase_segmentation_engine import (
    segment_subtitle_phrases,
    boundary_score
)

from subtitle_readability_engine import (
    analyze_subtitle_readability
)

from verified_dialogue_extraction_engine import (
    validate_number
)


def segment_with_speech_pauses(
    entry,
    minimum_pause=0.25,
    strong_pause=0.50,
    max_chars_per_line=34,
    max_lines=2
):

    minimum_pause = validate_number(
        minimum_pause, "minimum pause"
    )

    strong_pause = validate_number(
        strong_pause, "strong pause"
    )

    if not 0 < minimum_pause <= strong_pause:
        raise ValueError("Invalid pause thresholds")

    text = entry["subtitle"]

    baseline = segment_subtitle_phrases(
        text,
        max_chars_per_line=max_chars_per_line,
        max_lines=max_lines
    )

    result = {
        **baseline,
        "pause_aware": False,
        "detected_pauses": [],
        "total_pauses": 0,
        "strong_pauses": 0,
        "segmentation_mode": "text_only",
        "fallback_reason": None,
        "timing_assigned": False,
        "production_ready": False
    }

    if entry.get("word_level_enabled") is not True:

        return {
            **result,
            "fallback_reason": "Verified word timing unavailable",
            "review_required": True
        }

    if entry.get("timestamp_reference") != "episode_absolute":
        raise ValueError("Invalid timestamp reference")

    words = baseline["normalized_text"].split()
    timed_words = entry["timed_words"]

    if len(timed_words) != len(words):

        return {
            **result,
            "fallback_reason": "Word count mismatch",
            "review_required": True
        }

    if [
        word["subtitle_word"]
        for word in timed_words
    ] != words:

        return {
            **result,
            "fallback_reason": "Word text mismatch",
            "review_required": True
        }

    start = validate_number(entry["start"], "dialogue start")
    end = validate_number(entry["end"], "dialogue end")

    if start < 0 or end <= start:
        raise ValueError("Invalid dialogue boundaries")

    pauses = []
    previous_end = start

    for index, word in enumerate(timed_words):

        if word["index"] != index:
            raise ValueError("Invalid word index")

        first = validate_number(word["start"], "word start")
        last = validate_number(word["end"], "word end")

        if last <= first:
            raise ValueError("Invalid word duration")

        if first < previous_end - 0.000002:
            raise ValueError("Overlapping word timestamps")

        if first < start - 0.000002 or last > end + 0.000002:
            raise ValueError("Word outside dialogue")

        if index > 0:

            gap = round(first - previous_end, 6)

            if gap >= minimum_pause:

                pauses.append({
                    "boundary": index,
                    "after_word": words[index - 1],
                    "before_word": words[index],
                    "start": previous_end,
                    "end": first,
                    "duration": gap,
                    "strength": (
                        "strong"
                        if gap >= strong_pause
                        else "normal"
                    )
                })

        previous_end = last

    pause_map = {
        pause["boundary"]: pause
        for pause in pauses
    }

    segments = []
    position = 0
    reasons = []

    while position < len(words):

        candidates = []

        for boundary in range(position + 1, len(words) + 1):

            phrase = " ".join(words[position:boundary])

            analysis = analyze_subtitle_readability(
                phrase,
                duration=1.0,
                max_chars_per_line=max_chars_per_line,
                max_lines=max_lines
            )

            if not analysis["layout_valid"]:
                break

            score = boundary_score(words, boundary)

            pause = pause_map.get(boundary)

            if pause:

                score += (
                    150
                    if pause["strength"] == "strong"
                    else 60
                )

            candidates.append({
                "boundary": boundary,
                "text": phrase,
                "score": score,
                "lines": analysis["estimated_lines"]
            })

            if pause and pause["strength"] == "strong":
                break

        if candidates:

            selected = max(
                candidates,
                key=lambda item: (
                    item["score"],
                    item["boundary"]
                )
            )

            valid = True

        else:

            selected = {
                "boundary": position + 1,
                "text": words[position],
                "score": -100,
                "lines": [words[position]]
            }

            valid = False

            reasons.append(
                f"Oversized word at index {position}"
            )

        boundary = selected["boundary"]

        segments.append({
            "index": len(segments),
            "text": selected["text"],
            "start_word": position,
            "end_word_exclusive": boundary,
            "word_count": boundary - position,
            "character_count": len(selected["text"]),
            "boundary_score": selected["score"],
            "estimated_lines": selected["lines"],
            "layout_valid": valid,
            "pause_boundary": boundary in pause_map,
            "timing_assigned": False
        })

        position = boundary

    reconstructed = " ".join(
        segment["text"]
        for segment in segments
    )

    if reconstructed != baseline["normalized_text"]:
        raise RuntimeError("Subtitle reconstruction mismatch")

    return {
        **result,
        "segments": segments,
        "total_segments": len(segments),
        "detected_pauses": pauses,
        "total_pauses": len(pauses),
        "strong_pauses": sum(
            pause["strength"] == "strong"
            for pause in pauses
        ),
        "pause_aware": True,
        "segmentation_mode": "verified_speech_pauses",
        "layout_valid": not reasons,
        "segmentation_valid": not reasons,
        "review_required": (
            bool(reasons)
            or entry.get("review_required", True)
        ),
        "review_reasons": reasons,
        "timing_assigned": False,
        "production_ready": False
    }
