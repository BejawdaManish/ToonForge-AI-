import shutil
import subprocess

from pathlib import Path

import numpy as np

from subtitle_animation_effect_engine import (
    evaluate_subtitle_animation
)

from subtitle_audio_provenance_engine import (
    audio_sha256
)

from unified_ass_adapter_engine import (
    build_unified_ass_document
)


def require(condition, message):

    if not condition:
        raise ValueError(message)


def rgb(color):

    return np.array(
        [
            int(color[1:3], 16),
            int(color[3:5], 16),
            int(color[5:7], 16)
        ],
        dtype=np.int16
    )


def validate_unified_subtitle_pixels(
    report,
    ass_file,
    expected_ass_sha256
):

    ass_file = Path(ass_file).resolve()

    require(ass_file.is_file(), "ASS file missing")

    require(
        audio_sha256(ass_file) == expected_ass_sha256,
        "ASS fingerprint mismatch"
    )

    conversion = build_unified_ass_document(report)

    require(
        ass_file.read_text(encoding="utf-8-sig")
        == conversion["document"],
        "ASS document does not match unified report"
    )

    summary = report["summary"]

    width, height = summary["resolution"]
    fps = summary["fps"]
    total_frames = summary["frames"]

    expected = {}
    segments = []

    for entry in report["entries"]:

        for segment in entry["segments"]:

            segments.append(segment)

            for frame in range(
                segment["start_frame"],
                segment["end_frame_exclusive"]
            ):

                require(
                    frame not in expected,
                    "Overlapping subtitle frames"
                )

                expected[frame] = segment

    ffmpeg = shutil.which("ffmpeg")

    require(ffmpeg is not None, "FFmpeg missing")

    command = [
        ffmpeg,
        "-nostdin",
        "-v", "error",
        "-xerror",
        "-f", "lavfi",
        "-i",
        f"color=c=0x606060:s={width}x{height}:r={fps}",
        "-vf",
        f"ass={ass_file.name},format=rgb24",
        "-frames:v", str(total_frames),
        "-threads", "1",
        "-f", "rawvideo",
        "-"
    ]

    process = subprocess.Popen(
        command,
        cwd=ass_file.parent,
        stdout=subprocess.PIPE
    )

    frame_size = width * height * 3

    failures = []
    measurements = {}

    checked_frames = 0
    visible_frames = 0
    expected_visible_frames = 0
    safe_zone_checks = 0
    primary_color_checks = 0
    highlight_color_checks = 0
    animation_checks = 0

    try:

        for frame in range(total_frames):

            data = process.stdout.read(frame_size)

            require(
                len(data) == frame_size,
                f"Incomplete decoded frame: {frame}"
            )

            image = np.frombuffer(
                data,
                dtype=np.uint8
            ).reshape(height, width, 3)

            background = image[0, 0].astype(
                np.int16
            )

            difference = np.max(
                np.abs(
                    image.astype(np.int16)
                    - background
                ),
                axis=2
            )

            mask = difference > 5

            ys, xs = np.where(mask)

            visible = len(xs) > 0

            segment = expected.get(frame)

            should_be_visible = False

            animation = None

            if segment is not None:

                animation = evaluate_subtitle_animation(
                    segment["animation"],
                    frame
                )

                should_be_visible = (
                    animation["opacity"] > 0
                )

            checked_frames += 1
            visible_frames += int(visible)

            expected_visible_frames += int(
                should_be_visible
            )

            if visible != should_be_visible:

                failures.append({
                    "frame": frame,
                    "reason": "Subtitle visibility mismatch"
                })

            measurements[frame] = {
                "width": (
                    int(xs.max() - xs.min() + 1)
                    if visible else 0
                ),
                "contrast": int(difference.max())
            }

            if not visible or segment is None:
                continue

            zone = segment["positioning"]["safe_zone"]

            safe_zone_checks += 1

            inside = (
                xs.min() >= zone["safe_left"]
                and xs.max() < zone["safe_right"]
                and ys.min() >= zone["safe_top"]
                and ys.max() < zone["safe_bottom"]
            )

            if not inside:

                failures.append({
                    "frame": frame,
                    "reason": "Safe-zone violation"
                })

            crop = image[
                zone["safe_top"]:zone["safe_bottom"],
                zone["safe_left"]:zone["safe_right"]
            ].astype(np.int16)

            active = [
                item
                for item in segment[
                    "highlighting"
                ]["highlights"]

                if item["start_frame"]
                <= frame
                < item["end_frame_exclusive"]
            ]

            require(
                len(active) <= 1,
                "Multiple active highlights"
            )

            if animation["opacity"] < 0.99:
                continue

            if active:

                highlight_color_checks += 1

                target = rgb(active[0]["color"])

                color_mask = np.max(
                    np.abs(crop - target),
                    axis=2
                ) <= 30

                if np.count_nonzero(color_mask) < 5:

                    failures.append({
                        "frame": frame,
                        "reason": "Highlight color missing",
                        "word": active[0]["word"]
                    })

            primary_color_checks += 1

            target = rgb(
                segment["style"]["primary_color"]
            )

            color_mask = np.max(
                np.abs(crop - target),
                axis=2
            ) <= 30

            if np.count_nonzero(color_mask) < 5:

                failures.append({
                    "frame": frame,
                    "reason": "Primary color missing"
                })

    finally:

        process.stdout.close()

        if process.poll() is None:
            process.terminate()

        process.wait()

    require(
        process.returncode == 0,
        "FFmpeg pixel validation failed"
    )

    for segment in segments:

        animation = segment["animation"]

        keys = animation["keyframes"]

        if animation["animation"] == "pop":

            animation_checks += 1

            widths = [
                measurements[key["frame"]]["width"]
                for key in keys
            ]

            if not widths[0] < widths[2] < widths[1]:

                failures.append({
                    "reason": "Pop animation mismatch",
                    "widths": widths
                })

        elif animation["animation"] == "fade":

            animation_checks += 1

            contrasts = [
                measurements[key["frame"]]["contrast"]
                for key in keys
            ]

            if not (
                contrasts[0] <= 5
                and contrasts[1] > 30
                and contrasts[2] > 30
                and contrasts[-1] <= 5
            ):

                failures.append({
                    "reason": "Fade animation mismatch",
                    "contrasts": contrasts
                })

    require(
        audio_sha256(ass_file) == expected_ass_sha256,
        "ASS changed during pixel validation"
    )

    return {
        "schema_version": "1.0",
        "episode": report["episode"],
        "style": report["style_name"],
        "ass_file_sha256": expected_ass_sha256,
        "checked_frames": checked_frames,
        "visible_frames": visible_frames,
        "expected_visible_frames": expected_visible_frames,
        "safe_zone_checks": safe_zone_checks,
        "primary_color_checks": primary_color_checks,
        "highlight_color_checks": highlight_color_checks,
        "animation_checks": animation_checks,
        "failed_checks": len(failures),
        "failures": failures,
        "ass_pixel_validation_completed": True,
        "encoded_video_pixel_validation_completed": False,
        "production_ready": False,
        "status": (
            "PASSED"
            if not failures
            else "REVIEW_REQUIRED"
        )
    }
