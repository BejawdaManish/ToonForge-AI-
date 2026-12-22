import json

from pathlib import Path
from copy import deepcopy

from unified_ass_adapter_engine import (
    build_unified_ass_document
)

from unified_subtitle_report_engine import (
    build_unified_subtitle_report
)

from subtitle_configuration_binding_engine import (
    bind_subtitle_configuration
)

from subtitle_execution_guard import (
    guard_subtitle_execution
)

from unified_presentation_timing_engine import (
    snapshot_episode
)


ROOT = Path("outputs/subtitle_verification")
EPISODE = Path("outputs/episodes/009_repaired")

DESTINATION = ROOT / "unified_ass_previews"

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

DESTINATION.mkdir(
    parents=True,
    exist_ok=True
)

results = []

print("=" * 65)
print("UNIFIED ASS CONVERSION VALIDATION")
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

    guard = guard_subtitle_execution(
        EPISODE,
        sync,
        report,
        binding,
        language="hi",
        style=style
    )

    assert guard["preview_render_allowed"] is True
    assert guard["production_execution_allowed"] is False

    original_report = deepcopy(report)

    result = build_unified_ass_document(report)

    second = build_unified_ass_document(report)

    assert result == second
    assert report == original_report

    assert result["status"] == "PASSED"
    assert result["total_dialogues"] == 6
    assert result["total_segments"] == 6
    assert result["production_ready"] is False
    assert result["render_verified"] is False

    destination = DESTINATION / f"{style}.ass"

    temporary = destination.with_suffix(".ass.tmp")

    temporary.write_text(
        result["document"],
        encoding="utf-8-sig",
        newline="\n"
    )

    temporary.replace(destination)

    assert destination.read_text(
        encoding="utf-8-sig"
    ) == result["document"]

    metadata = {
        key: value
        for key, value in result.items()
        if key != "document"
    }

    metadata["guard_sha256"] = guard["guard_sha256"]
    metadata["deterministic_conversion"] = True
    metadata["ass_file"] = str(destination)

    results.append(metadata)

    print("STYLE:", style)

    for key, value in metadata.items():

        if key != "style_name":
            print(key.upper() + ":", value)

    print("-" * 65)

assert sync == original_sync
assert snapshot_episode(EPISODE) == before

summary = {
    "total_styles": len(STYLES),
    "passed_styles": len(results),
    "failed_styles": 0,
    "total_dialogues": sum(
        item["total_dialogues"]
        for item in results
    ),
    "total_segments": sum(
        item["total_segments"]
        for item in results
    ),
    "total_events": sum(
        item["events"]
        for item in results
    ),
    "protected_files": len(before),
    "production_files_modified": False,
    "render_verified": False,
    "production_ready": False,
    "reports": results,
    "status": "PASSED"
}

output = DESTINATION / "conversion_report.json"

output.write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("=" * 65)
print("UNIFIED ASS CONVERSION SUMMARY")
print("=" * 65)

for key, value in summary.items():

    if key != "reports":
        print(key.upper() + ":", value)

print("REPORT:", output)
print("TOONFORGE UNIFIED ASS CONVERSION SUCCESS")
