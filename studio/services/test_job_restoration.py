import sys
import tempfile

from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "studio"))

from services.job_metadata import save_job_metadata

from services.job_restoration import (
    RestoredProductionJob,
    restore_saved_jobs
)

print("=" * 60)
print("TOONFORGE JOB RESTORATION TEST")
print("=" * 60)

with tempfile.TemporaryDirectory() as directory:

    root = Path(directory)

    folder = root / "restore_test_001"

    command = [
        sys.executable,
        "-u",
        "production_main.py",
        "--episode", "restore_test",
        "--language", "hi",
        "--voice-backend", "piper",
        "--threads", "6",
        "--model", "qwen2.5:7b",
        "--vertical"
    ]

    metadata = {
        "job_id": folder.name,
        "episode": "restore_test",
        "command": command,
        "status": "failed",
        "returncode": 1,
        "error": "Simulated failure",
        "process_id": 12345
    }

    save_job_metadata(folder, metadata)

    (folder / "production.log").write_text(
        "Original production log",
        encoding="utf-8"
    )

    job = RestoredProductionJob(folder)

    assert job.id == folder.name

    print("JOB ID RESTORATION: PASSED")

    assert job.episode == "restore_test"

    print("EPISODE RESTORATION: PASSED")

    assert job.command == command

    print("COMMAND RESTORATION: PASSED")

    settings = job.original_settings()

    assert settings["language"] == "hi"

    print("LANGUAGE RESTORATION: PASSED")

    assert settings["voice_backend"] == "piper"

    print("VOICE BACKEND RESTORATION: PASSED")

    assert settings["threads"] == 6

    print("THREAD SETTINGS RESTORATION: PASSED")

    assert settings["model"] == "qwen2.5:7b"

    print("MODEL RESTORATION: PASSED")

    assert job.snapshot()["status"] == "failed"

    print("JOB STATUS RESTORATION: PASSED")

    assert job.snapshot()["returncode"] == 1

    print("EXIT CODE RESTORATION: PASSED")

    assert job.snapshot()["process_id"] == 12345

    print("PROCESS ID RESTORATION: PASSED")

    assert job.read_logs() == "Original production log"

    print("PRODUCTION LOG RESTORATION: PASSED")

    jobs, errors = restore_saved_jobs(root)

    assert len(jobs) == 1
    assert not errors
    assert job.id in jobs

    print("SAVED JOB DISCOVERY: PASSED")

    metadata["episode"] = "wrong_episode"

    save_job_metadata(folder, metadata)

    invalid = RestoredProductionJob(folder)

    try:

        invalid.original_settings()

    except ValueError:

        print("EPISODE MISMATCH PROTECTION: PASSED")

    else:

        raise AssertionError("Episode mismatch accepted")

    metadata["episode"] = "restore_test"
    metadata["status"] = "running"

    save_job_metadata(folder, metadata)

    restored = RestoredProductionJob(folder)

    assert restored.snapshot()["status"] == "running"

    print("RUNNING STATE PRESERVATION: PASSED")

print("=" * 60)
print("TOTAL TESTS: 14")
print("FAILED: 0")
print("TOONFORGE JOB RESTORATION SUCCESS")
