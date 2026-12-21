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
    STAGES,
    EPISODES
)

from services.production_recovery import (
    build_resume_request,
    build_resume_command
)

print("=" * 60)
print("TOONFORGE PRODUCTION RECOVERY TEST")
print("=" * 60)

original = json.loads(
    (EPISODES / "005/reports/checkpoint.json")
    .read_text(encoding="utf-8-sig")
)

try:

    build_resume_request(
        "005",
        "en",
        "piper"
    )

except RuntimeError:

    print("COMPLETED EPISODE PROTECTION: PASSED")

else:

    raise AssertionError(
        "Completed episode accepted for recovery"
    )

passed = 0

with tempfile.TemporaryDirectory() as directory:

    root = Path(directory)

    episodes = root / "episodes"

    submissions = root / "submissions"

    reports = episodes / "recovery_test" / "reports"

    reports.mkdir(parents=True)

    checkpoint_path = reports / "checkpoint.json"

    for index, stage in enumerate(STAGES):

        checkpoint = deepcopy(original)

        checkpoint["episode"] = "recovery_test"

        checkpoint["status"] = "FAILED"

        checkpoint["current_stage"] = stage

        for position, name in enumerate(STAGES):

            checkpoint["stages"][name]["status"] = (
                "COMPLETED" if position < index
                else "FAILED" if position == index
                else "PENDING"
            )

        checkpoint_path.write_text(
            json.dumps(checkpoint),
            encoding="utf-8"
        )

        request = build_resume_request(
            episode="recovery_test",
            language="en",
            voice_backend="piper",
            episodes_root=episodes
        )

        assert request["mode"] == "resume"

        assert request["recovery_stage"] == stage

        assert request["completed_stages"] == index

        assert request["story"] == original["manual_story"]

        assert request["prompt"] == original["prompt"]

        command = build_resume_command(
            request,
            destination_root=submissions
        )

        assert command[
            command.index("--from-stage") + 1
        ] == stage

        assert command[
            command.index("--episode") + 1
        ] == "recovery_test"

        assert command[
            command.index("--prompt") + 1
        ] == original["prompt"]

        story_path = Path(
            command[command.index("--story-file") + 1]
        )

        restored = json.loads(
            story_path.read_text(encoding="utf-8")
        )

        assert restored == original["manual_story"]

        passed += 1

        print(
            "RECOVERY COMMAND:",
            stage.upper(),
            "| PASSED"
        )

    invalid = deepcopy(request)

    invalid["recovery_stage"] = "invalid_stage"

    try:

        build_resume_command(
            invalid,
            destination_root=submissions
        )

    except ValueError:

        print("INVALID RECOVERY STAGE: PASSED")

    else:

        raise AssertionError(
            "Invalid recovery stage accepted"
        )

    invalid = deepcopy(request)

    invalid["story"]["voices"]["A"] = "missing_voice"

    try:

        build_resume_command(
            invalid,
            destination_root=submissions
        )

    except RuntimeError:

        print("DEPENDENCY PROTECTION: PASSED")

    else:

        raise AssertionError(
            "Missing dependency accepted"
        )

    try:

        build_resume_request(
            "nonexistent",
            "en",
            "piper",
            episodes_root=episodes
        )

    except RuntimeError:

        print("MISSING EPISODE PROTECTION: PASSED")

    else:

        raise AssertionError(
            "Missing episode accepted"
        )

print("=" * 60)
print("RECOVERY COMMAND TESTS:", passed)
print("PROTECTION TESTS: 4")
print("TOTAL TESTS:", passed + 4)
print("FAILED: 0")
print("TOONFORGE PRODUCTION RECOVERY SUCCESS")
