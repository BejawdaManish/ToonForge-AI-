import json
import time

from pathlib import Path
from copy import deepcopy

from protected_subtitle_preview_engine import (
    render_protected_subtitle_preview
)

from unified_subtitle_report_engine import (
    build_unified_subtitle_report
)

from subtitle_configuration_binding_engine import (
    bind_subtitle_configuration
)

from unified_presentation_timing_engine import (
    snapshot_episode
)

from subtitle_audio_provenance_engine import (
    audio_sha256
)


ROOT = Path("outputs/subtitle_verification")

EPISODE = Path("outputs/episodes/009_repaired")

DESTINATION = ROOT / "protected_ass_renders"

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

before = snapshot_episode(EPISODE)

original_sync = deepcopy(sync)

results = []

started = time.perf_counter()

print("=" * 65)
print("PROTECTED ASS PREVIEW RENDERING")
print("=" * 65)

for style in STYLES:

    report = build_unified_subtitle_report(
        EPISODE,
        sync,
        language="hi",
        style=style
    )

    binding = bind_subtitle_configuration(
        EPISODE,
        sync,
        report,
        language="hi",
        style=style
    )

    original_report = deepcopy(report)
    original_binding = deepcopy(binding)

    result = render_protected_subtitle_preview(
        EPISODE,
        sync,
        report,
        binding,
        DESTINATION,
        language="hi",
        style=style
    )

    assert result["status"] == "PASSED"
    assert result["preview_rendered"] is True
    assert result["guard_revalidated"] is True
    assert result["production_ready"] is False
    assert result["render_verified"] is False

    assert result["total_dialogues"] == 6
    assert result["total_segments"] == 6

    assert audio_sha256(
        Path(result["preview_video"])
    ) == result["preview_video_sha256"]

    assert audio_sha256(
        Path(result["ass_file"])
    ) == result["ass_file_sha256"]

    assert report == original_report
    assert binding == original_binding
    assert sync == original_sync

    assert snapshot_episode(EPISODE) == before

    results.append(result)

    print("-" * 65)

    for key, value in result.items():
        print(key.upper() + ":", value)

    print("-" * 65)

assert snapshot_episode(EPISODE) == before

summary = {
    "total_styles": len(STYLES),
    "passed_styles": len(results),
    "failed_styles": 0,
    "total_preview_videos": len(results),
    "total_ass_events": sum(
        item["ass_events"]
        for item in results
    ),
    "total_subtitle_frames": sum(
        item["subtitle_frames"]
        for item in results
    ),
    "total_highlighted_frames": sum(
        item["highlighted_frames"]
        for item in results
    ),
    "total_video_bytes": sum(
        item["preview_video_bytes"]
        for item in results
    ),
    "protected_files": len(before),
    "production_files_modified": False,
    "input_reports_preserved": True,
    "stream_validation_completed": False,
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

output = DESTINATION / "preview_render_report.json"

temporary = output.with_suffix(".json.tmp")

temporary.write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

temporary.replace(output)

print("=" * 65)
print("PROTECTED ASS PREVIEW RENDER SUMMARY")
print("=" * 65)

for key, value in summary.items():

    if key != "reports":
        print(key.upper() + ":", value)

print("REPORT:", output)
print("TOONFORGE PROTECTED ASS RENDER SUCCESS")
