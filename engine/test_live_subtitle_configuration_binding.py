import json

from pathlib import Path
from copy import deepcopy

from subtitle_configuration_binding_engine import (
    bind_subtitle_configuration,
    validate_configuration_binding
)

from unified_subtitle_report_engine import (
    build_unified_subtitle_report
)

from unified_subtitle_integrity_validator import (
    validate_unified_subtitle_report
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
original_sync = deepcopy(sync)

report = build_unified_subtitle_report(
    EPISODE,
    sync,
    language="hi",
    mode="auto",
    style="karaoke"
)

integrity = validate_unified_subtitle_report(
    EPISODE,
    sync,
    report,
    language="hi",
    mode="auto",
    style="karaoke"
)

assert integrity["valid"] is True

original_report = deepcopy(report)

binding = bind_subtitle_configuration(
    EPISODE,
    sync,
    report,
    language="hi"
)

second = bind_subtitle_configuration(
    EPISODE,
    sync,
    report,
    language="hi"
)

assert binding == second

validation = validate_configuration_binding(
    EPISODE,
    sync,
    report,
    binding,
    language="hi"
)

assert validation["valid"] is True
assert validation["engine_integrity"] is True
assert validation["configuration_integrity"] is True
assert validation["dependency_integrity"] is True
assert validation["subtitle_report_integrity"] is True
assert validation["production_ready"] is False

assert report == original_report
assert sync == original_sync
assert snapshot_episode(EPISODE) == before

print("=" * 65)
print("SUBTITLE CONFIGURATION BINDING VALIDATION")
print("=" * 65)

for name in sorted(binding["engine_fingerprints"]):
    print("BOUND ENGINE:", name)

print("=" * 65)

for key, value in validation.items():
    print(key.upper() + ":", value)

print("DETERMINISTIC_BINDING: True")
print("INPUT_REPORTS_PRESERVED: True")
print("PROTECTED_FILES:", len(before))
print("PRODUCTION_FILES_MODIFIED: False")

output = ROOT / "episode_009_configuration_binding.json"

output.write_text(
    json.dumps(
        binding,
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

print("REPORT:", output)
print("TOONFORGE CONFIGURATION BINDING SUCCESS")
