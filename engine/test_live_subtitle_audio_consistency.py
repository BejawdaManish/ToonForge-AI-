import json

from pathlib import Path

from subtitle_audio_consistency_validator import (
    validate_audio_timeline_consistency
)


episode = Path("outputs/episodes/009_repaired")

report = validate_audio_timeline_consistency(
    episode
)

assert report["status"] == "PASSED"
assert report["total_dialogues"] == 6
assert report["expected_samples"] == 391200
assert report["audio_integrity"] is True
assert report["timeline_integrity"] is True
assert report["production_files_modified"] is False
assert report["production_ready"] is False

print("=" * 65)
print("SUBTITLE AUDIO AND TIMELINE CONSISTENCY")
print("=" * 65)

for entry in report["entries"]:

    print("DIALOGUE:", entry["index"])
    print("SAMPLES:", entry["samples"])
    print("DURATION_ERROR:", entry["duration_error"])
    print("VALID:", entry["valid"])
    print("-" * 65)

for key, value in report.items():

    if key != "entries":
        print(key.upper() + ":", value)

output = Path(
    "outputs/subtitle_verification/"
    "episode_009_audio_consistency.json"
)

output.write_text(
    json.dumps(
        report,
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

print("REPORT:", output)
print("TOONFORGE AUDIO CONSISTENCY SUCCESS")
