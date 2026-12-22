import json
import time

from pathlib import Path

from unified_subtitle_pixel_validator import (
    validate_unified_subtitle_pixels
)

from unified_subtitle_report_engine import (
    build_unified_subtitle_report
)

from unified_presentation_timing_engine import (
    snapshot_episode
)

from subtitle_audio_provenance_engine import (
    audio_sha256
)


EPISODE = Path(
    "outputs/episodes/009_repaired"
).resolve()

ROOT = Path(
    "outputs/subtitle_verification"
).resolve()

RENDERS = ROOT / "protected_ass_renders"

STYLES = (
    "classic",
    "karaoke",
    "speaker",
    "viral",
    "cinematic"
)

sync = json.loads(
    (ROOT / "episode_009_unified_synchronization.json")
    .read_text(encoding="utf-8-sig")
)

render_report = json.loads(
    (RENDERS / "preview_render_report.json")
    .read_text(encoding="utf-8-sig")
)

stream_report = json.loads(
    (RENDERS / "stream_validation_report.json")
    .read_text(encoding="utf-8-sig")
)

assert render_report["status"] == "PASSED"
assert stream_report["status"] == "PASSED"

assert stream_report["stream_validation_completed"]

render_entries = {
    item["style"]: item
    for item in render_report["reports"]
}

stream_entries = {
    item["style"]: item
    for item in stream_report["reports"]
}

before = snapshot_episode(EPISODE)

protected_outputs = {
    path: audio_sha256(path)
    for path in RENDERS.iterdir()
    if path.is_file()
    and path.name != "unified_pixel_validation.json"
}

results = []

started = time.perf_counter()

print("=" * 65)
print("UNIFIED SUBTITLE PIXEL VALIDATION")
print("=" * 65)

try:

    for style in STYLES:

        render = render_entries[style]
        stream = stream_entries[style]

        assert stream["status"] == "PASSED"

        assert (
            render["ass_file_sha256"]
            == stream["ass_file_sha256"]
        )

        assert (
            render["preview_video_sha256"]
            == stream["preview_video_sha256"]
        )

        assert audio_sha256(
            RENDERS / f"{style}.mp4"
        ) == render["preview_video_sha256"]

        report = build_unified_subtitle_report(
            EPISODE,
            sync,
            language="hi",
            style=style
        )

        result = validate_unified_subtitle_pixels(
            report,
            RENDERS / f"{style}.ass",
            render["ass_file_sha256"]
        )

        results.append(result)

        print("STYLE:", style)

        for key, value in result.items():

            if key != "failures":
                print(key.upper() + ":", value)

        for failure in result["failures"][:10]:
            print("FAILURE:", failure)

        print("-" * 65)

finally:

    assert snapshot_episode(EPISODE) == before

    for path, fingerprint in protected_outputs.items():

        assert audio_sha256(path) == fingerprint

failed_checks = sum(
    item["failed_checks"]
    for item in results
)

summary = {
    "total_styles": len(STYLES),
    "passed_styles": sum(
        item["status"] == "PASSED"
        for item in results
    ),
    "total_checked_frames": sum(
        item["checked_frames"]
        for item in results
    ),
    "total_safe_zone_checks": sum(
        item["safe_zone_checks"]
        for item in results
    ),
    "total_primary_color_checks": sum(
        item["primary_color_checks"]
        for item in results
    ),
    "total_highlight_color_checks": sum(
        item["highlight_color_checks"]
        for item in results
    ),
    "total_animation_checks": sum(
        item["animation_checks"]
        for item in results
    ),
    "total_failed_checks": failed_checks,
    "protected_files": len(before),
    "protected_preview_files": len(protected_outputs),
    "production_files_modified": False,
    "preview_files_modified": False,
    "ass_pixel_validation_completed": True,
    "encoded_video_pixel_validation_completed": False,
    "production_ready": False,
    "execution_time": round(
        time.perf_counter() - started,
        3
    ),
    "reports": results,
    "status": (
        "PASSED"
        if failed_checks == 0
        else "REVIEW_REQUIRED"
    )
}

destination = RENDERS / "unified_pixel_validation.json"

temporary = destination.with_suffix(".json.tmp")

temporary.write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

temporary.replace(destination)

print("=" * 65)
print("UNIFIED SUBTITLE PIXEL VALIDATION SUMMARY")
print("=" * 65)

for key, value in summary.items():

    if key != "reports":
        print(key.upper() + ":", value)

print("REPORT:", destination)

if failed_checks:
    raise SystemExit(1)

print("TOONFORGE UNIFIED PIXEL VALIDATION SUCCESS")
