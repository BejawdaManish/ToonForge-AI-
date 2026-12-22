from unified_subtitle_styling_engine import (
    build_episode_subtitle_styling
)


def validate_subtitle_styling(
    report,
    word_report,
    segmentation_report,
    timeline,
    **configuration
):

    expected = build_episode_subtitle_styling(
        word_report,
        segmentation_report,
        timeline,
        **configuration
    )

    if report != expected:
        raise ValueError("Styling report integrity mismatch")

    validated_segments = 0
    validated_highlights = 0
    validated_keyframes = 0

    for entry, source, word in zip(
        report["entries"],
        segmentation_report["entries"],
        word_report["entries"]
    ):

        if entry["subtitle"] != source["normalized_text"]:
            raise ValueError("Subtitle text modified")

        if entry["audio_sha256"] != source["audio_sha256"]:
            raise ValueError("Audio identity modified")

        if source["review_required"] and not entry["review_required"]:
            raise ValueError("Review flag lost")

        if len(entry["segments"]) != len(source["segments"]):
            raise ValueError("Segment count modified")

        for segment, original in zip(
            entry["segments"],
            source["segments"]
        ):

            start = original["start_frame"]
            end = original["end_frame_exclusive"]

            for component in (
                segment,
                segment["highlighting"],
                segment["positioning"],
                segment["animation"]
            ):

                if component["formatted_text"] != original["formatted_text"]:
                    raise ValueError("Formatted subtitle modified")

                if component["start_frame"] != start:
                    raise ValueError("Start frame modified")

                if component["end_frame_exclusive"] != end:
                    raise ValueError("End frame modified")

                if component["production_ready"] is not False:
                    raise ValueError("Unexpected production approval")

            if not 0 <= start <= end <= report["total_frames"]:
                raise ValueError("Invalid frame interval")

            highlights = segment["highlighting"]["highlights"]

            if highlights and not word["word_level_enabled"]:
                raise ValueError("Unverified highlighting")

            previous_end = start

            for highlight in highlights:

                first = highlight["start_frame"]
                last = highlight["end_frame_exclusive"]

                if not previous_end <= first < last <= end:
                    raise ValueError("Invalid highlight interval")

                verified = word["frame_words"][
                    highlight["word_index"]
                ]

                if not verified["visible"]:
                    raise ValueError("Invisible word highlighted")

                if (
                    first != verified["start_frame"]
                    or last != verified["end_frame_exclusive"]
                    or highlight["word"] != verified["subtitle_word"]
                ):
                    raise ValueError("Verified word timing modified")

                previous_end = last
                validated_highlights += 1

            if segment["animation"]["highlights"] != highlights:
                raise ValueError("Animation highlight mismatch")

            previous_frame = start - 1

            for keyframe in segment["animation"]["keyframes"]:

                frame = keyframe["frame"]

                if not previous_frame < frame < end:
                    raise ValueError("Invalid animation frame")

                if not 85 <= keyframe["scale"] <= 115:
                    raise ValueError("Unsafe animation scale")

                if not 0 <= keyframe["opacity"] <= 1:
                    raise ValueError("Invalid opacity")

                previous_frame = frame
                validated_keyframes += 1

            position = segment["positioning"]

            if position["layout_valid"]:

                zone = position["safe_zone"]
                bounds = position["bounds"]

                if not (
                    zone["safe_left"]
                    <= bounds["left"]
                    <= bounds["right"]
                    <= zone["safe_right"]
                ):
                    raise ValueError("Horizontal safe-zone violation")

                if not (
                    zone["safe_top"]
                    <= bounds["top"]
                    <= bounds["bottom"]
                    <= zone["safe_bottom"]
                ):
                    raise ValueError("Vertical safe-zone violation")

            elif not segment["review_required"]:

                raise ValueError("Invalid layout without review")

            validated_segments += 1

    if validated_segments != report["total_segments"]:
        raise ValueError("Invalid segment summary")

    if validated_highlights != report["highlighted_words"]:
        raise ValueError("Invalid highlight summary")

    return {
        "valid": True,
        "validated_dialogues": len(report["entries"]),
        "validated_segments": validated_segments,
        "validated_highlights": validated_highlights,
        "validated_keyframes": validated_keyframes,
        "text_integrity": True,
        "timing_integrity": True,
        "highlight_integrity": True,
        "animation_integrity": True,
        "layout_report_integrity": True,
        "all_layouts_fitted": report["invalid_layouts"] == 0,
        "render_verified": False,
        "production_ready": False,
        "status": "PASSED"
    }
