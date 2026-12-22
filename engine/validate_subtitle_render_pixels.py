import json
import subprocess
import hashlib

from pathlib import Path

import numpy as np

from subtitle_animation_effect_engine import (
    evaluate_subtitle_animation
)


ROOT = Path(
    "outputs/subtitle_verification/styling_previews"
).resolve()

EPISODE = Path(
    "outputs/episodes/009_repaired"
).resolve()

STYLES = (
    "classic",
    "karaoke",
    "speaker",
    "viral",
    "cinematic"
)


def snapshot_episode():

    return {
        str(path.relative_to(EPISODE)):
        hashlib.sha256(path.read_bytes()).hexdigest()

        for path in EPISODE.rglob("*")
        if path.is_file()
    }


def validate_style(name):

    report = json.loads(
        (ROOT / f"{name}_styling.json")
        .read_text(encoding="utf-8-sig")
    )

    width = report["width"]
    height = report["height"]
    fps = report["fps"]
    total_frames = report["total_frames"]

    expected = {}

    for entry in report["entries"]:

        for segment in entry["segments"]:

            for frame in range(
                segment["start_frame"],
                segment["end_frame_exclusive"]
            ):

                if frame in expected:
                    raise ValueError("Overlapping segments")

                expected[frame] = segment

    command = [
        "ffmpeg", "-nostdin",
        "-v", "error",
        "-f", "lavfi",
        "-i",
        f"color=c=0x606060:s={width}x{height}:r={fps}",
        "-vf", f"ass={name}.ass,format=rgb24",
        "-frames:v", str(total_frames),
        "-threads", "1",
        "-f", "rawvideo",
        "-"
    ]

    process = subprocess.Popen(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE
    )

    frame_size = width * height * 3

    checked = 0
    visible = 0
    expected_visible = 0
    unexpected_visible = 0
    missing_visible = 0
    safe_violations = 0

    failures = []

    try:

        for frame in range(total_frames):

            data = process.stdout.read(frame_size)

            if len(data) != frame_size:
                raise RuntimeError(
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

            has_subtitle = len(xs) > 0

            segment = expected.get(frame)

            should_be_visible = False

            if segment is not None:

                animation = evaluate_subtitle_animation(
                    segment["animation"],
                    frame
                )

                should_be_visible = (
                    animation["opacity"] > 0
                )

            checked += 1
            visible += int(has_subtitle)
            expected_visible += int(
                should_be_visible
            )

            if has_subtitle and not should_be_visible:

                unexpected_visible += 1

                failures.append({
                    "frame": frame,
                    "reason": "Unexpected subtitle"
                })

            if should_be_visible and not has_subtitle:

                missing_visible += 1

                failures.append({
                    "frame": frame,
                    "reason": "Missing subtitle"
                })

            if has_subtitle and segment is not None:

                zone = segment[
                    "positioning"
                ]["safe_zone"]

                bounds = {
                    "left": int(xs.min()),
                    "right": int(xs.max()),
                    "top": int(ys.min()),
                    "bottom": int(ys.max())
                }

                inside = (
                    bounds["left"] >= zone["safe_left"]
                    and bounds["right"] < zone["safe_right"]
                    and bounds["top"] >= zone["safe_top"]
                    and bounds["bottom"] < zone["safe_bottom"]
                )

                if not inside:

                    safe_violations += 1

                    failures.append({
                        "frame": frame,
                        "reason": "Safe-zone violation",
                        "bounds": bounds
                    })

    finally:

        process.stdout.close()

        if process.poll() is None:
            process.wait()

    if process.returncode != 0:
        raise RuntimeError("FFmpeg validation failed")

    return {
        "style": name,
        "checked_frames": checked,
        "visible_frames": visible,
        "expected_visible_frames": expected_visible,
        "unexpected_visible_frames": unexpected_visible,
        "missing_visible_frames": missing_visible,
        "safe_zone_violations": safe_violations,
        "failed_checks": len(failures),
        "failures": failures,
        "production_ready": False,
        "status": (
            "PASSED"
            if not failures
            else "REVIEW_REQUIRED"
        )
    }


before = snapshot_episode()

reports = []

try:

    for name in STYLES:

        result = validate_style(name)

        reports.append(result)

        print("=" * 65)

        for key, value in result.items():

            if key != "failures":
                print(key.upper() + ":", value)

        for failure in result["failures"][:5]:
            print("FAILURE:", failure)

finally:

    if before != snapshot_episode():
        raise RuntimeError("Production files modified")


summary = {
    "total_styles": len(reports),
    "passed_styles": sum(
        item["status"] == "PASSED"
        for item in reports
    ),
    "total_checked_frames": sum(
        item["checked_frames"]
        for item in reports
    ),
    "total_failed_checks": sum(
        item["failed_checks"]
        for item in reports
    ),
    "production_files_modified": False,
    "production_ready": False,
    "reports": reports
}

destination = ROOT / "pixel_validation_report.json"

destination.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 65)
print("TOTAL_STYLES:", summary["total_styles"])
print("PASSED_STYLES:", summary["passed_styles"])
print("TOTAL_CHECKED_FRAMES:", summary["total_checked_frames"])
print("TOTAL_FAILED_CHECKS:", summary["total_failed_checks"])
print("PRODUCTION_FILES_MODIFIED: False")
print("REPORT:", destination)
