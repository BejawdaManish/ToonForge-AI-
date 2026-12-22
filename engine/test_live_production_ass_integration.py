import json

from pathlib import Path
from tempfile import TemporaryDirectory

from production_config import ProductionConfig

from production_ass_integration import (
    supports_production_ass,
    prepare_production_ass
)

from unified_presentation_timing_engine import (
    snapshot_episode
)

config = ProductionConfig(
    episode_id="009_repaired",
    language="hi"
)

story = json.loads(
    config.story.read_text(encoding="utf-8-sig")
)

before = snapshot_episode(config.root)

assert supports_production_ass(config, story)

destination = Path(
    "outputs/subtitle_verification"
).resolve()

destination.mkdir(parents=True, exist_ok=True)

with TemporaryDirectory(
    prefix="production_ass_",
    dir=destination
) as workspace:

    result = prepare_production_ass(
        config,
        story,
        workspace
    )

    assert result["validation"]["status"] == "PASSED"

    print("ASS RENDERING: PASSED")
    print("LEGACY REPORT COMPATIBILITY: PASSED")
    print("AUDIO PRESERVED:",
          result["validation"]["decoded_audio_preserved"])
    print("FRAME TIMING PRESERVED:",
          result["validation"]["frame_timing_preserved"])

assert snapshot_episode(config.root) == before

print("PROTECTED FILES:", len(before))
print("PRODUCTION FILES MODIFIED: False")
print("TOONFORGE PRODUCTION ASS INTEGRATION SUCCESS")
