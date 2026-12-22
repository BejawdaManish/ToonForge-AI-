from copy import deepcopy

from subtitle_highlight_contrast_engine import (
    resolve_highlight_contrast
)

from subtitle_speaker_color_engine import (
    build_episode_speaker_styles
)

from subtitle_emotion_style_engine import (
    build_episode_emotion_styles
)

from subtitle_active_word_engine import (
    build_active_word_highlighting
)

from subtitle_safe_zone_engine import (
    fit_subtitle_to_safe_zone
)

from subtitle_animation_effect_engine import (
    build_subtitle_animation
)


def build_episode_subtitle_styling(
    word_report,
    segmentation_report,
    timeline,
    style_name="karaoke",
    language="hi",
    width=720,
    height=1280,
    custom_colors=None,
    explicit_punchlines=None,
    emotion_enabled=True,
    punchline_enabled=True,
    fonts_directory=None
):

    for report in (word_report, segmentation_report):

        if report.get("status") != "PASSED":
            raise ValueError("Invalid upstream report")

        if report.get("production_ready") is not False:
            raise ValueError("Unexpected production approval")

        if report.get("production_integrity") is not True:
            raise ValueError("Upstream production integrity failed")

    for key in (
        "episode",
        "fps",
        "total_frames",
        "total_dialogues",
        "timeline_sha256",
        "manifest_sha256"
    ):

        if word_report[key] != segmentation_report[key]:
            raise ValueError(f"Upstream mismatch: {key}")

    words = word_report["entries"]
    dialogues = segmentation_report["entries"]

    if not isinstance(timeline, list) or not timeline:
        raise ValueError("Invalid timeline")

    if not (
        len(words)
        == len(dialogues)
        == len(timeline)
        == word_report["total_dialogues"]
    ):
        raise ValueError("Dialogue count mismatch")

    for index, (word, dialogue, line) in enumerate(
        zip(words, dialogues, timeline)
    ):

        if not (
            word["index"]
            == dialogue["index"]
            == line["index"]
            == index
        ):
            raise ValueError("Dialogue sequence mismatch")

        if not (
            word["speaker"]
            == dialogue["speaker"]
            == line["speaker"]
        ):
            raise ValueError("Speaker mismatch")

        if word["audio_sha256"] != dialogue["audio_sha256"]:
            raise ValueError("Audio identity mismatch")

        if word["source"] != line["text"]:
            raise ValueError("Timeline text mismatch")

    speaker_report = build_episode_speaker_styles(
        dialogues,
        style_name=style_name,
        language=language,
        custom_colors=custom_colors
    )

    emotion_report = build_episode_emotion_styles(
        speaker_report,
        timeline,
        explicit_punchlines=explicit_punchlines,
        emotion_enabled=emotion_enabled,
        punchline_enabled=punchline_enabled
    )

    entries = []

    total_segments = 0
    highlighted_words = 0
    animated_segments = 0
    fitted_segments = 0
    reduced_fonts = 0
    invalid_layouts = 0

    for word, dialogue, emotion in zip(
        words,
        dialogues,
        emotion_report["entries"]
    ):

        contrast = resolve_highlight_contrast(
            emotion["style"]
        )

        style = contrast["style"]

        highlighting = build_active_word_highlighting(
            word,
            dialogue,
            style
        )

        styled_segments = []

        for original, highlighted in zip(
            dialogue["segments"],
            highlighting["segments"]
        ):

            positioning = fit_subtitle_to_safe_zone(
                original,
                style,
                width=width,
                height=height,
                fonts_directory=fonts_directory
            )

            animation_input = deepcopy(highlighted)

            animation_input["layout_valid"] = (
                positioning["layout_valid"]
            )

            animation_input["review_required"] = (
                positioning["review_required"]
                or highlighted["review_required"]
            )

            animation = build_subtitle_animation(
                animation_input,
                positioning["style"],
                fps=word_report["fps"]
            )

            styled_segments.append({
                "index": original["index"],
                "formatted_text": original["formatted_text"],
                "start_frame": original["start_frame"],
                "end_frame_exclusive": original[
                    "end_frame_exclusive"
                ],
                "style": positioning["style"],
                "highlighting": highlighted,
                "highlight_contrast": deepcopy(contrast),
                "positioning": positioning,
                "animation": animation,
                "review_required": (
                    animation["review_required"]
                    or positioning["review_required"]
                    or contrast["fallback_required"]
                ),
                "production_ready": False
            })

            total_segments += 1
            highlighted_words += highlighted["highlight_count"]
            animated_segments += int(
                animation["animation_enabled"]
            )
            fitted_segments += int(
                positioning["layout_valid"]
            )
            reduced_fonts += int(
                positioning["font_reduced"]
            )
            invalid_layouts += int(
                not positioning["layout_valid"]
            )

        entries.append({
            "index": dialogue["index"],
            "speaker": dialogue["speaker"],
            "subtitle": dialogue["normalized_text"],
            "audio_sha256": dialogue["audio_sha256"],
            "emotion": emotion["emotion"],
            "punchline": emotion["punchline"],
            "highlighting_mode": highlighting[
                "highlighting_mode"
            ],
            "segments": styled_segments,
            "review_required": (
                dialogue["review_required"]
                or highlighting["review_required"]
                or any(
                    item["review_required"]
                    for item in styled_segments
                )
            ),
            "production_ready": False
        })

    return {
        "schema_version": "1.0",
        "episode": word_report["episode"],
        "style_name": style_name,
        "language": language,
        "width": width,
        "height": height,
        "fps": word_report["fps"],
        "total_frames": word_report["total_frames"],
        "total_dialogues": len(entries),
        "total_segments": total_segments,
        "highlighted_words": highlighted_words,
        "animated_segments": animated_segments,
        "fitted_segments": fitted_segments,
        "font_reductions": reduced_fonts,
        "invalid_layouts": invalid_layouts,
        "review_required_dialogues": sum(
            item["review_required"] for item in entries
        ),
        "speaker_palette": speaker_report["palette"],
        "punchline_selection": emotion_report[
            "punchline_selection"
        ],
        "timeline_sha256": word_report["timeline_sha256"],
        "manifest_sha256": word_report["manifest_sha256"],
        "entries": entries,
        "text_preserved": True,
        "timing_modified": False,
        "render_verified": False,
        "production_ready": False,
        "status": (
            "PASSED"
            if invalid_layouts == 0
            else "REVIEW_REQUIRED"
        )
    }
