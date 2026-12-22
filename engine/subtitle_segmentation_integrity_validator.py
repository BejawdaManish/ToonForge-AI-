import json

from subtitle_segment_timing_engine import (
    synchronize_subtitle_segments
)

from subtitle_audio_provenance_engine import (
    validate_bound_audio
)


def validate_subtitle_segmentation(
    report,
    entry,
    audio_path,
    fps=30,
    total_frames=None,
    max_chars_per_line=34,
    target_cps=17,
    maximum_cps=20
):

    if report.get("production_ready") is not False:
        raise ValueError("Unexpected production approval")

    validate_bound_audio(entry, audio_path)

    if report.get("audio_sha256") != entry["audio_sha256"]:
        raise ValueError("Audio fingerprint mismatch")

    expected = synchronize_subtitle_segments(
        entry,
        fps=fps,
        total_frames=total_frames,
        max_chars_per_line=max_chars_per_line,
        target_cps=target_cps,
        maximum_cps=maximum_cps
    )

    if set(report) != set(expected):
        raise ValueError("Segmentation report schema mismatch")

    for key, value in expected.items():

        actual_json = json.dumps(
            report[key],
            sort_keys=True,
            ensure_ascii=False,
            allow_nan=False
        )

        expected_json = json.dumps(
            value,
            sort_keys=True,
            ensure_ascii=False,
            allow_nan=False
        )

        if actual_json != expected_json:
            raise ValueError(
                f"Segmentation integrity mismatch: {key}"
            )

    segments = report["segments"]

    if not segments:
        raise ValueError("Missing subtitle segments")

    if len(segments) != report["total_segments"]:
        raise ValueError("Incorrect segment count")

    source_words = report["normalized_text"].split()

    previous_end = report["dialogue_start"]

    previous_frame = report["dialogue_start_frame"]

    expected_word = 0

    validated_words = 0

    for index, segment in enumerate(segments):

        if segment["index"] != index:
            raise ValueError("Invalid segment sequence")

        first = segment["start_word"]
        last = segment["end_word_exclusive"]

        if type(first) is not int or type(last) is not int:
            raise ValueError("Invalid word index type")

        if first != expected_word:
            raise ValueError("Incomplete word sequence")

        if not first < last <= len(source_words):
            raise ValueError("Invalid word boundaries")

        expected_text = " ".join(
            source_words[first:last]
        )

        if segment["text"] != expected_text:
            raise ValueError("Segment text mismatch")

        if segment["word_count"] != last - first:
            raise ValueError("Incorrect word count")

        lines = segment["layout"]["lines"]

        if " ".join(lines) != segment["text"]:
            raise ValueError("Layout text mismatch")

        if segment["formatted_text"] != "\n".join(lines):
            raise ValueError("Formatted text mismatch")

        if segment["layout_valid"]:

            if not 1 <= len(lines) <= 2:
                raise ValueError("Invalid line count")

            if any(
                len(line) > max_chars_per_line
                for line in lines
            ):
                raise ValueError("Subtitle line too long")

        elif not segment["review_required"]:

            raise ValueError("Invalid layout not flagged")

        start = segment["start"]
        end = segment["end"]

        if start < previous_end - 0.000002:
            raise ValueError("Overlapping segments")

        if end <= start:
            raise ValueError("Invalid segment duration")

        if end > report["dialogue_end"] + 0.000002:
            raise ValueError("Segment exceeds dialogue")

        first_frame = segment["start_frame"]
        last_frame = segment["end_frame_exclusive"]

        if type(first_frame) is not int:
            raise ValueError("Invalid start frame type")

        if type(last_frame) is not int:
            raise ValueError("Invalid end frame type")

        if first_frame < previous_frame:
            raise ValueError("Overlapping segment frames")

        if last_frame < first_frame:
            raise ValueError("Invalid frame interval")

        if last_frame > report["dialogue_end_frame_exclusive"]:
            raise ValueError("Segment exceeds dialogue frames")

        if segment["frame_count"] != last_frame - first_frame:
            raise ValueError("Incorrect frame count")

        if segment["visible"] != (last_frame > first_frame):
            raise ValueError("Incorrect visibility status")

        if segment["production_ready"] is not False:
            raise ValueError("Unexpected segment approval")

        validated_words += last - first

        expected_word = last
        previous_end = end
        previous_frame = last_frame

    if validated_words != len(source_words):
        raise ValueError("Incomplete subtitle coverage")

    if report["timing_mode"] == "dialogue_level_fallback":

        if len(segments) != 1:
            raise ValueError("Unsafe fallback segmentation")

        segment = segments[0]

        if segment["start"] != entry["start"]:
            raise ValueError("Fallback start mismatch")

        if segment["end"] != entry["end"]:
            raise ValueError("Fallback end mismatch")

        if segment["timing_source"] != "dialogue_timeline":
            raise ValueError("Fabricated fallback timing")

    validate_bound_audio(entry, audio_path)

    return {
        "valid": True,
        "index": report["index"],
        "speaker": report["speaker"],
        "validated_segments": len(segments),
        "validated_words": validated_words,
        "verified_segments": report["verified_segments"],
        "fallback_segments": report["fallback_segments"],
        "visible_segments": report["visible_segments"],
        "invalid_layouts": report["invalid_layouts"],
        "review_required_segments": (
            report["review_required_segments"]
        ),
        "audio_integrity": True,
        "text_integrity": True,
        "layout_integrity": True,
        "timing_integrity": True,
        "frame_integrity": True,
        "review_required": report["review_required"],
        "production_ready": False,
        "status": "PASSED"
    }
