from subtitle_highlight_contrast_engine import (
    evaluate_highlight_contrast
)

from subtitle_style_preset_engine import rgb_to_ass


def validate_highlight_identity(
    word_entry,
    segment
):

    highlighting = segment["highlighting"]
    style = segment["style"]

    words = segment["formatted_text"].split()

    first = highlighting["start_word"]
    last = highlighting["end_word_exclusive"]

    if type(first) is not int or type(last) is not int:
        raise ValueError("Invalid word indices")

    source_words = word_entry["subtitle"].split()

    if not 0 <= first < last <= len(source_words):
        raise ValueError("Invalid word coverage")

    if words != source_words[first:last]:
        raise ValueError("Subtitle identity mismatch")

    start = segment["start_frame"]
    end = segment["end_frame_exclusive"]

    if type(start) is not int or type(end) is not int:
        raise ValueError("Invalid segment frame type")

    if not (
        word_entry["start_frame"]
        <= start <= end
        <= word_entry["end_frame_exclusive"]
        <= word_entry["total_frames"]
    ):
        raise ValueError("Invalid segment interval")

    highlights = highlighting["highlights"]

    verified = (
        word_entry["word_level_enabled"] is True
        and word_entry["frame_timing_valid"] is True
        and word_entry["timing_mode"] == "verified_word_level"
    )

    enabled = (
        verified
        and style["word_highlighting"] is True
    )

    expected = []

    if enabled:

        frame_words = word_entry["frame_words"]

        if len(frame_words) != len(source_words):
            raise ValueError("Verified word count mismatch")

        for index in range(first, last):

            word = frame_words[index]

            if word["index"] != index:
                raise ValueError("Verified word index mismatch")

            if word["subtitle_word"] != source_words[index]:
                raise ValueError("Verified word text mismatch")

            word_start = word["start_frame"]
            word_end = word["end_frame_exclusive"]

            if type(word_start) is not int or type(word_end) is not int:
                raise ValueError("Invalid verified frame type")

            if not start <= word_start <= word_end <= end:
                raise ValueError("Verified word outside segment")

            if word["visible"] is not (word_end > word_start):
                raise ValueError("Verified visibility mismatch")

            if word["visible"]:

                expected.append({
                    "word_index": index,
                    "segment_word_index": index - first,
                    "word": word["subtitle_word"],
                    "start_frame": word_start,
                    "end_frame_exclusive": word_end,
                    "frame_count": word_end - word_start,
                    "color": style["active_color"],
                    "ass_color": rgb_to_ass(
                        style["active_color"]
                    ),
                    "timing_source": "verified_speech_recognition"
                })

    if highlights != expected:
        raise ValueError("Highlight identity mismatch")

    if highlighting["highlight_count"] != len(expected):
        raise ValueError("Highlight count mismatch")

    if highlighting["highlighting_enabled"] is not bool(expected):
        raise ValueError("Highlight state mismatch")

    if highlighting["primary_color"] != style["primary_color"]:
        raise ValueError("Primary color mismatch")

    previous_end = start

    for item in highlights:

        if not (
            previous_end
            <= item["start_frame"]
            < item["end_frame_exclusive"]
            <= end
        ):
            raise ValueError("Overlapping highlight intervals")

        contrast = evaluate_highlight_contrast(
            style["primary_color"],
            item["color"],
            style["outline_color"]
        )

        if not contrast["contrast_valid"]:
            raise ValueError("Invalid highlight contrast")

        previous_end = item["end_frame_exclusive"]

    if segment["animation"]["highlights"] != highlights:
        raise ValueError("Animation highlight mismatch")

    return {
        "validated_words": len(expected),
        "verified_word_identity": True,
        "frame_boundaries_preserved": True,
        "highlight_contrast_valid": True,
        "fallback_safe": not highlights if not enabled else True,
        "production_ready": False,
        "status": "PASSED"
    }
