import json
import hashlib

from pathlib import Path

from subtitle_priority_engine import (
    resolve_episode_subtitles
)


EPISODE = Path(
    "outputs/episodes/009_repaired"
)

OUTPUT = Path(
    "outputs/subtitle_verification"
)

OUTPUT.mkdir(
    parents=True,
    exist_ok=True
)


def snapshot():

    return {
        str(path.relative_to(EPISODE)):
        hashlib.sha256(path.read_bytes()).hexdigest()

        for path in EPISODE.rglob("*")
        if path.is_file()
    }


before = snapshot()

story = json.loads(
    (EPISODE / "story.json").read_text(
        encoding="utf-8-sig"
    )
)

timeline = json.loads(
    (EPISODE / "audio/timeline.json").read_text(
        encoding="utf-8-sig"
    )
)

report = resolve_episode_subtitles(
    story,
    timeline,
    language="hi",
    mode="hinglish"
)

for entry in report["entries"]:

    index = entry["index"]

    assert entry["subtitle_text"] == (
        story["dialogue"][index]["subtitle_text"]
    )

    assert entry["spoken_text"] == (
        timeline[index]["text"]
    )

    assert entry["manual_override"] is True

    assert entry["word_highlighting_allowed"] is False

    print("=" * 65)
    print("DIALOGUE:", index)
    print("SPEAKER:", entry["speaker"])
    print("SPOKEN:", entry["spoken_text"])
    print("SUBTITLE:", entry["subtitle_text"])
    print("SOURCE:", entry["subtitle_source"])
    print("MANUAL_OVERRIDE:", entry["manual_override"])
    print("STATUS: PASSED")


hindi_report = resolve_episode_subtitles(
    story,
    timeline,
    language="hi",
    mode="hindi"
)

for entry in hindi_report["entries"]:

    assert entry["subtitle_text"] == (
        timeline[entry["index"]]["text"]
    )

    assert entry["manual_override"] is False


after = snapshot()

assert before == after

report["protected_production_files"] = len(before)
report["production_files_modified"] = False
report["hindi_mode_validated"] = True

destination = (
    OUTPUT / "episode_009_subtitle_priority.json"
)

destination.write_text(
    json.dumps(
        report,
        indent=4,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

print("=" * 65)
print("SUBTITLE PRIORITY VALIDATION SUMMARY")
print("=" * 65)

for key, value in report.items():

    if key != "entries":
        print(key.upper() + ":", value)

print("REPORT:", destination)
print("SUBTITLE PRIORITY VALIDATION SUCCESS")
