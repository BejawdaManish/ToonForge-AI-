import os
import math

from pathlib import Path
from copy import deepcopy
from PIL import ImageFont


FONT_FILES = {
    ("Arial", False): ("arial.ttf",),
    ("Arial", True): ("arialbd.ttf",),
    ("Calibri", False): ("calibri.ttf",),
    ("Calibri", True): ("calibrib.ttf",),
    ("Impact", False): ("impact.ttf",),
    ("Impact", True): ("impact.ttf",),
    ("Nirmala UI", False): ("Nirmala.ttc", "Nirmala.ttf"),
    ("Nirmala UI", True): ("NirmalaB.ttf", "Nirmala.ttc")
}


def build_vertical_safe_zone(width=720, height=1280):

    if type(width) is not int or type(height) is not int:
        raise ValueError("Invalid resolution type")

    if width <= 0 or height <= 0:
        raise ValueError("Invalid resolution")

    if width * 16 != height * 9:
        raise ValueError("Expected vertical 9:16 resolution")

    scale = width / 720

    left = math.ceil(60 * scale)
    right = math.ceil(120 * scale)
    top = math.ceil(140 * scale)
    bottom = math.ceil(260 * scale)

    return {
        "width": width,
        "height": height,
        "scale": scale,
        "left_margin": left,
        "right_margin": right,
        "top_margin": top,
        "bottom_margin": bottom,
        "safe_left": left,
        "safe_right": width - right,
        "safe_top": top,
        "safe_bottom": height - bottom,
        "safe_width": width - left - right,
        "safe_height": height - top - bottom,
        "center_x": (left + width - right) / 2,
        "render_clearance": math.ceil(12 * scale),
        "anchor_y": height - bottom - math.ceil(12 * scale),
        "alignment": 2,
        "official_platform_specification": False,
        "production_ready": False
    }


def resolve_font_file(style, fonts_directory=None):

    if fonts_directory is None:

        fonts_directory = (
            Path(os.environ.get("WINDIR", "C:/Windows"))
            / "Fonts"
        )

    fonts_directory = Path(fonts_directory)

    key = (
        style["font_name"],
        style["bold"]
    )

    if key not in FONT_FILES:
        raise ValueError("Unsupported font configuration")

    for filename in FONT_FILES[key]:

        path = fonts_directory / filename

        if path.is_file():
            return path

    raise FileNotFoundError(
        f"Required subtitle font unavailable: {key}"
    )


def measure_subtitle_bounds(
    text,
    font_path,
    font_size,
    outline=0,
    shadow=0,
    maximum_scale=1.0
):

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Invalid subtitle text")

    if type(font_size) is not int or font_size <= 0:
        raise ValueError("Invalid font size")

    for value in (outline, shadow, maximum_scale):

        if type(value) not in (int, float):
            raise ValueError("Invalid measurement parameter")

        if not math.isfinite(value) or value < 0:
            raise ValueError("Invalid measurement parameter")

    if not 1 <= maximum_scale <= 1.15:
        raise ValueError("Invalid animation scale")

    lines = text.splitlines()

    if not lines or any(not line.strip() for line in lines):
        raise ValueError("Invalid subtitle lines")

    font = ImageFont.truetype(
        str(font_path),
        font_size
    )

    ascent, descent = font.getmetrics()

    widths = []
    heights = []

    for line in lines:

        left, top, right, bottom = font.getbbox(line)

        width = max(
            right - left,
            font.getlength(line)
        )

        widths.append(math.ceil(width))
        heights.append(bottom - top)

    line_spacing = math.ceil(font_size * 0.15)

    base_width = max(widths)

    base_height = (
        max(ascent + descent, max(heights)) * len(lines)
        + line_spacing * (len(lines) - 1)
    )

    padding = math.ceil(
        (outline + shadow + 2) * maximum_scale
    )

    measured_width = (
        math.ceil(base_width * maximum_scale)
        + padding * 2
    )

    measured_height = (
        math.ceil(base_height * maximum_scale)
        + padding * 2
    )

    return {
        "line_count": len(lines),
        "line_widths": widths,
        "line_heights": heights,
        "font_size": font_size,
        "base_width": base_width,
        "base_height": base_height,
        "measured_width": measured_width,
        "measured_height": measured_height,
        "maximum_scale": maximum_scale,
        "padding": padding,
        "measurement_source": "pillow_freetype",
        "render_verified": False
    }


def fit_subtitle_to_safe_zone(
    segment,
    style,
    width=720,
    height=1280,
    minimum_font_size=28,
    fonts_directory=None
):

    if not isinstance(segment, dict):
        raise ValueError("Invalid segment")

    if not isinstance(style, dict):
        raise ValueError("Invalid style")

    for item in (segment, style):

        if item.get("production_ready") is not False:
            raise ValueError("Unexpected production approval")

    if type(minimum_font_size) is not int:
        raise ValueError("Invalid minimum font size")

    if minimum_font_size <= 0:
        raise ValueError("Invalid minimum font size")

    safe_zone = build_vertical_safe_zone(width, height)

    text = segment["formatted_text"]

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Invalid subtitle text")

    if type(style["font_size"]) is not int:
        raise ValueError("Invalid preset font size")

    if style["font_size"] <= 0:
        raise ValueError("Invalid preset font size")

    scale = safe_zone["scale"]

    original_size = max(
        1,
        round(style["font_size"] * scale)
    )

    minimum_size = max(
        1,
        math.ceil(minimum_font_size * scale)
    )

    if minimum_size > original_size:
        raise ValueError("Minimum exceeds preset font size")

    maximum_scale = (
        1.15 if style["animation"] == "pop" else 1.0
    )

    font_path = resolve_font_file(
        style,
        fonts_directory
    )

    measurements = None
    fitted = False
    selected_size = original_size

    for size in range(
        original_size,
        minimum_size - 1,
        -1
    ):

        measurements = measure_subtitle_bounds(
            text,
            font_path,
            size,
            outline=style["outline"] * scale,
            shadow=style["shadow"] * scale,
            maximum_scale=maximum_scale
        )

        selected_size = size

        fitted = (
            measurements["measured_width"]
            <= safe_zone["safe_width"]
            and measurements["measured_height"]
            <= safe_zone["safe_height"]
            and measurements["line_count"] <= 2
            and segment.get("layout_valid") is True
        )

        if fitted:
            break

    center_x = safe_zone["center_x"]
    anchor_y = safe_zone["anchor_y"]

    measured_width = measurements["measured_width"]
    measured_height = measurements["measured_height"]

    bounds = {
        "left": center_x - measured_width / 2,
        "right": center_x + measured_width / 2,
        "top": anchor_y - measured_height,
        "bottom": anchor_y
    }

    inside_safe_zone = (
        bounds["left"] >= safe_zone["safe_left"]
        and bounds["right"] <= safe_zone["safe_right"]
        and bounds["top"] >= safe_zone["safe_top"]
        and bounds["bottom"] <= safe_zone["safe_bottom"]
    )

    fitted = fitted and inside_safe_zone

    resolved_style = deepcopy(style)

    resolved_style.update({
        "font_size": selected_size,
        "reference_width": width,
        "reference_height": height,
        "outline": style["outline"] * scale,
        "shadow": style["shadow"] * scale,
        "alignment": 2,
        "margin_left": safe_zone["left_margin"],
        "margin_right": safe_zone["right_margin"],
        "margin_vertical": safe_zone["bottom_margin"] + safe_zone["render_clearance"],
        "position_x": center_x,
        "position_y": anchor_y,
        "production_ready": False
    })

    review_reasons = []

    if not fitted:
        review_reasons.append(
            "Subtitle cannot fit within configured safe zone"
        )

    if segment.get("review_required"):
        review_reasons.append(
            "Upstream subtitle review required"
        )

    return {
        "segment_index": segment["index"],
        "formatted_text": text,
        "start_frame": segment["start_frame"],
        "end_frame_exclusive": segment["end_frame_exclusive"],
        "safe_zone": safe_zone,
        "font_file": str(font_path),
        "original_font_size": original_size,
        "minimum_font_size": minimum_size,
        "selected_font_size": selected_size,
        "font_reduced": selected_size < original_size,
        "measurements": measurements,
        "bounds": bounds,
        "inside_safe_zone": inside_safe_zone,
        "layout_valid": fitted,
        "style": resolved_style,
        "text_preserved": True,
        "timing_modified": False,
        "review_required": bool(review_reasons),
        "review_reasons": review_reasons,
        "render_verified": False,
        "production_ready": False,
        "status": "PASSED" if fitted else "REVIEW_REQUIRED"
    }
