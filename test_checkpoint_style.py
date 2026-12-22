import sys
import json
import tempfile

from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, "engine")

from production_checkpoint_engine import load_checkpoint

with tempfile.TemporaryDirectory() as directory:

    config = SimpleNamespace(
        episode_id="test_style",
        subtitle_style="karaoke",
        reports=Path(directory)
    )

    checkpoint = load_checkpoint(config)

    assert checkpoint["subtitle_style"] == "karaoke"
    print("PASS: New checkpoint style")

    path = config.reports / "checkpoint.json"

    path.write_text(
        json.dumps(checkpoint),
        encoding="utf-8"
    )

    assert load_checkpoint(config) == checkpoint
    print("PASS: Matching style recovery")

    config.subtitle_style = "cinematic"

    try:
        load_checkpoint(config)
    except RuntimeError as error:
        assert "subtitle style mismatch" in str(error)
        print("PASS: Different style rejected")
    else:
        raise AssertionError("Style mismatch accepted")

    checkpoint.pop("subtitle_style")

    path.write_text(
        json.dumps(checkpoint),
        encoding="utf-8"
    )

    config.subtitle_style = "viral"

    load_checkpoint(config)
    print("PASS: Legacy checkpoint compatibility")

    config.subtitle_style = "karaoke"

    try:
        load_checkpoint(config)
    except RuntimeError as error:
        assert "subtitle style mismatch" in str(error)
        print("PASS: Legacy style mismatch rejected")
    else:
        raise AssertionError("Legacy mismatch accepted")

print("TOTAL TESTS: 5")
print("CHECKPOINT STYLE VALIDATION SUCCESS")
