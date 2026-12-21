import sys
import tempfile

from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "studio"))

from services.production_executor import ProductionManager
from services.job_restoration import RestoredProductionJob

print("=" * 60)
print("TOONFORGE MANAGER RESTART TEST")
print("=" * 60)

with tempfile.TemporaryDirectory() as directory:

    manager = ProductionManager(job_root=directory)

    completed = manager.launch(
        [
            sys.executable,
            "-c",
            "print('Persistent production test')"
        ],
        "restart_completed"
    )

    completed.wait(timeout=15)

    assert completed.snapshot()["status"] == "completed"

    print("ORIGINAL PRODUCTION COMPLETION: PASSED")

    failed = manager.launch(
        [
            sys.executable,
            "-c",
            "import sys; sys.exit(7)"
        ],
        "restart_failed"
    )

    failed.wait(timeout=15)

    assert failed.snapshot()["status"] == "failed"

    print("ORIGINAL PRODUCTION FAILURE: PASSED")

    restarted = ProductionManager(job_root=directory)

    jobs = restarted.list_jobs()

    assert len(jobs) == 2

    print("PERSISTENT JOB DISCOVERY: PASSED")

    restored_completed = restarted.get(completed.id)

    restored_failed = restarted.get(failed.id)

    assert isinstance(
        restored_completed,
        RestoredProductionJob
    )

    assert isinstance(
        restored_failed,
        RestoredProductionJob
    )

    print("RESTORED JOB TYPES: PASSED")

    assert restored_completed.snapshot()["status"] == "completed"

    print("COMPLETED STATE RESTORATION: PASSED")

    assert restored_failed.snapshot()["status"] == "failed"

    print("FAILED STATE RESTORATION: PASSED")

    assert restored_failed.snapshot()["returncode"] == 7

    print("EXIT CODE RESTORATION: PASSED")

    assert restored_completed.command == completed.command

    print("ORIGINAL COMMAND RESTORATION: PASSED")

    assert (
        "Persistent production test"
        in restored_completed.read_logs()
    )

    print("PRODUCTION LOG RESTORATION: PASSED")

    assessment = restarted.assess_recovery(completed.id)

    assert not assessment["recovery_allowed"]

    print("COMPLETED JOB RECOVERY PROTECTION: PASSED")

    assert not restarted.restoration_errors

    print("RESTORATION ERROR CHECK: PASSED")

    assert len(restarted.list_jobs()) == 2

    print("NO AUTOMATIC JOB RELAUNCH: PASSED")

print("=" * 60)
print("TOTAL TESTS: 12")
print("FAILED: 0")
print("TOONFORGE MANAGER RESTART SUCCESS")
