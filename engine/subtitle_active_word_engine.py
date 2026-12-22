from copy import deepcopy

from subtitle_style_preset_engine import rgb_to_ass


def build_active_word_highlighting(
    word_entry,
    segment_entry,
    style
):

    for item in (word_entry, segment_entry, style):

        if not isinstance(item, dict):
            raise ValueError("Invalid highlighting input")

        if item.get("production_ready") is not False:
            raise ValueError("Unexpected production approval")

    for key in ("index", "speaker", "audio_sha256"):

        if word_entry[key] != segment_entry[key]:
            raise ValueError(f"Dialogue {key} mismatch")

    if word_entry["subtitle"] != segment_entry["normalized_text"]:
        raise ValueError("Subtitle text mismatch")

    for key in ("fps", "total_frames"):

        if word_entry[key] != segment_entry[key]:
            raise ValueError(f"Frame configuration mismatch: {key}")

    fps = word_entry["fps"]
    total_frames = word_entry["total_frames"]

    if type(fps) is not int or fps not in (24, 30, 60):
        raise ValueError("Invalid FPS")

    if type(total_frames) is not int or total_frames <= 0:
        raise ValueError("Invalid total frames")

    primary_color = style["primary_color"]
    active_color = style["active_color"]

    rgb_to_ass(primary_color)
    rgb_to_ass(active_color)

    words = word_entry["subtitle"].split()

    verified = (
        word_entry["word_level_enabled"] is True
        and word_entry["timing_mode"] == "verified_word_level"
        and word_entry["frame_timing_valid"] is True
        and segment_entry["timing_mode"] == "verified_segment_timing"
    )

    enabled = (
        verified
        and style["word_highlighting"] is True
    )

    frame_words = word_entry["frame_words"]

    if verified:

        if len(frame_words) != len(words):
            raise ValueError("Word count mismatch")

        previous_end = word_entry["start_frame"]

        for index, word in enumerate(frame_words):

            if word["index"] != index:
                raise ValueError("Invalid word sequence")

            if word["subtitle_word"] != words[index]:
                raise ValueError("Word text mismatch")

            start = word["start_frame"]
            end = word["end_frame_exclusive"]

            if type(start) is not int or type(end) is not int:
                raise ValueError("Invalid word frame type")

            if not (
                previous_end <= start <= end
                <= word_entry["end_frame_exclusive"]
                <= total_frames
            ):
                raise ValueError("Invalid word frame boundaries")

            if word["visible"] is not (end > start):
                raise ValueError("Word visibility mismatch")

            previous_end = end

    elif frame_words and not word_entry["word_level_enabled"]:

        raise ValueError("Fallback contains unexpected word timings")

    segments = []
    expected_word = 0
    previous_segment_end = word_entry["start_frame"]

    for index, segment in enumerate(segment_entry["segments"]):

        if segment["index"] != index:
            raise ValueError("Invalid segment sequence")

        first = segment["start_word"]
        last = segment["end_word_exclusive"]

        if type(first) is not int or type(last) is not int:
            raise ValueError("Invalid segment word index")

        if not expected_word == first < last <= len(words):
            raise ValueError("Invalid segment word coverage")

        if segment["text"] != " ".join(words[first:last]):
            raise ValueError("Segment text mismatch")

        if segment["formatted_text"].split() != words[first:last]:
            raise ValueError("Formatted text mismatch")

        start = segment["start_frame"]
        end = segment["end_frame_exclusive"]

        if type(start) is not int or type(end) is not int:
            raise ValueError("Invalid segment frame type")

        if not (
            previous_segment_end <= start <= end
            <= word_entry["end_frame_exclusive"]
            <= total_frames
        ):
            raise ValueError("Invalid segment frame boundaries")

        if segment["visible"] is not (end > start):
            raise ValueError("Segment visibility mismatch")

        highlights = []

        if enabled:

            for word in frame_words[first:last]:

                word_start = word["start_frame"]
                word_end = word["end_frame_exclusive"]

                if not start <= word_start <= word_end <= end:
                    raise ValueError("Word outside segment")

                if not word["visible"]:
                    continue

                highlights.append({
                    "word_index": word["index"],
                    "segment_word_index": word["index"] - first,
                    "word": word["subtitle_word"],
                    "start_frame": word_start,
                    "end_frame_exclusive": word_end,
                    "frame_count": word_end - word_start,
                    "color": active_color,
                    "ass_color": rgb_to_ass(active_color),
                    "timing_source": "verified_speech_recognition"
                })

        segments.append({
            "index": index,
            "text": segment["text"],
            "formatted_text": segment["formatted_text"],
            "start_word": first,
            "end_word_exclusive": last,
            "start_frame": start,
            "end_frame_exclusive": end,
            "primary_color": primary_color,
            "highlights": highlights,
            "highlight_count": len(highlights),
            "highlighting_enabled": bool(highlights),
            "layout_valid": segment["layout_valid"],
            "review_required": segment["review_required"],
            "production_ready": False
        })

        expected_word = last
        previous_segment_end = end

    if expected_word != len(words):
        raise ValueError("Incomplete subtitle coverage")

    highlighted_words = sum(
        segment["highlight_count"]
        for segment in segments
    )

    fallback_reason = None

    if not verified:
        fallback_reason = "Verified word timing unavailable"

    elif not style["word_highlighting"]:
        fallback_reason = "Highlighting disabled by style"

    elif not highlighted_words:
        fallback_reason = "No visible verified words"

    return {
        "index": word_entry["index"],
        "speaker": word_entry["speaker"],
        "subtitle": word_entry["subtitle"],
        "audio_sha256": word_entry["audio_sha256"],
        "style_name": style["name"],
        "fps": fps,
        "total_frames": total_frames,
        "verified_word_timing": verified,
        "highlighting_enabled": highlighted_words > 0,
        "highlighted_words": highlighted_words,
        "total_segments": len(segments),
        "segments": segments,
        "highlighting_mode": (
            "verified_active_word"
            if highlighted_words
            else "static_subtitle"
        ),
        "fallback_reason": fallback_reason,
        "text_preserved": True,
        "timing_modified": False,
        "review_required": (
            word_entry["review_required"]
            or segment_entry["review_required"]
        ),
        "rendered": False,
        "production_ready": False,
        "status": "PASSED"
    }


def resolve_highlight_frame(segment, frame):

    if type(frame) is not int or frame < 0:
        raise ValueError("Invalid frame")

    visible = (
        segment["start_frame"]
        <= frame
        < segment["end_frame_exclusive"]
    )

    active = None

    if visible:

        for highlight in segment["highlights"]:

            if (
                highlight["start_frame"]
                <= frame
                < highlight["end_frame_exclusive"]
            ):

                if active is not None:
                    raise ValueError("Overlapping highlights")

                active = deepcopy(highlight)

    return {
        "frame": frame,
        "visible": visible,
        "active_word": active,
        "primary_color": segment["primary_color"],
        "formatted_text": (
            segment["formatted_text"]
            if visible else ""
        ),
        "production_ready": False
    }
