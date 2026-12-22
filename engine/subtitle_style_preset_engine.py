import re

from copy import deepcopy


STYLE_PRESETS = {
    "classic": {
        "font_name": "Arial",
        "font_size": 42,
        "bold": True,
        "primary_color": "#FFFFFF",
        "active_color": "#FFFFFF",
        "outline_color": "#000000",
        "outline": 3.0,
        "shadow": 1.5,
        "alignment": 2,
        "margin_left": 60,
        "margin_right": 60,
        "margin_vertical": 240,
        "word_highlighting": False,
        "speaker_colors": False,
        "animation": "none"
    },
    "karaoke": {
        "font_name": "Arial",
        "font_size": 46,
        "bold": True,
        "primary_color": "#FFFFFF",
        "active_color": "#FFD740",
        "outline_color": "#000000",
        "outline": 3.5,
        "shadow": 1.5,
        "alignment": 2,
        "margin_left": 60,
        "margin_right": 60,
        "margin_vertical": 240,
        "word_highlighting": True,
        "speaker_colors": False,
        "animation": "none"
    },
    "speaker": {
        "font_name": "Arial",
        "font_size": 44,
        "bold": True,
        "primary_color": "#FFFFFF",
        "active_color": "#FFD740",
        "outline_color": "#000000",
        "outline": 3.0,
        "shadow": 1.5,
        "alignment": 2,
        "margin_left": 60,
        "margin_right": 60,
        "margin_vertical": 240,
        "word_highlighting": False,
        "speaker_colors": True,
        "animation": "none"
    },
    "viral": {
        "font_name": "Impact",
        "font_size": 52,
        "bold": False,
        "primary_color": "#FFFFFF",
        "active_color": "#A3FF12",
        "outline_color": "#000000",
        "outline": 4.0,
        "shadow": 2.0,
        "alignment": 2,
        "margin_left": 65,
        "margin_right": 65,
        "margin_vertical": 260,
        "word_highlighting": True,
        "speaker_colors": False,
        "animation": "pop"
    },
    "cinematic": {
        "font_name": "Calibri",
        "font_size": 40,
        "bold": True,
        "primary_color": "#F5F5F5",
        "active_color": "#FFD54F",
        "outline_color": "#000000",
        "outline": 2.0,
        "shadow": 1.0,
        "alignment": 2,
        "margin_left": 60,
        "margin_right": 60,
        "margin_vertical": 220,
        "word_highlighting": False,
        "speaker_colors": False,
        "animation": "fade"
    }
}


def rgb_to_ass(color):

    if not isinstance(color, str):
        raise ValueError("Invalid color type")

    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
        raise ValueError("Invalid RGB color")

    red = color[1:3]
    green = color[3:5]
    blue = color[5:7]

    return f"&H00{blue}{green}{red}".upper()


def available_subtitle_styles():

    return list(STYLE_PRESETS)


def get_subtitle_style(
    name="classic",
    language="hi",
    subtitle_text=""
):

    if not isinstance(name, str):
        raise ValueError("Invalid style name")

    if language not in ("en", "hi"):
        raise ValueError("Unsupported language")

    if not isinstance(subtitle_text, str):
        raise ValueError("Invalid subtitle text")

    name = name.strip().lower()

    if name not in STYLE_PRESETS:
        raise ValueError(f"Unknown subtitle style: {name}")

    style = deepcopy(STYLE_PRESETS[name])

    devanagari = bool(
        re.search(r"[\u0900-\u097F]", subtitle_text)
    )

    font_fallback = False

    if devanagari:

        style["font_name"] = "Nirmala UI"

        font_fallback = True

    style["name"] = name
    style["language"] = language

    style["primary_ass_color"] = rgb_to_ass(
        style["primary_color"]
    )

    style["active_ass_color"] = rgb_to_ass(
        style["active_color"]
    )

    style["outline_ass_color"] = rgb_to_ass(
        style["outline_color"]
    )

    style["font_fallback"] = font_fallback

    style["reference_width"] = 720
    style["reference_height"] = 1280

    style["schema_version"] = "1.0"

    style["rendered"] = False
    style["production_ready"] = False

    return style
