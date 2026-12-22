from copy import deepcopy

from subtitle_phrase_segmentation_engine import (
    boundary_score
)

from subtitle_reading_speed_engine import (
    optimize_subtitle_reading_speed
)


def build_two_line_layout(
    text,
    max_chars_per_line=34
):

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Invalid subtitle text")

    if type(max_chars_per_line) is not int or max_chars_per_line <= 0:
        raise ValueError("Invalid line width")

    normalized = " ".join(text.split())

    words = normalized.split()

    result = {
        "source": text,
        "normalized_text": normalized,
        "max_chars_per_line": max_chars_per_line,
        "max_lines": 2,
        "timing_modified": False,
        "production_ready": False
    }

    if len(normalized) <= max_chars_per_line:

        return {
            **result,
            "lines": [normalized],
            "formatted_text": normalized,
            "line_count": 1,
            "line_lengths": [len(normalized)],
            "balance_difference": 0,
            "break_word_index": None,
            "layout_valid": True,
            "text_preserved": True,
            "review_required": False,
            "review_reasons": []
        }

    candidates = []

    for position in range(1, len(words)):

        first = " ".join(words[:position])
        second = " ".join(words[position:])

        if len(first) > max_chars_per_line:
            continue

        if len(second) > max_chars_per_line:
            continue

        difference = abs(len(first) - len(second))

        grammatical_score = boundary_score(
            words,
            position
        )

        orphan_penalty = (
            20
            if min(position, len(words) - position) == 1
            else 0
        )

        score = (
            grammatical_score
            - difference * 2
            - orphan_penalty
        )

        candidates.append({
            "position": position,
            "lines": [first, second],
            "difference": difference,
            "score": score
        })

    if not candidates:

        return {
            **result,
            "lines": [normalized],
            "formatted_text": normalized,
            "line_count": 1,
            "line_lengths": [len(normalized)],
            "balance_difference": 0,
            "break_word_index": None,
            "layout_valid": False,
            "text_preserved": True,
            "review_required": True,
            "review_reasons": [
                "Text cannot fit within two lines"
            ]
        }

    selected = max(
        candidates,
        key=lambda item: (
            item["score"],
            -item["difference"],
            item["position"]
        )
    )

    lines = selected["lines"]

    if " ".join(lines) != normalized:
        raise RuntimeError("Subtitle text changed")

    return {
        **result,
        "lines": lines,
        "formatted_text": "\n".join(lines),
        "line_count": 2,
        "line_lengths": [
            len(line)
            for line in lines
        ],
        "balance_difference": selected["difference"],
        "break_word_index": selected["position"],
        "layout_valid": True,
        "text_preserved": True,
        "review_required": False,
        "review_reasons": []
    }


def apply_two_line_layout(
    entry,
    max_chars_per_line=34,
    target_cps=17,
    maximum_cps=20
):

    optimized = optimize_subtitle_reading_speed(
        entry,
        target_cps=target_cps,
        maximum_cps=maximum_cps,
        max_chars_per_line=max_chars_per_line,
        max_lines=2
    )

    segments = []

    for original in optimized["segments"]:

        segment = deepcopy(original)

        layout = build_two_line_layout(
            segment["text"],
            max_chars_per_line=max_chars_per_line
        )

        segment["layout"] = layout

        segment["formatted_text"] = layout["formatted_text"]

        segment["layout_valid"] = layout["layout_valid"]

        segment["layout_review_required"] = (
            layout["review_required"]
        )

        segments.append(segment)

    reconstructed = " ".join(
        " ".join(segment["layout"]["lines"])
        for segment in segments
    )

    if reconstructed != optimized["normalized_text"]:
        raise RuntimeError("Subtitle reconstruction mismatch")

    invalid_layouts = sum(
        not segment["layout_valid"]
        for segment in segments
    )

    reasons = list(optimized["review_reasons"])

    if invalid_layouts:

        if "Invalid subtitle layout" not in reasons:
            reasons.append("Invalid subtitle layout")

    return {
        **optimized,
        "segments": segments,
        "invalid_layouts": invalid_layouts,
        "single_line_segments": sum(
            segment["layout"]["line_count"] == 1
            and segment["layout_valid"]
            for segment in segments
        ),
        "two_line_segments": sum(
            segment["layout"]["line_count"] == 2
            and segment["layout_valid"]
            for segment in segments
        ),
        "layout_valid": invalid_layouts == 0,
        "layout_engine": "balanced_two_line",
        "text_preserved": True,
        "review_required": (
            optimized["review_required"]
            or invalid_layouts > 0
        ),
        "review_reasons": reasons,
        "timing_modified": False,
        "timing_assigned": False,
        "production_ready": False
    }
