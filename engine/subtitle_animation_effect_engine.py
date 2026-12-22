import math

from copy import deepcopy


SUPPORTED_ANIMATIONS = ("none", "pop", "fade")


def build_subtitle_animation(segment, style, fps=30):

    if not isinstance(segment, dict):
        raise ValueError("Invalid subtitle segment")

    if not isinstance(style, dict):
        raise ValueError("Invalid subtitle style")

    for item in (segment, style):

        if item.get("production_ready") is not False:
            raise ValueError("Unexpected production approval")

    if type(fps) is not int or fps not in (24, 30, 60):
        raise ValueError("Invalid FPS")

    start = segment["start_frame"]
    end = segment["end_frame_exclusive"]

    if type(start) is not int or type(end) is not int:
        raise ValueError("Invalid frame type")

    if not 0 <= start <= end:
        raise ValueError("Invalid frame boundaries")

    text = segment["formatted_text"]

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Invalid subtitle text")

    requested = style["animation"]

    if requested not in SUPPORTED_ANIMATIONS:
        raise ValueError("Unsupported animation")

    count = end - start

    animation = requested
    fallback_reason = None

    if count < math.ceil(fps * 0.5):

        if requested != "none":

            animation = "none"
            fallback_reason = "Subtitle duration too short"

    if segment.get("layout_valid") is not True:

        if animation != "none":

            animation = "none"
            fallback_reason = "Subtitle layout requires review"

    keyframes = []

    if count > 0:

        if animation == "pop":

            peak = start + max(1, round(fps * 0.10))
            settle = start + max(2, round(fps * 0.20))

            keyframes = [
                {
                    "frame": start,
                    "scale": 85.0,
                    "opacity": 1.0
                },
                {
                    "frame": peak,
                    "scale": 115.0,
                    "opacity": 1.0
                },
                {
                    "frame": settle,
                    "scale": 100.0,
                    "opacity": 1.0
                }
            ]

        elif animation == "fade":

            fade_frames = max(1, round(fps * 0.15))

            keyframes = [
                {
                    "frame": start,
                    "scale": 100.0,
                    "opacity": 0.0
                },
                {
                    "frame": start + fade_frames,
                    "scale": 100.0,
                    "opacity": 1.0
                },
                {
                    "frame": end - 1 - fade_frames,
                    "scale": 100.0,
                    "opacity": 1.0
                },
                {
                    "frame": end - 1,
                    "scale": 100.0,
                    "opacity": 0.0
                }
            ]

        else:

            keyframes = [{
                "frame": start,
                "scale": 100.0,
                "opacity": 1.0
            }]

    previous = start - 1

    for keyframe in keyframes:

        frame = keyframe["frame"]

        if not previous < frame < end:
            raise ValueError("Invalid animation keyframe")

        if not 85 <= keyframe["scale"] <= 115:
            raise ValueError("Invalid animation scale")

        if not 0 <= keyframe["opacity"] <= 1:
            raise ValueError("Invalid animation opacity")

        previous = frame

    return {
        "segment_index": segment["index"],
        "formatted_text": text,
        "fps": fps,
        "start_frame": start,
        "end_frame_exclusive": end,
        "frame_count": count,
        "requested_animation": requested,
        "animation": animation,
        "animation_enabled": (
            animation != "none" and count > 0
        ),
        "keyframes": keyframes,
        "keyframe_count": len(keyframes),
        "fallback_reason": fallback_reason,
        "interpolation": "linear",
        "text_preserved": True,
        "timing_modified": False,
        "highlights": deepcopy(
            segment.get("highlights", [])
        ),
        "review_required": (
            segment.get("review_required", False)
            or fallback_reason is not None
        ),
        "rendered": False,
        "production_ready": False,
        "status": "PASSED"
    }


def evaluate_subtitle_animation(animation, frame):

    if type(frame) is not int or frame < 0:
        raise ValueError("Invalid frame request")

    visible = (
        animation["start_frame"]
        <= frame
        < animation["end_frame_exclusive"]
    )

    result = {
        "frame": frame,
        "visible": visible,
        "scale": 100.0,
        "opacity": 0.0,
        "formatted_text": "",
        "production_ready": False
    }

    if not visible:
        return result

    result["formatted_text"] = animation["formatted_text"]

    keys = animation["keyframes"]

    if not keys:
        raise ValueError("Missing animation keyframes")

    left = keys[-1]
    right = keys[-1]

    for index in range(len(keys) - 1):

        if keys[index]["frame"] <= frame <= keys[index + 1]["frame"]:

            left = keys[index]
            right = keys[index + 1]
            break

    distance = right["frame"] - left["frame"]

    ratio = (
        (frame - left["frame"]) / distance
        if distance > 0
        else 0.0
    )

    for field in ("scale", "opacity"):

        result[field] = round(
            left[field]
            + ratio * (right[field] - left[field]),
            6
        )

    return result
