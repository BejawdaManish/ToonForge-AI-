from copy import deepcopy
from decimal import Decimal, ROUND_CEILING

from verified_dialogue_extraction_engine import (
    validate_number
)


def timestamp_to_frame(timestamp, fps):

    timestamp = validate_number(
        timestamp, "timestamp"
    )

    if timestamp < 0:
        raise ValueError("Negative timestamp")

    if type(fps) is not int or fps not in {24, 30, 60}:
        raise ValueError("Unsupported frame rate")

    position = Decimal(str(timestamp)) * Decimal(fps)

    return int(
        position.to_integral_value(
            rounding=ROUND_CEILING
        )
    )


def convert_subtitle_to_frames(
    subtitle,
    fps=30,
    total_frames=None
):

    if type(total_frames) is not int or total_frames <= 0:
        raise ValueError("Invalid total frames")

    if subtitle.get("timestamp_reference") != "episode_absolute":
        raise ValueError("Invalid timestamp reference")

    start = validate_number(
        subtitle["start"], "subtitle start"
    )

    end = validate_number(
        subtitle["end"], "subtitle end"
    )

    if start < 0 or end <= start:
        raise ValueError("Invalid subtitle boundaries")

    start_frame = timestamp_to_frame(start, fps)
    end_frame = timestamp_to_frame(end, fps)

    if end_frame > total_frames:
        raise ValueError("Subtitle exceeds video duration")

    if end_frame <= start_frame:
        raise ValueError("Subtitle has no visible frames")

    words = subtitle["timed_words"]

    if len(words) != subtitle["timed_word_count"]:
        raise ValueError("Incorrect timed word count")

    if not subtitle["word_level_enabled"] and words:
        raise ValueError("Unexpected fallback word timing")

    if subtitle["word_level_enabled"] and not words:
        raise ValueError("Missing word timestamps")

    frame_words = []
    previous_end = start
    previous_end_frame = start_frame
    short_words = 0

    for index, word in enumerate(words):

        if word["index"] != index:
            raise ValueError("Invalid word index")

        word_start = validate_number(
            word["start"], "word start"
        )

        word_end = validate_number(
            word["end"], "word end"
        )

        if word_start < start - 0.000002:
            raise ValueError("Word before subtitle")

        if word_end > end + 0.000002:
            raise ValueError("Word exceeds subtitle")

        if word_end <= word_start:
            raise ValueError("Invalid word duration")

        if word_start < previous_end - 0.000002:
            raise ValueError("Overlapping word timestamps")

        first = timestamp_to_frame(word_start, fps)
        last = timestamp_to_frame(word_end, fps)

        if first < start_frame or last > end_frame:
            raise ValueError("Word exceeds frame boundaries")

        if first < previous_end_frame:
            raise ValueError("Overlapping word frames")

        frame_count = last - first

        if frame_count == 0:
            short_words += 1

        frame_words.append({
            **deepcopy(word),
            "start_frame": first,
            "end_frame_exclusive": last,
            "frame_count": frame_count,
            "visible": frame_count > 0,
            "start_quantization_error": round(
                first / fps - word_start, 9
            ),
            "end_quantization_error": round(
                last / fps - word_end, 9
            ),
        })

        previous_end = word_end
        previous_end_frame = last

    return {
        **deepcopy(subtitle),
        "fps": fps,
        "total_frames": total_frames,
        "start_frame": start_frame,
        "end_frame_exclusive": end_frame,
        "frame_count": end_frame - start_frame,
        "frame_words": frame_words,
        "frame_word_count": len(frame_words),
        "visible_word_count": sum(
            word["visible"]
            for word in frame_words
        ),
        "subframe_word_count": short_words,
        "frame_reference": "zero_based",
        "frame_interval": "start_inclusive_end_exclusive",
        "quantization_method": "ceiling",
        "frame_timing_valid": True,
        "review_required": (
            subtitle["review_required"]
            or short_words > 0
        ),
        "production_ready": False,
    }
