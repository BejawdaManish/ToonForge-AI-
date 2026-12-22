import json

from pathlib import Path
from copy import deepcopy

from subtitle_dependency_fingerprint_engine import (
    build_subtitle_dependencies,
    canonical_sha256
)

from unified_presentation_timing_engine import (
    snapshot_episode
)


EPISODE = Path("outputs/episodes/009_repaired")

ROOT = Path("outputs/subtitle_verification")

sync = json.loads(
    (ROOT / "episode_009_unified_synchronization.json")
    .read_text(encoding="utf-8-sig")
)

before = snapshot_episode(EPISODE)

original_sync = deepcopy(sync)

first = build_subtitle_dependencies(
    EPISODE,
    sync,
    language="hi"
)

second = build_subtitle_dependencies(
    EPISODE,
    sync,
    language="hi"
)

assert first == second

assert sync == original_sync

assert snapshot_episode(EPISODE) == before

assert first["production_ready"] is False

assert first["total_dialogues"] == 6

assert first["status"] == "PASSED"

assert canonical_sha256(
    {"a": 1, "b": 2}
) == canonical_sha256(
    {"b": 2, "a": 1}
)

alternative = build_subtitle_dependencies(
    EPISODE,
    sync,
    language="hi",
    style="viral"
)

assert (
    alternative["dependency_sha256"]
    != first["dependency_sha256"]
)

assert (
    alternative["configuration_sha256"]
    != first["configuration_sha256"]
)

assert (
    alternative["file_fingerprints"]
    == first["file_fingerprints"]
)

assert snapshot_episode(EPISODE) == before

print("=" * 65)
print("UNIFIED SUBTITLE DEPENDENCY FINGERPRINT")
print("=" * 65)

for path, digest in sorted(
    first["file_fingerprints"].items()
):
    print("FILE:", path)
    print("SHA256:", digest)

print("=" * 65)
print("EPISODE:", first["episode"])
print("DIALOGUES:", first["total_dialogues"])
print("DEPENDENCIES:", first["total_dependencies"])
print("CONFIGURATION_SHA256:", first["configuration_sha256"])
print("SYNCHRONIZATION_SHA256:", first["synchronization_sha256"])
print("DEPENDENCY_SHA256:", first["dependency_sha256"])
print("DETERMINISTIC_FINGERPRINT: True")
print("CONFIGURATION_CHANGE_DETECTED: True")
print("INPUT_REPORT_PRESERVED: True")
print("PROTECTED_FILES:", len(before))
print("PRODUCTION_FILES_MODIFIED: False")
print("PRODUCTION_READY: False")
print("STATUS: PASSED")

output = ROOT / "episode_009_subtitle_dependencies.json"

output.write_text(
    json.dumps(first, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("REPORT:", output)
print("TOONFORGE DEPENDENCY FINGERPRINT SUCCESS")
