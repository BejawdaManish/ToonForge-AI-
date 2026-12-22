from subtitle_readability_engine import (
    analyze_subtitle_readability
)

from subtitle_pause_segmentation_engine import (
    segment_with_speech_pauses
)

from verified_dialogue_extraction_engine import (
    validate_number
)


def optimize_subtitle_reading_speed(
    entry,
    target_cps=17,
    maximum_cps=20,
    max_chars_per_line=34,
    max_lines=2
):

    start = validate_number(entry["start"], "dialogue start")
    end = validate_number(entry["end"], "dialogue end")

    if start < 0 or end <= start:
        raise ValueError("Invalid dialogue boundaries")

    duration = end - start

    baseline = analyze_subtitle_readability(
        entry["subtitle"],
        duration,
        max_chars_per_line=max_chars_per_line,
        max_lines=max_lines,
        target_cps=target_cps,
        maximum_cps=maximum_cps
    )

    segmentation = segment_with_speech_pauses(
        entry,
        max_chars_per_line=max_chars_per_line,
        max_lines=max_lines
    )

    words = baseline["normalized_text"].split()

    verified = segmentation["pause_aware"]

    timed_words = (
        entry["timed_words"]
        if verified else []
    )

    strong_boundaries = {
        pause["boundary"]
        for pause in segmentation["detected_pauses"]
        if pause["strength"] == "strong"
    }

    original_segments = segmentation["segments"]

    def analyze_candidate(first, last):

        text = " ".join(words[first:last])

        if verified:

            window_start = timed_words[first]["start"]
            window_end = timed_words[last - 1]["end"]

            available = window_end - window_start

            timing_basis = "verified_speech_window"

        elif first == 0 and last == len(words):

            available = duration

            timing_basis = "dialogue_window"

        else:

            available = None

            timing_basis = "unavailable"

        layout = analyze_subtitle_readability(
            text,
            duration=available if available is not None else duration,
            max_chars_per_line=max_chars_per_line,
            max_lines=max_lines,
            target_cps=target_cps,
            maximum_cps=maximum_cps
        )

        return {
            "text": text,
            "start_word": first,
            "end_word_exclusive": last,
            "word_count": last - first,
            "character_count": len(text),
            "estimated_lines": layout["estimated_lines"],
            "layout_valid": layout["layout_valid"],
            "available_duration": (
                round(available, 6)
                if available is not None else None
            ),
            "characters_per_second": (
                layout["characters_per_second"]
                if available is not None else None
            ),
            "reading_speed": (
                layout["reading_speed"]
                if available is not None else "UNKNOWN"
            ),
            "reading_speed_valid": (
                layout["reading_speed_valid"]
                if available is not None else None
            ),
            "minimum_reading_duration": (
                layout["minimum_reading_duration"]
            ),
            "recommended_reading_duration": (
                layout["recommended_reading_duration"]
            ),
            "timing_basis": timing_basis,
            "timing_assigned": False,
        }

    optimized = []
    merged_segments = 0

    position = 0

    while position < len(original_segments):

        original = original_segments[position]

        first = original["start_word"]
        last = original["end_word_exclusive"]

        selected = analyze_candidate(first, last)

        consumed = 1

        if verified:

            for next_position in range(
                position + 1,
                len(original_segments)
            ):

                if last in strong_boundaries:
                    break

                next_segment = original_segments[next_position]

                candidate = analyze_candidate(
                    first,
                    next_segment["end_word_exclusive"]
                )

                if not candidate["layout_valid"]:
                    break

                old_cps = selected["characters_per_second"]
                new_cps = candidate["characters_per_second"]

                if (
                    old_cps > target_cps
                    and new_cps < old_cps
                ):

                    selected = candidate

                    last = candidate["end_word_exclusive"]

                    consumed += 1

                else:
                    break

        selected["index"] = len(optimized)

        optimized.append(selected)

        merged_segments += consumed - 1

        position += consumed

    reconstructed = " ".join(
        segment["text"]
        for segment in optimized
    )

    if reconstructed != baseline["normalized_text"]:
        raise RuntimeError("Subtitle reconstruction mismatch")

    excessive = sum(
        segment["reading_speed"] == "EXCESSIVE"
        for segment in optimized
    )

    fast = sum(
        segment["reading_speed"] == "FAST"
        for segment in optimized
    )

    unknown = sum(
        segment["reading_speed"] == "UNKNOWN"
        for segment in optimized
    )

    invalid_layouts = sum(
        not segment["layout_valid"]
        for segment in optimized
    )

    reasons = []

    if excessive:
        reasons.append("Excessive segment reading speed")

    if fast:
        reasons.append("Fast segment reading speed")

    if unknown:
        reasons.append("Unverified segment duration")

    if invalid_layouts:
        reasons.append("Invalid subtitle layout")

    if not baseline["reading_speed_valid"]:
        reasons.append("Dialogue reading speed exceeds maximum")

    return {
        "source": entry["subtitle"],
        "normalized_text": baseline["normalized_text"],
        "dialogue_duration": duration,
        "baseline_readability": baseline,
        "segmentation_mode": segmentation["segmentation_mode"],
        "original_segment_count": len(original_segments),
        "optimized_segment_count": len(optimized),
        "merged_segments": merged_segments,
        "segments": optimized,
        "excessive_segments": excessive,
        "fast_segments": fast,
        "unknown_speed_segments": unknown,
        "invalid_layouts": invalid_layouts,
        "verified_word_timing": verified,
        "strong_pause_boundaries": sorted(strong_boundaries),
        "text_preserved": True,
        "timing_modified": False,
        "timing_assigned": False,
        "review_required": (
            bool(reasons)
            or segmentation["review_required"]
            or entry.get("review_required", True)
        ),
        "review_reasons": reasons,
        "production_ready": False,
    }
