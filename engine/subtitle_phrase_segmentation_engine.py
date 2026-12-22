import re

from subtitle_readability_engine import (
    analyze_subtitle_readability
)


CONNECTORS = {
    "aur", "lekin", "magar", "kyonki",
    "isliye", "phir", "agar", "toh",
    "and", "but", "because", "then",
    "however", "although", "so"
}

DEPENDENT_WORDS = {
    "ka", "ki", "ke", "ko", "se",
    "mein", "par", "hai", "hain",
    "tha", "thi", "the", "ho",
    "raha", "rahi", "rahe"
}


def boundary_score(words, position):

    if position == len(words):
        return 100

    previous = words[position - 1]
    following = words[position]

    score = 0

    if re.search(r"[.!?]$", previous):
        score += 100

    elif re.search(r"[,;:]$", previous):
        score += 70

    if following.lower() in CONNECTORS:
        score += 35

    if previous.lower() in CONNECTORS:
        score -= 60

    if following.lower() in DEPENDENT_WORDS:
        score -= 50

    if previous.lower() in {"ka", "ki", "ke"}:
        score -= 50

    return score


def segment_subtitle_phrases(
    text,
    max_chars_per_line=34,
    max_lines=2
):

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Invalid subtitle text")

    if type(max_chars_per_line) is not int or max_chars_per_line <= 0:
        raise ValueError("Invalid line width")

    if type(max_lines) is not int or max_lines <= 0:
        raise ValueError("Invalid maximum lines")

    normalized = " ".join(text.split())
    words = normalized.split()

    segments = []
    position = 0
    reasons = []

    while position < len(words):

        candidates = []

        for end in range(position + 1, len(words) + 1):

            phrase = " ".join(words[position:end])

            analysis = analyze_subtitle_readability(
                phrase,
                duration=1.0,
                max_chars_per_line=max_chars_per_line,
                max_lines=max_lines
            )

            if not analysis["layout_valid"]:
                break

            score = boundary_score(words, end)

            candidates.append({
                "end": end,
                "text": phrase,
                "score": score,
                "lines": analysis["estimated_lines"]
            })

        if not candidates:

            reasons.append(
                f"Oversized word at index {position}"
            )

            selected = {
                "end": position + 1,
                "text": words[position],
                "score": -100,
                "lines": [words[position]]
            }

            layout_valid = False

        else:

            selected = max(
                candidates,
                key=lambda item: (
                    item["score"],
                    item["end"]
                )
            )

            layout_valid = True

        end = selected["end"]

        segments.append({
            "index": len(segments),
            "text": selected["text"],
            "start_word": position,
            "end_word_exclusive": end,
            "word_count": end - position,
            "character_count": len(selected["text"]),
            "boundary_score": selected["score"],
            "estimated_lines": selected["lines"],
            "layout_valid": layout_valid,
            "timing_assigned": False,
        })

        position = end

    reconstructed = " ".join(
        segment["text"]
        for segment in segments
    )

    if reconstructed != normalized:
        raise RuntimeError("Subtitle reconstruction mismatch")

    return {
        "source": text,
        "normalized_text": normalized,
        "total_words": len(words),
        "total_segments": len(segments),
        "segments": segments,
        "max_chars_per_line": max_chars_per_line,
        "max_lines": max_lines,
        "text_preserved": True,
        "layout_valid": all(
            segment["layout_valid"]
            for segment in segments
        ),
        "segmentation_valid": not reasons,
        "review_required": bool(reasons),
        "review_reasons": reasons,
        "timing_assigned": False,
        "production_ready": False,
    }
