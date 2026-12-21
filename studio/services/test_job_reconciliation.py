import sys
import tempfile

from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd() / "studio"))

from services.job_metadata import (
    save_job_metadata,
    load_job_metadata
)

from services.job_restoration import RestoredProductionJob

from services.job_reconciliation import (
    reconcile_interrupted_job
)

print("=" * 60)
print("TOONFORGE JOB RECONCILIATION TEST")
print("=" * 60)

with tempfile.TemporaryDirectory() as directory:

    root = Path(directory)

    def create_job(status):

        folder = root / "test_job"

        save_job_metadata(
            folder,
            {
                "job_id": "test_job",
                "episode": "test_episode",
                "command": [
                    sys.executable,
                    "production_main.py"
                ],
                "status": status,
                "process_id": 12345,
                "process_created_at": 1234567890.0
            }
        )

        return RestoredProductionJob(folder)

    cases = [
        (
            "MANUAL CONFIRMATION PROTECTION",
            "running", "stopped", True, False
        ),
        (
            "ACTIVE PROCESS PROTECTION",
            "running", "running", True, True
        ),
        (
            "UNKNOWN PROCESS PROTECTION",
            "running", "unknown", True, True
        ),
        (
            "ORPHANED PROCESS PROTECTION",
            "running", "stopped", False, True
        ),
        (
            "COMPLETED JOB PROTECTION",
            "completed", "stopped", True, True
        ),
        (
            "FAILED JOB PROTECTION",
            "failed", "stopped", True, True
        )
    ]

    for name, status, process, clear, confirmed in cases:

        job = create_job(status)

        with patch(
            "services.job_reconciliation.inspect_process",
            return_value={"status": process}
        ), patch(
            "services.job_reconciliation.scan_production_activity",
            return_value={"clear": clear}
        ):

            try:

                reconcile_interrupted_job(
                    job,
                    confirmed=confirmed
                )

            except RuntimeError:

                assert (
                    load_job_metadata(job.folder)["status"]
                    == status
                )

                print(name + ": PASSED")

            else:

                raise AssertionError(name)

    job = create_job("running")

    with patch(
        "services.job_reconciliation.inspect_process",
        return_value={"status": "stopped"}
    ), patch(
        "services.job_reconciliation.scan_production_activity",
        return_value={"clear": True}
    ):

        result = reconcile_interrupted_job(
            job,
            confirmed=True
        )

    assert result["status"] == "failed"

    print("INTERRUPTED JOB RECONCILIATION: PASSED")

    metadata = load_job_metadata(job.folder)

    assert metadata["status"] == "failed"

    assert metadata["previous_status"] == "running"

    assert metadata["reconciled_at"]

    print("RECONCILIATION PERSISTENCE: PASSED")

    assert metadata["command"] == job.command

    assert metadata["episode"] == "test_episode"

    print("ORIGINAL PRODUCTION SETTINGS: PASSED")

    assert metadata["returncode"] is None

    print("UNKNOWN EXIT CODE PRESERVATION: PASSED")

print("=" * 60)
print("TOTAL TESTS: 10")
print("FAILED: 0")
print("TOONFORGE JOB RECONCILIATION SUCCESS")
