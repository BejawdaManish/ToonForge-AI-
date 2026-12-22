from copy import deepcopy

from subtitle_two_line_layout_engine import (
    apply_two_line_layout,
    build_two_line_layout
)

from subtitle_frame_timing_engine import (
    timestamp_to_frame
)

from verified_dialogue_extraction_engine import (
    validate_number
)

from subtitle_readability_engine import (
    analyze_subtitle_readability
)


def synchronize_subtitle_segments(
    entry,
    fps=30,
    total_frames=None,
    max_chars_per_line=34,
    target_cps=17,
    maximum_cps=20
):

    if type(total_frames) is not int or total_frames <= 0:
        raise ValueError("Invalid total frames")

    if type(fps) is not int or fps not in {24, 30, 60}:
        raise ValueError("Unsupported frame rate")

    if entry.get("timestamp_reference") != "episode_absolute":
        raise ValueError("Invalid timestamp reference")

    start = validate_number(entry["start"], "dialogue start")
    end = validate_number(entry["end"], "dialogue end")

    if start < 0 or end <= start:
        raise ValueError("Invalid dialogue boundaries")

    first_frame = timestamp_to_frame(start, fps)
    last_frame = timestamp_to_frame(end, fps)

    if last_frame > total_frames:
        raise ValueError("Dialogue exceeds video duration")

    if last_frame <= first_frame:
        raise ValueError("Dialogue has no visible frames")

    layout = apply_two_line_layout(
        entry,
        max_chars_per_line=max_chars_per_line,
        target_cps=target_cps,
        maximum_cps=maximum_cps
    )

    verified = layout["verified_word_timing"]

    words = layout["normalized_text"].split()

    planned_segments = deepcopy(layout["segments"])

    fallback_reason = None

    if not verified:

        fallback_reason = "Verified word timing unavailable"

        full_layout = build_two_line_layout(
            layout["normalized_text"],
            max_chars_per_line=max_chars_per_line
        )

        planned_segments = [{
            "index": 0,
            "text": layout["normalized_text"],
            "start_word": 0,
            "end_word_exclusive": len(words),
            "word_count": len(words),
            "layout": full_layout,
            "formatted_text": full_layout["formatted_text"],
            "layout_valid": full_layout["layout_valid"]
        }]

    segments = []

    previous_end = start
    previous_end_frame = first_frame
    expected_word = 0

    for index, original in enumerate(planned_segments):

        segment = deepcopy(original)

        first = segment["start_word"]
        last = segment["end_word_exclusive"]

        if first != expected_word:
            raise ValueError("Invalid segment word sequence")

        if not first < last <= len(words):
            raise ValueError("Invalid segment word boundaries")

        expected_text = " ".join(words[first:last])

        if segment["text"] != expected_text:
            raise ValueError("Segment text mismatch")

        if verified:

            timed_words = entry["timed_words"]

            segment_start = timed_words[first]["start"]

            segment_end = timed_words[last - 1]["end"]

            timing_source = "verified_speech_window"

        else:

            segment_start = start
            segment_end = end

            timing_source = "dialogue_timeline"

        if segment_start < start - 0.000002:
            raise ValueError("Segment before dialogue")

        if segment_end > end + 0.000002:
            raise ValueError("Segment exceeds dialogue")

        if segment_end <= segment_start:
            raise ValueError("Invalid segment duration")

        if segment_start < previous_end - 0.000002:
            raise ValueError("Overlapping segments")

        segment_first = timestamp_to_frame(
            segment_start, fps
        )

        segment_last = timestamp_to_frame(
            segment_end, fps
        )

        if segment_first < first_frame:
            raise ValueError("Segment before dialogue frames")

        if segment_last > last_frame:
            raise ValueError("Segment exceeds dialogue frames")

        if segment_first < previous_end_frame:
            raise ValueError("Overlapping segment frames")

        frame_count = segment_last - segment_first

        duration = segment_end - segment_start

        readability = analyze_subtitle_readability(
            segment["text"],
            duration,
            max_chars_per_line=max_chars_per_line,
            max_lines=2,
            target_cps=target_cps,
            maximum_cps=maximum_cps
        )

        segment.update({
            "index": index,
            "start": segment_start,
            "end": segment_end,
            "duration": round(duration, 6),
            "start_frame": segment_first,
            "end_frame_exclusive": segment_last,
            "frame_count": frame_count,
            "visible": frame_count > 0,
            "characters_per_second": (
                readability["characters_per_second"]
            ),
            "reading_speed": readability["reading_speed"],
            "reading_speed_valid": (
                readability["reading_speed_valid"]
            ),
            "timing_source": timing_source,
            "timing_assigned": True,
            "review_required": (
                not verified
                or readability["review_required"]
                or not segment["layout_valid"]
                or frame_count == 0
                or entry.get("review_required", True)
            ),
            "production_ready": False
        })

        segments.append(segment)

        previous_end = segment_end
        previous_end_frame = segment_last
        expected_word = last

    if expected_word != len(words):
        raise RuntimeError("Incomplete subtitle word coverage")

    reconstructed = " ".join(
        segment["text"]
        for segment in segments
    )

    if reconstructed != layout["normalized_text"]:
        raise RuntimeError("Subtitle reconstruction mismatch")

    return {
        "index": entry.get("index"),
        "speaker": entry.get("speaker"),
        "source": entry["subtitle"],
        "normalized_text": layout["normalized_text"],
        "audio_sha256": entry.get("audio_sha256"),
        "dialogue_start": start,
        "dialogue_end": end,
        "dialogue_start_frame": first_frame,
        "dialogue_end_frame_exclusive": last_frame,
        "fps": fps,
        "total_frames": total_frames,
        "segments": segments,
        "total_segments": len(segments),
        "verified_segments": (
            len(segments) if verified else 0
        ),
        "fallback_segments": (
            0 if verified else len(segments)
        ),
        "visible_segments": sum(
            segment["visible"]
            for segment in segments
        ),
        "invalid_layouts": sum(
            not segment["layout_valid"]
            for segment in segments
        ),
        "review_required_segments": sum(
            segment["review_required"]
            for segment in segments
        ),
        "timing_mode": (
            "verified_segment_timing"
            if verified else "dialogue_level_fallback"
        ),
        "fallback_reason": fallback_reason,
        "timestamp_reference": "episode_absolute",
        "frame_reference": "zero_based",
        "frame_interval": "start_inclusive_end_exclusive",
        "text_preserved": True,
        "timing_assigned": True,
        "source_timing_modified": False,
        "review_required": (
            layout["review_required"]
            or any(
                segment["review_required"]
                for segment in segments
            )
        ),
        "production_ready": False,
        "status": "PASSED"
    }
