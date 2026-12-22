import re

from verified_dialogue_extraction_engine import (
    validate_number
)


def analyze_subtitle_readability(
    text,
    duration,
    max_chars_per_line=34,
    max_lines=2,
    target_cps=17,
    maximum_cps=20
):

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Invalid subtitle text")

    duration = validate_number(duration, "duration")

    if duration <= 0:
        raise ValueError("Invalid subtitle duration")

    if type(max_chars_per_line) is not int or max_chars_per_line <= 0:
        raise ValueError("Invalid line width")

    if type(max_lines) is not int or max_lines <= 0:
        raise ValueError("Invalid maximum lines")

    target_cps = validate_number(target_cps, "target CPS")
    maximum_cps = validate_number(maximum_cps, "maximum CPS")

    if not 0 < target_cps <= maximum_cps:
        raise ValueError("Invalid reading speed limits")

    normalized = " ".join(text.split())

    words = normalized.split()

    character_count = len(normalized)
    word_count = len(words)

    cps = character_count / duration
    wpm = word_count * 60 / duration

    lines = []
    current = ""

    for word in words:

        candidate = (
            f"{current} {word}"
            if current else word
        )

        if current and len(candidate) > max_chars_per_line:

            lines.append(current)
            current = word

        else:

            current = candidate

    if current:
        lines.append(current)

    longest_word = max(len(word) for word in words)

    longest_line = max(len(line) for line in lines)

    oversized_words = [
        word
        for word in words
        if len(word) > max_chars_per_line
    ]

    reasons = []

    if len(lines) > max_lines:
        reasons.append("Too many subtitle lines")

    if oversized_words:
        reasons.append("Oversized subtitle word")

    if cps > maximum_cps:
        reasons.append("Reading speed exceeds maximum")

    elif cps > target_cps:
        reasons.append("Reading speed exceeds target")

    if cps <= target_cps:

        reading_speed = "COMFORTABLE"

    elif cps <= maximum_cps:

        reading_speed = "FAST"

    else:

        reading_speed = "EXCESSIVE"

    punctuation_boundaries = [
        index
        for index, word in enumerate(words)
        if re.search(r"[.!?,;:]$", word)
    ]

    return {
        "source": text,
        "normalized_text": normalized,
        "duration": duration,
        "character_count": character_count,
        "word_count": word_count,
        "characters_per_second": round(cps, 4),
        "words_per_minute": round(wpm, 4),
        "reading_speed": reading_speed,
        "target_cps": target_cps,
        "maximum_cps": maximum_cps,
        "max_chars_per_line": max_chars_per_line,
        "max_lines": max_lines,
        "estimated_lines": lines,
        "estimated_line_count": len(lines),
        "longest_word": longest_word,
        "longest_line": longest_line,
        "oversized_words": oversized_words,
        "punctuation_boundaries": punctuation_boundaries,
        "minimum_reading_duration": round(
            character_count / maximum_cps, 6
        ),
        "recommended_reading_duration": round(
            character_count / target_cps, 6
        ),
        "layout_valid": (
            len(lines) <= max_lines
            and not oversized_words
        ),
        "reading_speed_valid": cps <= maximum_cps,
        "segmentation_required": len(lines) > max_lines,
        "review_required": bool(reasons),
        "review_reasons": reasons,
        "timing_modified": False,
        "production_ready": False,
    }
