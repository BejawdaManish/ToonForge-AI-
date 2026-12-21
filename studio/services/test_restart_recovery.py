import sys

from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path.cwd() / "studio"))

from services.restart_recovery import assess_restored_job


def assess(status, process_status="stopped", clear=True):

    job = Mock()

    job.id = "restart_test_job"

    job.episode = "restart_test"

    job.metadata = {
        "status": status,
        "process_id": 12345,
        "process_created_at": 1234567890.0
    }

    with patch(
        "services.restart_recovery.inspect_process",
        return_value={"status": process_status}
    ), patch(
        "services.restart_recovery.scan_production_activity",
        return_value={"clear": clear}
    ):

        return assess_restored_job(job)


print("=" * 60)
print("TOONFORGE RESTART RECOVERY TEST")
print("=" * 60)

cases = [
    ("COMPLETED JOB PROTECTION",
     "completed", "stopped", True, False, False),

    ("ACTIVE JOB PROTECTION",
     "running", "running", False, False, False),

    ("INTERRUPTED JOB DETECTION",
     "running", "stopped", True, False, True),

    ("UNKNOWN PROCESS PROTECTION",
     "running", "unknown", True, False, True),

    ("REUSED PID PROTECTION",
     "running", "identity_mismatch", True, False, True),

    ("PENDING JOB PROTECTION",
     "pending", "unknown", True, False, True),

    ("ORPHANED PROCESS PROTECTION",
     "running", "stopped", False, False, False),

    ("FAILED JOB RECOVERY ELIGIBILITY",
     "failed", "stopped", True, True, False),

    ("FAILED JOB ACTIVITY PROTECTION",
     "failed", "stopped", False, False, False),

    ("INVALID STATUS PROTECTION",
     "invalid", "stopped", True, False, False)
]

for name, status, process, clear, allowed, manual in cases:

    result = assess(status, process, clear)

    assert result["recovery_allowed"] == allowed, name

    assert (
        result["manual_confirmation_required"] == manual
    ), name

    print(name + ": PASSED")

print("=" * 60)
print("TOTAL TESTS:", len(cases))
print("FAILED: 0")
print("TOONFORGE RESTART RECOVERY SUCCESS")
