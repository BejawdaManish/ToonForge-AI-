from subtitle_timing_fallback_engine import (
    resolve_subtitle_timing
)

from subtitle_frame_timing_engine import (
    convert_subtitle_to_frames
)

from subtitle_audio_provenance_engine import (
    validate_bound_audio
)


def validate_subtitle_timing(
    report,
    dialogue,
    audio_path,
    fps,
    total_frames
):

    if report.get("production_ready") is not False:
        raise ValueError("Unexpected production approval")

    validate_bound_audio(
        dialogue,
        audio_path
    )

    if report.get("audio_sha256") != dialogue["audio_sha256"]:
        raise ValueError("Audio fingerprint mismatch")

    resolved = resolve_subtitle_timing(
        dialogue
    )

    expected = convert_subtitle_to_frames(
        resolved,
        fps=fps,
        total_frames=total_frames
    )

    if set(report) != set(expected):
        raise ValueError("Timing report schema mismatch")

    for key, value in expected.items():

        if report[key] != value:

            raise ValueError(
                f"Timing integrity mismatch: {key}"
            )

    if report["frame_timing_valid"] is not True:
        raise ValueError("Invalid frame timing")

    if report["word_level_enabled"]:

        if not report["frame_words"]:
            raise ValueError("Missing frame words")

        reconstructed = " ".join(
            word["subtitle_word"]
            for word in report["frame_words"]
        )

        if reconstructed != report["subtitle"]:
            raise ValueError("Subtitle reconstruction mismatch")

    else:

        if report["frame_words"]:
            raise ValueError("Unexpected fallback word frames")

    previous_end = report["start_frame"]

    for index, word in enumerate(report["frame_words"]):

        if word["index"] != index:
            raise ValueError("Invalid word sequence")

        first = word["start_frame"]
        last = word["end_frame_exclusive"]

        if type(first) is not int or type(last) is not int:
            raise ValueError("Invalid frame index type")

        if first < previous_end:
            raise ValueError("Overlapping word frames")

        if last < first:
            raise ValueError("Invalid word frame interval")

        if last > report["end_frame_exclusive"]:
            raise ValueError("Word exceeds subtitle frames")

        if word["frame_count"] != last - first:
            raise ValueError("Invalid word frame count")

        previous_end = last

    validate_bound_audio(
        dialogue,
        audio_path
    )

    return {
        "valid": True,
        "index": report["index"],
        "speaker": report["speaker"],
        "fps": fps,
        "total_frames": total_frames,
        "validated_words": report["frame_word_count"],
        "visible_words": report["visible_word_count"],
        "subframe_words": report["subframe_word_count"],
        "timing_mode": report["timing_mode"],
        "audio_integrity": True,
        "text_integrity": True,
        "timing_integrity": True,
        "frame_integrity": True,
        "review_required": report["review_required"],
        "production_ready": False,
        "status": "PASSED",
    }
