import json
import subprocess

from pathlib import Path

import numpy as np

ROOT = Path(
    "outputs/subtitle_verification/styling_previews"
).resolve()

STYLES = (
    "classic",
    "karaoke",
    "speaker",
    "viral",
    "cinematic"
)


def rgb(color):

    return np.array(
        [
            int(color[1:3], 16),
            int(color[3:5], 16),
            int(color[5:7], 16)
        ],
        dtype=np.int16
    )


def validate_style(name):

    report = json.loads(
        (ROOT / f"{name}_styling.json")
        .read_text(encoding="utf-8-sig")
    )

    width = report["width"]
    height = report["height"]
    fps = report["fps"]

    segments = [
        segment
        for entry in report["entries"]
        for segment in entry["segments"]
    ]

    expected = {}

    for segment in segments:

        for frame in range(
            segment["start_frame"],
            segment["end_frame_exclusive"]
        ):

            expected[frame] = segment

    command = [
        "ffmpeg",
        "-nostdin",
        "-v", "error",
        "-f", "lavfi",
        "-i",
        f"color=c=0x606060:s={width}x{height}:r={fps}",
        "-vf", f"ass={name}.ass,format=rgb24",
        "-frames:v", str(report["total_frames"]),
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

    measurements = {}
    failures = []

    highlight_checks = 0
    primary_checks = 0
    animation_checks = 0

    try:

        for frame in range(report["total_frames"]):

            data = process.stdout.read(frame_size)

            if len(data) != frame_size:
                raise RuntimeError(
                    f"Incomplete frame: {frame}"
                )

            image = np.frombuffer(
                data,
                dtype=np.uint8
            ).reshape(height, width, 3)

            segment = expected.get(frame)

            if segment is None:
                continue

            crop = image[140:1020, 60:600].astype(
                np.int16
            )

            background = image[0, 0].astype(
                np.int16
            )

            difference = np.max(
                np.abs(crop - background),
                axis=2
            )

            ys, xs = np.where(difference > 5)

            measurements[frame] = {
                "width": (
                    int(xs.max() - xs.min() + 1)
                    if len(xs) else 0
                ),
                "contrast": int(difference.max())
            }

            style = segment["style"]

            active = [
                word
                for word in segment[
                    "highlighting"
                ]["highlights"]

                if word["start_frame"]
                <= frame
                < word["end_frame_exclusive"]
            ]

            if active:

                highlight_checks += 1

                target = rgb(active[0]["color"])

                mask = np.max(
                    np.abs(crop - target),
                    axis=2
                ) <= 30

                if np.count_nonzero(mask) < 5:

                    failures.append({
                        "frame": frame,
                        "reason": "Active color missing",
                        "word": active[0]["word"]
                    })

            animation = segment["animation"]

            if animation["animation"] == "fade":

                keys = animation["keyframes"]

                if not (
                    keys[1]["frame"]
                    <= frame
                    <= keys[-2]["frame"]
                ):
                    continue

            primary_checks += 1

            target = rgb(style["primary_color"])

            mask = np.max(
                np.abs(crop - target),
                axis=2
            ) <= 30

            if np.count_nonzero(mask) < 5:

                failures.append({
                    "frame": frame,
                    "reason": "Primary color missing"
                })

    finally:

        process.stdout.close()
        process.wait()

    if process.returncode != 0:
        raise RuntimeError("FFmpeg failed")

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

    return {
        "style": name,
        "highlight_color_checks": highlight_checks,
        "primary_color_checks": primary_checks,
        "animation_checks": animation_checks,
        "failed_checks": len(failures),
        "failures": failures,
        "production_ready": False,
        "status": (
            "PASSED"
            if not failures
            else "REVIEW_REQUIRED"
        )
    }


reports = []

for name in STYLES:

    result = validate_style(name)

    reports.append(result)

    print("=" * 65)

    for key, value in result.items():

        if key != "failures":
            print(key.upper() + ":", value)

    for failure in result["failures"][:5]:
        print("FAILURE:", failure)


summary = {
    "total_styles": len(reports),
    "passed_styles": sum(
        item["status"] == "PASSED"
        for item in reports
    ),
    "total_highlight_checks": sum(
        item["highlight_color_checks"]
        for item in reports
    ),
    "total_primary_checks": sum(
        item["primary_color_checks"]
        for item in reports
    ),
    "total_animation_checks": sum(
        item["animation_checks"]
        for item in reports
    ),
    "total_failed_checks": sum(
        item["failed_checks"]
        for item in reports
    ),
    "production_ready": False,
    "reports": reports
}

destination = ROOT / "color_animation_validation.json"

destination.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 65)

for key, value in summary.items():

    if key != "reports":
        print(key.upper() + ":", value)

print("REPORT:", destination)

if summary["total_failed_checks"]:
    raise SystemExit(1)

print("COLOR AND ANIMATION VALIDATION SUCCESS")
