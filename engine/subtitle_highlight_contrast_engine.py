import re
import math

from copy import deepcopy

from subtitle_style_preset_engine import rgb_to_ass


HIGHLIGHT_PALETTE = (
    "#FFD740",
    "#A3FF12",
    "#00E5FF",
    "#FF4081",
    "#FF7043",
    "#B388FF",
    "#FFFFFF",
    "#FFEB3B",
    "#00E676",
    "#448AFF",
)


def parse_rgb(color):

    if not isinstance(color, str):
        raise ValueError("Invalid color type")

    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
        raise ValueError("Invalid RGB color")

    return tuple(
        int(color[index:index + 2], 16)
        for index in (1, 3, 5)
    )


def relative_luminance(color):

    channels = [
        value / 255
        for value in parse_rgb(color)
    ]

    linear = [
        value / 12.92
        if value <= 0.04045
        else ((value + 0.055) / 1.055) ** 2.4
        for value in channels
    ]

    return (
        0.2126 * linear[0]
        + 0.7152 * linear[1]
        + 0.0722 * linear[2]
    )


def contrast_ratio(first, second):

    values = sorted([
        relative_luminance(first),
        relative_luminance(second)
    ])

    return (values[1] + 0.05) / (values[0] + 0.05)


def color_distance(first, second):

    return math.sqrt(
        sum(
            (a - b) ** 2
            for a, b in zip(
                parse_rgb(first),
                parse_rgb(second)
            )
        )
    )


def evaluate_highlight_contrast(
    primary,
    active,
    outline
):

    distance = color_distance(primary, active)

    channel_difference = max(
        abs(a - b)
        for a, b in zip(
            parse_rgb(primary),
            parse_rgb(active)
        )
    )

    outline_contrast = contrast_ratio(
        active,
        outline
    )

    valid = (
        distance >= 110
        and channel_difference >= 90
        and outline_contrast >= 4.5
    )

    return {
        "primary_color": primary,
        "active_color": active,
        "outline_color": outline,
        "rgb_distance": round(distance, 4),
        "maximum_channel_difference": channel_difference,
        "outline_contrast": round(outline_contrast, 4),
        "contrast_valid": valid
    }


def resolve_highlight_contrast(style):

    resolved = deepcopy(style)

    primary = style["primary_color"]
    active = style["active_color"]
    outline = style["outline_color"]

    original = evaluate_highlight_contrast(
        primary,
        active,
        outline
    )

    enabled = style["word_highlighting"] is True

    selected = active
    adjusted = False

    if enabled and not original["contrast_valid"]:

        candidates = [
            evaluate_highlight_contrast(
                primary,
                candidate,
                outline
            )
            for candidate in HIGHLIGHT_PALETTE
        ]

        valid = [
            candidate
            for candidate in candidates
            if candidate["contrast_valid"]
        ]

        if valid:

            best = max(
                valid,
                key=lambda item: item["rgb_distance"]
            )

            selected = best["active_color"]
            adjusted = True

        else:

            resolved["word_highlighting"] = False

    resolved["active_color"] = selected

    resolved["active_ass_color"] = rgb_to_ass(
        selected
    )

    final = evaluate_highlight_contrast(
        primary,
        selected,
        outline
    )

    return {
        "style": resolved,
        "original_active_color": active,
        "resolved_active_color": selected,
        "color_adjusted": adjusted,
        "highlighting_requested": enabled,
        "highlighting_enabled": (
            resolved["word_highlighting"]
        ),
        "contrast": final,
        "fallback_required": (
            enabled
            and not resolved["word_highlighting"]
        ),
        "primary_color_preserved": True,
        "production_ready": False,
        "status": (
            "REVIEW_REQUIRED"
            if enabled and not final["contrast_valid"]
            else "PASSED"
        )
    }
