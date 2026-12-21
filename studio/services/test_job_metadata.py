import sys
import tempfile

from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "studio"))

from services.job_metadata import (
    save_job_metadata,
    load_job_metadata,
    scan_job_metadata
)

print("=" * 60)
print("TOONFORGE JOB METADATA TEST")
print("=" * 60)

with tempfile.TemporaryDirectory() as directory:

    root = Path(directory)

    folder = root / "test_job_001"

    metadata = {
        "job_id": "test_job_001",
        "episode": "metadata_test",
        "command": [
            sys.executable,
            "production_main.py",
            "--episode", "metadata_test",
            "--language", "en",
            "--voice-backend", "piper",
            "--threads", "8",
            "--model", "qwen2.5:7b"
        ],
        "status": "pending",
        "returncode": None,
        "error": None
    }

    path = save_job_metadata(folder, metadata)

    assert path.is_file()

    print("METADATA CREATION: PASSED")

    restored = load_job_metadata(folder)

    assert restored["command"] == metadata["command"]

    print("ORIGINAL COMMAND PRESERVATION: PASSED")

    assert restored["episode"] == metadata["episode"]

    print("EPISODE IDENTITY: PASSED")

    for status in (
        "running",
        "failed",
        "completed"
    ):

        metadata["status"] = status

        save_job_metadata(folder, metadata)

        assert load_job_metadata(folder)["status"] == status

        print(status.upper(), "STATE PERSISTENCE: PASSED")

    jobs, errors = scan_job_metadata(root)

    assert len(jobs) == 1
    assert not errors

    print("JOB DISCOVERY: PASSED")

    assert not list(folder.glob("*.tmp"))

    print("TEMPORARY FILE CLEANUP: PASSED")

    corrupt = root / "corrupted_job"

    corrupt.mkdir()

    (corrupt / "job.json").write_text(
        "invalid json",
        encoding="utf-8"
    )

    jobs, errors = scan_job_metadata(root)

    assert len(jobs) == 1
    assert len(errors) == 1

    print("CORRUPTED METADATA HANDLING: PASSED")

    legacy = root / "legacy_job"

    legacy.mkdir()

    (legacy / "production.log").write_text(
        "Old production log",
        encoding="utf-8"
    )

    jobs, errors = scan_job_metadata(root)

    assert len(jobs) == 1
    assert len(errors) == 1

    print("LEGACY JOB COMPATIBILITY: PASSED")

print("=" * 60)
print("TOTAL TESTS: 10")
print("FAILED: 0")
print("TOONFORGE JOB METADATA SUCCESS")
