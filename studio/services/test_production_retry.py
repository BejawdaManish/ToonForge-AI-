import sys
import json
import tempfile

from pathlib import Path
from copy import deepcopy

sys.path.insert(0, str(Path.cwd() / "studio"))

from services.production_retry import (
    get_original_settings,
    prepare_retry
)

from services.checkpoint_reader import STAGES


class MockJob:

    def __init__(self, episode, status="failed"):

        self.episode = episode
        self.status = status

        self.command = [
            sys.executable,
            "-u",
            "production_main.py",
            "--episode", episode,
            "--language", "en",
            "--voice-backend", "piper",
            "--threads", "8",
            "--model", "qwen2.5:7b",
            "--vertical"
        ]

    def snapshot(self):

        return {
            "episode": self.episode,
            "status": self.status
        }


print("=" * 60)
print("TOONFORGE STUDIO RETRY REGRESSION")
print("=" * 60)

original = json.loads(
    Path("outputs/episodes/006/reports/checkpoint.json")
    .read_text(encoding="utf-8-sig")
)

job = MockJob("recovery_test")

settings = get_original_settings(job.command)

assert settings["language"] == "en"
assert settings["voice_backend"] == "piper"
assert settings["threads"] == 8
assert settings["model"] == "qwen2.5:7b"

print("ORIGINAL SETTINGS PRESERVATION: PASSED")

passed = 0

with tempfile.TemporaryDirectory() as directory:

    root = Path(directory)

    episodes = root / "episodes"
    submissions = root / "submissions"

    folder = episodes / "recovery_test"
    reports = folder / "reports"

    reports.mkdir(parents=True)

    path = reports / "checkpoint.json"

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

        path.write_text(
            json.dumps(checkpoint),
            encoding="utf-8"
        )

        request, command = prepare_retry(
            job,
            episodes_root=episodes,
            destination_root=submissions
        )

        assert request["recovery_stage"] == stage
        assert request["story"] == original["manual_story"]

        assert command[
            command.index("--from-stage") + 1
        ] == stage

        passed += 1

        print("RETRY FROM", stage.upper(), ": PASSED")

    for status in ("running", "completed", "pending"):

        try:

            prepare_retry(
                MockJob("recovery_test", status),
                episodes_root=episodes,
                destination_root=submissions
            )

        except RuntimeError:

            print(status.upper(), "JOB PROTECTION: PASSED")

        else:

            raise AssertionError("Invalid job status accepted")

    (folder / "final.mp4").write_bytes(b"test")

    try:

        prepare_retry(
            job,
            episodes_root=episodes,
            destination_root=submissions
        )

    except RuntimeError:

        print("FINAL VIDEO PROTECTION: PASSED")

    else:

        raise AssertionError("Existing video not protected")

for episode in ("005", "006"):

    try:

        prepare_retry(MockJob(episode))

    except RuntimeError:

        print("EPISODE", episode, "PROTECTION: PASSED")

    else:

        raise AssertionError("Completed episode accepted")

print("=" * 60)
print("RECOVERY STAGE TESTS:", passed)
print("TOTAL TESTS:", passed + 7)
print("FAILED: 0")
print("TOONFORGE STUDIO RETRY REGRESSION SUCCESS")
