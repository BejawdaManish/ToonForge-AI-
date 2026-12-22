from subtitle_style_preset_engine import (
    available_subtitle_styles
)


SUPPORTED_MODES = (
    "auto",
    "english",
    "hindi",
    "hinglish"
)


def resolve_subtitle_configuration(
    story,
    language,
    mode="auto",
    style="karaoke",
    width=720,
    height=1280,
    fps=30,
    emotion_enabled=True,
    punchline_enabled=True
):

    if language not in ("en", "hi"):
        raise ValueError("Unsupported language")

    if mode not in SUPPORTED_MODES:
        raise ValueError("Unsupported subtitle mode")

    if style not in available_subtitle_styles():
        raise ValueError("Unsupported subtitle style")

    if type(fps) is not int or fps not in (24, 30, 60):
        raise ValueError("Unsupported subtitle FPS")

    if type(width) is not int or type(height) is not int:
        raise ValueError("Invalid resolution type")

    if width <= 0 or height <= 0:
        raise ValueError("Invalid resolution")

    for flag in (emotion_enabled, punchline_enabled):

        if type(flag) is not bool:
            raise ValueError("Invalid styling flag")

    if not isinstance(story, dict):
        raise ValueError("Invalid story")

    dialogues = story.get("dialogue")

    if not isinstance(dialogues, list) or not dialogues:
        raise ValueError("Invalid story dialogue")

    manual_count = 0

    for line in dialogues:

        if not isinstance(line, dict):
            raise ValueError("Invalid dialogue entry")

        text = line.get("text")

        if not isinstance(text, str) or not text.strip():
            raise ValueError("Invalid spoken dialogue")

        if "subtitle_text" in line:

            manual = line["subtitle_text"]

            if not isinstance(manual, str) or not manual.strip():
                raise ValueError("Invalid manual subtitle")

            manual_count += 1

    requested_mode = mode

    if mode == "auto":

        if language == "en":
            mode = "english"

        elif manual_count:
            mode = "hinglish"

        else:
            mode = "hindi"

    if language == "en" and mode != "english":
        raise ValueError("English language mode mismatch")

    if language == "hi" and mode == "english":
        raise ValueError("Hindi language mode mismatch")

    if manual_count and mode != "hinglish":
        raise ValueError(
            "Manual subtitle overrides conflict with selected mode"
        )

    vertical = width * 16 == height * 9

    horizontal = width * 9 == height * 16

    if not vertical and not horizontal:
        raise ValueError("Unsupported subtitle aspect ratio")

    automatic_count = (
        len(dialogues) - manual_count
        if mode == "hinglish"
        else 0
    )

    unified_supported = vertical and fps == 30

    return {
        "schema_version": "1.0",
        "language": language,
        "requested_mode": requested_mode,
        "subtitle_mode": mode,
        "style": style,
        "width": width,
        "height": height,
        "fps": fps,
        "vertical": vertical,
        "horizontal": horizontal,
        "emotion_enabled": emotion_enabled,
        "punchline_enabled": punchline_enabled,
        "total_dialogues": len(dialogues),
        "manual_subtitles": manual_count,
        "automatic_subtitles_required": automatic_count,
        "automatic_transliteration_required": (
            automatic_count > 0
        ),
        "verified_timing_required": True,
        "word_highlighting_allowed": False,
        "unified_pipeline_supported": unified_supported,
        "legacy_pipeline_required": not unified_supported,
        "production_ready": False,
        "status": "PASSED"
    }
