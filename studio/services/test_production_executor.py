import sys
import time
import tempfile

from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from services.production_executor import (
    ProductionManager
)

print("=" * 60)
print("TOONFORGE BACKGROUND EXECUTION TEST")
print("=" * 60)

with tempfile.TemporaryDirectory() as directory:

    manager = ProductionManager(
        job_root=directory
    )

    command = [
        sys.executable,
        "-u",
        "-c",
        (
            "import time; "
            "print('STAGE 1: STORY'); "
            "time.sleep(2); "
            "print('STAGE 2: AUDIO'); "
            "print('PRODUCTION SUCCESS')"
        )
    ]

    job = manager.launch(
        command,
        "background_test"
    )

    assert job.snapshot()["status"] == "running"

    print("BACKGROUND EXECUTION: PASSED")

    try:

        manager.launch(
            command,
            "duplicate_test"
        )

    except RuntimeError:

        print("CONCURRENT JOB PROTECTION: PASSED")

    else:

        raise AssertionError(
            "Concurrent job accepted"
        )

    result = job.wait(timeout=15)

    assert result["status"] == "completed"

    assert result["returncode"] == 0

    assert manager.get(job.id) is job

    logs = job.read_logs()

    assert "STAGE 1: STORY" in logs

    assert "STAGE 2: AUDIO" in logs

    assert "PRODUCTION SUCCESS" in logs

    print("SUCCESS STATUS: PASSED")
    print("JOB RETRIEVAL: PASSED")
    print("LOG CAPTURE: PASSED")

    failed = manager.launch(
        [
            sys.executable,
            "-u",
            "-c",
            "import sys; print('TEST ERROR'); sys.exit(7)"
        ],
        "failure_test"
    )

    result = failed.wait(timeout=15)

    assert result["status"] == "failed"

    assert result["returncode"] == 7

    assert "TEST ERROR" in failed.read_logs()

    print("FAILURE DETECTION: PASSED")

    missing = manager.launch(
        [
            str(
                Path(directory)
                / "nonexistent_program.exe"
            )
        ],
        "missing_program_test"
    )

    result = missing.wait(timeout=15)

    assert result["status"] == "failed"

    assert result["error"]

    print("PROCESS LAUNCH ERROR HANDLING: PASSED")

    try:

        job.start()

    except RuntimeError:

        print("DUPLICATE START PROTECTION: PASSED")

    else:

        raise AssertionError("Duplicate start accepted")

print("=" * 60)
print("TOTAL TESTS: 8")
print("PASSED: 8")
print("FAILED: 0")
print("TOONFORGE BACKGROUND EXECUTION SUCCESS")
