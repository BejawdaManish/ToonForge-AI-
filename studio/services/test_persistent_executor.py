import sys
import tempfile

from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "studio"))

from services.production_executor import ProductionManager
from services.job_metadata import load_job_metadata

print("=" * 60)
print("TOONFORGE PERSISTENT EXECUTOR TEST")
print("=" * 60)

with tempfile.TemporaryDirectory() as directory:

    manager = ProductionManager(
        job_root=directory
    )

    command = [
        sys.executable,
        "-u",
        "-c",
        "print('Persistent job test')"
    ]

    job = manager.launch(
        command,
        "persistent_success"
    )

    result = job.wait(timeout=30)

    assert result["status"] == "completed"

    metadata = load_job_metadata(job.folder)

    assert metadata["status"] == "completed"

    print("COMPLETED JOB PERSISTENCE: PASSED")

    assert metadata["command"] == command

    print("COMMAND PRESERVATION: PASSED")

    assert metadata["episode"] == "persistent_success"

    print("EPISODE PRESERVATION: PASSED")

    assert metadata["returncode"] == 0

    print("EXIT CODE PERSISTENCE: PASSED")

    assert metadata["started_at"]
    assert metadata["finished_at"]

    print("TIMESTAMP PERSISTENCE: PASSED")

    assert isinstance(metadata["process_id"], int)

    print("PROCESS ID PERSISTENCE: PASSED")

    failed = manager.launch(
        [
            sys.executable,
            "-c",
            "raise SystemExit(7)"
        ],
        "persistent_failure"
    )

    failed.wait(timeout=30)

    metadata = load_job_metadata(failed.folder)

    assert metadata["status"] == "failed"
    assert metadata["returncode"] == 7

    print("FAILED JOB PERSISTENCE: PASSED")

    assert failed.log_path.is_file()

    print("PRODUCTION LOG PRESERVATION: PASSED")

print("=" * 60)
print("TOTAL TESTS: 8")
print("FAILED: 0")
print("TOONFORGE PERSISTENT EXECUTOR SUCCESS")
