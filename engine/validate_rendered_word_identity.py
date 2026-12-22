import json
import re
import hashlib
import subprocess

from copy import deepcopy
from pathlib import Path

import numpy as np

from subtitle_ass_render_engine import (
    build_ass_document,
    ass_color
)

from subtitle_highlight_identity_validator import (
    validate_highlight_identity
)

from subtitle_highlight_contrast_engine import (
    evaluate_highlight_contrast
)


ROOT = Path(
    "outputs/subtitle_verification/styling_previews"
).resolve()

EPISODE = Path(
    "outputs/episodes/009_repaired"
)

STYLES = (
    "classic",
    "karaoke",
    "speaker",
    "viral",
    "cinematic"
)


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def snapshot():

    return {
        str(path.relative_to(EPISODE)):
        hashlib.sha256(path.read_bytes()).hexdigest()
        for path in EPISODE.rglob("*")
        if path.is_file()
    }


def render_frames(filename, report):

    command = [
        "ffmpeg",
        "-nostdin",
        "-v", "error",
        "-f", "lavfi",
        "-i",
        (
            "color=c=0x606060:"
            f"s={report['width']}x{report['height']}:"
            f"r={report['fps']}"
        ),
        "-vf", f"ass={filename},format=rgb24",
        "-frames:v", str(report["total_frames"]),
        "-threads", "1",
        "-f", "rawvideo",
        "-"
    ]

    return subprocess.Popen(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE
    )


def reference_document(report):

    baseline = deepcopy(report)

    expected = {}

    for entry in baseline["entries"]:

        for segment in entry["segments"]:

            style = segment["style"]

            words = list(
                re.finditer(
                    r"\S+",
                    segment["formatted_text"]
                )
            )

            for frame in range(
                segment["start_frame"],
                segment["end_frame_exclusive"]
            ):

                active = [
                    item
                    for item in segment[
                        "highlighting"
                    ]["highlights"]

                    if item["start_frame"]
                    <= frame
                    < item["end_frame_exclusive"]
                ]

                if len(active) > 1:
                    raise ValueError("Overlapping highlights")

                if active:

                    item = active[0]

                    index = item["segment_word_index"]

                    assert words[index].group() == item["word"]

                    expected[frame] = {
                        "word": item["word"],
                        "index": index,
                        "color": item["color"],
                        "primary": style["primary_color"]
                    }

            segment["highlighting"]["highlights"] = []

            segment["animation"]["highlights"] = []

    return (
        build_ass_document(baseline)["document"],
        expected
    )


def parse_ticks(value):

    hours, minutes, seconds = value.split(":")

    seconds, centiseconds = seconds.split(".")

    return (
        int(hours) * 360000
        + int(minutes) * 6000
        + int(seconds) * 100
        + int(centiseconds)
    )


def format_ticks(ticks):

    hours, ticks = divmod(ticks, 360000)

    minutes, ticks = divmod(ticks, 6000)

    seconds, centiseconds = divmod(ticks, 100)

    return (
        f"{hours}:{minutes:02d}:"
        f"{seconds:02d}.{centiseconds:02d}"
    )


def build_reference_ass(document, expected, fps):

    lines = []

    for line in document.splitlines():

        if not line.startswith("Dialogue: "):

            lines.append(line)
            continue

        fields = line.split(",", 9)

        start = parse_ticks(fields[1])
        end = parse_ticks(fields[2])

        first_frame = (start * fps + 99) // 100

        last_frame = (end * fps + 99) // 100

        payload = fields[9]

        tag_end = payload.index("}") + 1

        tags = payload[:tag_end]

        text = payload[tag_end:]

        tokens = list(
            re.finditer(r"(?:\\N|\s)+|[^\s]+", text)
        )

        words = list(
            re.finditer(
                r"\S+",
                text.replace(r"\N", "\n")
            )
        )

        for frame in range(first_frame, last_frame):

            result = text

            item = expected.get(frame)

            if item is not None:

                normalized = text.replace(r"\N", "\n")

                match = words[item["index"]]

                assert match.group() == item["word"]

                result = (
                    normalized[:match.start()]
                    + r"{\1c"
                    + ass_color(item["color"])
                    + "}"
                    + match.group()
                    + r"{\1c"
                    + ass_color(item["primary"])
                    + "}"
                    + normalized[match.end():]
                ).replace("\n", r"\N")

            updated = fields.copy()

            updated[1] = format_ticks(
                frame * 100 // fps
            )

            updated[2] = format_ticks(
                (frame + 1) * 100 // fps
            )

            updated[9] = tags + result

            lines.append(",".join(updated))

    return "\n".join(lines) + "\n"


def validate_style(name, word_report):

    report = read_json(
        ROOT / f"{name}_styling.json"
    )

    for entry in report["entries"]:

        source = word_report["entries"][entry["index"]]

        for segment in entry["segments"]:

            validate_highlight_identity(
                source,
                segment
            )

    baseline, expected = reference_document(report)

    reference = build_reference_ass(
        baseline,
        expected,
        report["fps"]
    )

    baseline_path = ROOT / f"{name}_identity_baseline.ass"

    reference_path = ROOT / f"{name}_identity_reference.ass"

    baseline_path.write_text(
        baseline,
        encoding="utf-8-sig"
    )

    reference_path.write_text(
        reference,
        encoding="utf-8-sig"
    )

    processes = []

    frame_size = (
        report["width"]
        * report["height"]
        * 3
    )

    failures = []

    checked = 0
    highlighted = 0
    static = 0

    try:

        for filename in (
            f"{name}.ass",
            reference_path.name,
            baseline_path.name
        ):

            processes.append(
                render_frames(filename, report)
            )

        for frame in range(report["total_frames"]):

            images = []

            for process in processes:

                data = process.stdout.read(frame_size)

                if len(data) != frame_size:
                    raise RuntimeError(
                        f"Incomplete rendered frame {frame}"
                    )

                images.append(
                    np.frombuffer(
                        data,
                        dtype=np.uint8
                    )
                )

            actual, reference_image, baseline_image = images

            checked += 1

            if not np.array_equal(
                actual,
                reference_image
            ):

                failures.append({
                    "frame": frame,
                    "reason": "Rendered word identity mismatch",
                    "expected": expected.get(frame)
                })

            if frame in expected:

                highlighted += 1

                if np.array_equal(
                    actual,
                    baseline_image
                ):

                    failures.append({
                        "frame": frame,
                        "reason": "Expected highlight not visible",
                        "word": expected[frame]["word"]
                    })

            else:

                static += 1

                if not np.array_equal(
                    actual,
                    baseline_image
                ):

                    failures.append({
                        "frame": frame,
                        "reason": "Unexpected highlight"
                    })

    finally:

        for process in processes:

            if process.stdout:
                process.stdout.close()

            if process.poll() is None:
                process.wait()

    for process in processes:

        if process.returncode != 0:
            raise RuntimeError("FFmpeg rendering failed")

    return {
        "style": name,
        "checked_frames": checked,
        "highlighted_frames": highlighted,
        "non_highlighted_frames": static,
        "failed_checks": len(failures),
        "failures": failures,
        "production_ready": False,
        "status": (
            "PASSED"
            if not failures
            else "REVIEW_REQUIRED"
        )
    }


before = snapshot()

word_report = read_json(
    ROOT.parent / "episode_009_word_timing.json"
)

reports = []

for name in STYLES:

    result = validate_style(
        name,
        word_report
    )

    reports.append(result)

    print("=" * 65)

    for key, value in result.items():

        if key != "failures":
            print(key.upper() + ":", value)

    for failure in result["failures"][:5]:
        print("FAILURE:", failure)

assert before == snapshot()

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
    "total_highlighted_frames": sum(
        item["highlighted_frames"]
        for item in reports
    ),
    "total_non_highlighted_frames": sum(
        item["non_highlighted_frames"]
        for item in reports
    ),
    "total_failed_checks": sum(
        item["failed_checks"]
        for item in reports
    ),
    "protected_production_files": len(before),
    "production_files_modified": False,
    "production_ready": False,
    "reports": reports
}

destination = ROOT / "rendered_word_identity.json"

destination.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 65)
print("RENDERED WORD IDENTITY SUMMARY")
print("=" * 65)

for key, value in summary.items():

    if key != "reports":
        print(key.upper() + ":", value)

print("REPORT:", destination)

if summary["total_failed_checks"]:
    raise SystemExit(1)

print("RENDERED WORD IDENTITY VALIDATION SUCCESS")
