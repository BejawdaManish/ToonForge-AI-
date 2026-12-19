import json
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "outputs/universal_audio/story_hi_parler"
OUTPUT = ROOT / "outputs/production/indic_parler_subtitles_v4"

OUTPUT.mkdir(parents=True, exist_ok=True)

timeline = json.loads(
    (SOURCE / "timeline.json").read_text(
        encoding="utf-8-sig"
    )
)

cues = json.loads(
    (SOURCE / "mouth_cues.json").read_text(
        encoding="utf-8-sig"
    )
)["mouthCues"]


def timestamp(seconds):

    ms = round(seconds * 1000)

    hours, ms = divmod(ms, 3600000)
    minutes, ms = divmod(ms, 60000)
    seconds, ms = divmod(ms, 1000)

    return (
        f"{hours:02}:{minutes:02}:"
        f"{seconds:02},{ms:03}"
    )


subtitles = []

for index, line in enumerate(timeline):

    active = [
        cue for cue in cues
        if cue["line_index"] == line["index"]
        and cue["value"] != "X"
    ]

    assert active, f"No active cues: {index}"

    start = max(
        line["start"],
        active[0]["start"] - 0.05
    )

    end = min(
        line["end"],
        active[-1]["end"] + 0.10
    )

    text = textwrap.fill(
        line["text"],
        width=28,
        break_long_words=False,
        break_on_hyphens=False
    )

    subtitles.append(
        f"{index + 1}\n"
        f"{timestamp(start)} --> {timestamp(end)}\n"
        f"{text}\n"
    )

    print("DIALOGUE:", index + 1)
    print("OLD:", round(line["start"], 3),
          round(line["end"], 3))
    print("NEW:", round(start, 3),
          round(end, 3))
    print("TIMING CORRECTION: PASSED")

destination = OUTPUT / "conversation.srt"

destination.write_text(
    "\n".join(subtitles),
    encoding="utf-8"
)

print("TOTAL SUBTITLES:", len(subtitles))
print("TOONFORGE SUBTITLE V4 SUCCESS")