import json

from pathlib import Path

from unified_subtitle_config_engine import (
    resolve_subtitle_configuration
)


episode = Path("outputs/episodes/009_repaired")

story = json.loads(
    (episode / "story.json").read_text(
        encoding="utf-8-sig"
    )
)

result = resolve_subtitle_configuration(
    story,
    language="hi",
    mode="auto",
    style="karaoke",
    width=720,
    height=1280,
    fps=30
)

assert result["subtitle_mode"] == "hinglish"

assert result["manual_subtitles"] == 6

assert result["automatic_subtitles_required"] == 0

assert result["production_ready"] is False

for key, value in result.items():

    print(key.upper() + ":", value)

print("LIVE SUBTITLE CONFIGURATION SUCCESS")
