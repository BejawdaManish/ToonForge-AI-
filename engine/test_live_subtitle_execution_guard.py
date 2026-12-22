import json

from pathlib import Path
from copy import deepcopy

from subtitle_execution_guard import (
    guard_subtitle_execution
)

from subtitle_configuration_binding_engine import (
    bind_subtitle_configuration
)

from unified_subtitle_report_engine import (
    build_unified_subtitle_report
)

from unified_presentation_timing_engine import (
    snapshot_episode
)


ROOT = Path("outputs/subtitle_verification")
EPISODE = Path("outputs/episodes/009_repaired")

sync = json.loads(
    (ROOT / "episode_009_unified_synchronization.json")
    .read_text(encoding="utf-8-sig")
)

before = snapshot_episode(EPISODE)

report = build_unified_subtitle_report(
    EPISODE,
    sync,
    language="hi"
)

binding = bind_subtitle_configuration(
    EPISODE,
    sync,
    report,
    language="hi"
)

original_sync = deepcopy(sync)
original_report = deepcopy(report)
original_binding = deepcopy(binding)

guard = guard_subtitle_execution(
    EPISODE,
    sync,
    report,
    binding,
    language="hi"
)

assert guard["status"] == "PASSED"
assert guard["total_checks"] == 7
assert guard["passed_checks"] == 7
assert guard["failed_checks"] == 0

assert guard["validated_dialogues"] == 6
assert guard["validated_dependencies"] == 19
assert guard["validated_audio_samples"] == 391200

assert guard["preview_render_allowed"] is True
assert guard["production_execution_allowed"] is False
assert guard["production_ready"] is False
assert guard["render_verified"] is False

assert sync == original_sync
assert report == original_report
assert binding == original_binding

assert snapshot_episode(EPISODE) == before

second = guard_subtitle_execution(
    EPISODE,
    sync,
    report,
    binding,
    language="hi"
)

assert guard == second

print("=" * 65)
print("PROTECTED SUBTITLE EXECUTION GUARD")
print("=" * 65)

for name, result in guard["checks"].items():

    print("CHECK:", name)
    print("STATUS:", result["status"])
    print("-" * 65)

for key, value in guard.items():

    if key != "checks":
        print(key.upper() + ":", value)

print("DETERMINISTIC_GUARD: True")

output = ROOT / "episode_009_execution_guard.json"

output.write_text(
    json.dumps(
        guard,
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

print("REPORT:", output)
print("TOONFORGE SUBTITLE EXECUTION GUARD SUCCESS")
