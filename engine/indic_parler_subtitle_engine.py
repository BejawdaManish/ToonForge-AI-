import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "outputs/universal_audio/story_hi_parler/timeline.json"
OUTPUT = ROOT / "outputs/production/indic_parler_subtitles"

OUTPUT.mkdir(parents=True, exist_ok=True)


def timestamp(seconds):

    ms = round(seconds * 1000)

    hours, ms = divmod(ms, 3600000)
    minutes, ms = divmod(ms, 60000)
    seconds, ms = divmod(ms, 1000)

    return (
        f"{hours:02}:{minutes:02}:"
        f"{seconds:02},{ms:03}"
    )


timeline = json.loads(
    SOURCE.read_text(encoding="utf-8-sig")
)

subtitles = []

for index, line in enumerate(timeline, 1):

    start = timestamp(line["start"])
    end = timestamp(line["end"])

    subtitles.append(
        f"{index}\n"
        f"{start} --> {end}\n"
        f"{line['text']}\n"
    )

destination = OUTPUT / "conversation.srt"

destination.write_text(
    "\n".join(subtitles),
    encoding="utf-8"
)

print("SUBTITLE LINES:", len(subtitles))
print("FILE:", destination)
print("TOONFORGE SUBTITLE SUCCESS")