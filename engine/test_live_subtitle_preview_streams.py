import json
import time

from pathlib import Path

from subtitle_preview_stream_validator import (
    validate_preview_streams
)

from subtitle_audio_provenance_engine import (
    audio_sha256
)

from unified_presentation_timing_engine import (
    snapshot_episode
)


EPISODE = Path(
    "outputs/episodes/009_repaired"
).resolve()

ROOT = Path(
    "outputs/subtitle_verification/protected_ass_renders"
).resolve()

STYLES = (
    "classic",
    "karaoke",
    "speaker",
    "viral",
    "cinematic"
)

render_report_path = ROOT / "preview_render_report.json"

render_report = json.loads(
    render_report_path.read_text(
        encoding="utf-8-sig"
    )
)

manifest = json.loads(
    (EPISODE / "audio/audio_manifest.json")
    .read_text(encoding="utf-8-sig")
)

before = snapshot_episode(EPISODE)

report_hash = audio_sha256(render_report_path)

assert render_report["status"] == "PASSED"
assert render_report["production_ready"] is False
assert render_report["passed_styles"] == len(STYLES)
assert render_report["failed_styles"] == 0

entries = {
    item["style"]: item
    for item in render_report["reports"]
}

assert set(entries) == set(STYLES)
assert len(render_report["reports"]) == len(STYLES)

results = []

started = time.perf_counter()

print("=" * 65)
print("PROTECTED SUBTITLE STREAM VALIDATION")
print("=" * 65)

try:

    for style in STYLES:

        item = entries[style]

        assert item["status"] == "PASSED"
        assert item["preview_rendered"] is True
        assert item["production_ready"] is False

        source = EPISODE / "renders/raw_video.mp4"
        preview = ROOT / f"{style}.mp4"
        ass_file = ROOT / f"{style}.ass"

        assert Path(item["source_video"]).resolve() == source
        assert Path(item["preview_video"]).resolve() == preview
        assert Path(item["ass_file"]).resolve() == ass_file

        assert audio_sha256(ass_file) == item[
            "ass_file_sha256"
        ]

        result = validate_preview_streams(
            source_video=source,
            preview_video=preview,
            expected_source_sha256=item[
                "source_video_sha256"
            ],
            expected_preview_sha256=item[
                "preview_video_sha256"
            ],
            width=720,
            height=1280,
            fps=manifest["fps"],
            total_frames=manifest["total_frames"],
            sample_rate=manifest["sample_rate"]
        )

        assert result["status"] == "PASSED"
        assert result["encoded_audio_preserved"]
        assert result["decoded_audio_preserved"]
        assert result["frame_timing_preserved"]
        assert result["full_decode_passed"]
        assert result["production_ready"] is False

        assert audio_sha256(ass_file) == item[
            "ass_file_sha256"
        ]

        result["style"] = style

        result["ass_file_sha256"] = item[
            "ass_file_sha256"
        ]

        result["guard_sha256"] = item[
            "guard_sha256"
        ]

        results.append(result)

        print("STYLE:", style)

        for key, value in result.items():

            if key not in ("style", "metadata"):
                print(key.upper() + ":", value)

        print("METADATA:", result["metadata"])

        print("-" * 65)

    assert len({
        item["decoded_audio_sha256"]
        for item in results
    }) == 1

    assert audio_sha256(
        render_report_path
    ) == report_hash

finally:

    if snapshot_episode(EPISODE) != before:
        raise RuntimeError(
            "Protected production files changed"
        )

summary = {
    "total_styles": len(STYLES),
    "passed_styles": len(results),
    "failed_styles": 0,
    "total_validated_frames": sum(
        item["validated_frames"]
        for item in results
    ),
    "total_validated_audio_packets": sum(
        item["validated_audio_packets"]
        for item in results
    ),
    "maximum_timestamp_error": max(
        item["maximum_timestamp_error"]
        for item in results
    ),
    "encoded_audio_preserved": True,
    "decoded_audio_preserved": True,
    "audio_packet_timing_preserved": True,
    "frame_timing_preserved": True,
    "protected_files": len(before),
    "production_files_modified": False,
    "render_report_preserved": True,
    "stream_validation_completed": True,
    "pixel_validation_completed": False,
    "render_verified": False,
    "production_ready": False,
    "execution_time": round(
        time.perf_counter() - started,
        3
    ),
    "reports": results,
    "status": "PASSED"
}

destination = ROOT / "stream_validation_report.json"

temporary = destination.with_suffix(".json.tmp")

temporary.write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

temporary.replace(destination)

print("=" * 65)
print("SUBTITLE STREAM VALIDATION SUMMARY")
print("=" * 65)

for key, value in summary.items():

    if key != "reports":
        print(key.upper() + ":", value)

print("REPORT:", destination)
print("TOONFORGE SUBTITLE STREAM VALIDATION SUCCESS")
