import sys
import json
import tempfile

from pathlib import Path
from copy import deepcopy

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from services.checkpoint_reader import (
    read_checkpoint,
    STAGES,
    EPISODES
)

print("=" * 60)
print("TOONFORGE CHECKPOINT READER TEST")
print("=" * 60)

completed = read_checkpoint("005")

assert completed["status"] == "COMPLETED"
assert completed["completed_stages"] == 9
assert completed["progress"] == 100.0
assert completed["final_video_exists"]
assert not completed["can_resume"]
assert completed["recovery_stage"] is None

print("COMPLETED EPISODE DETECTION: PASSED")

original = json.loads(
    (EPISODES / "005/reports/checkpoint.json")
    .read_text(encoding="utf-8-sig")
)

with tempfile.TemporaryDirectory() as directory:

    root = Path(directory)

    missing = read_checkpoint("missing", root)

    assert missing["status"] == "NOT_STARTED"

    print("NEW EPISODE DETECTION: PASSED")

    folder = root / "simulation"

    reports = folder / "reports"

    reports.mkdir(parents=True)

    path = reports / "checkpoint.json"

    missing = read_checkpoint("simulation", root)

    assert missing["status"] == "MISSING_CHECKPOINT"

    print("MISSING CHECKPOINT DETECTION: PASSED")

    passed = 0

    for index, stage in enumerate(STAGES):

        checkpoint = deepcopy(original)

        checkpoint["episode"] = "simulation"

        checkpoint["status"] = "FAILED"

        checkpoint["current_stage"] = stage

        for position, name in enumerate(STAGES):

            checkpoint["stages"][name]["status"] = (
                "COMPLETED" if position < index
                else "FAILED" if position == index
                else "PENDING"
            )

        path.write_text(
            json.dumps(checkpoint),
            encoding="utf-8"
        )

        result = read_checkpoint("simulation", root)

        assert result["recovery_stage"] == stage

        assert result["completed_stages"] == index

        assert result["can_resume"]

        assert result["manual_story"] == original["manual_story"]

        passed += 1

        print("RECOVERY FROM", stage.upper(), ": PASSED")

    checkpoint = deepcopy(original)

    checkpoint["episode"] = "simulation"

    path.write_text(
        json.dumps(checkpoint),
        encoding="utf-8"
    )

    result = read_checkpoint("simulation", root)

    assert result["status"] == "MISSING_FINAL_VIDEO"

    assert not result["can_resume"]

    print("MISSING FINAL VIDEO DETECTION: PASSED")

    path.write_text(
        "{invalid json",
        encoding="utf-8"
    )

    result = read_checkpoint("simulation", root)

    assert result["status"] == "INVALID_CHECKPOINT"

    assert not result["can_resume"]

    print("CORRUPTED CHECKPOINT DETECTION: PASSED")

    try:

        read_checkpoint("../005", root)

    except ValueError:

        print("INVALID EPISODE ID PROTECTION: PASSED")

    else:

        raise AssertionError("Unsafe episode ID accepted")

print("=" * 60)
print("STAGE RECOVERY TESTS:", passed)
print("TOTAL TESTS:", passed + 6)
print("FAILED: 0")
print("TOONFORGE CHECKPOINT READER SUCCESS")
