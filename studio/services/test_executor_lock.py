import sys
import tempfile

from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "studio"))

from services.production_executor import ProductionManager
from services.production_lock import ProductionLock

print("=" * 60)
print("TOONFORGE EXECUTOR LOCK INTEGRATION TEST")
print("=" * 60)

with tempfile.TemporaryDirectory() as directory:

    first = ProductionManager(job_root=directory)

    second = ProductionManager(job_root=directory)

    job = first.launch(
        [
            sys.executable,
            "-c",
            "import time; time.sleep(4)"
        ],
        "lock_test_first"
    )

    try:

        assert job.snapshot()["status"] == "running"

        print("FIRST PRODUCTION START: PASSED")

        try:

            second.launch(
                [
                    sys.executable,
                    "-c",
                    "print('Unexpected launch')"
                ],
                "lock_test_second"
            )

        except RuntimeError:

            print("SECOND MANAGER PROTECTION: PASSED")

        else:

            raise AssertionError(
                "Concurrent production allowed"
            )

        lock = ProductionLock(
            Path(directory) / "production.lock"
        )

        try:

            lock.acquire()

        except RuntimeError:

            print("ACTIVE EXECUTION LOCK: PASSED")

        else:

            lock.release()

            raise AssertionError(
                "Production lock was not held"
            )

    finally:

        job.wait(timeout=15)

    assert job.snapshot()["status"] == "completed"

    print("FIRST PRODUCTION COMPLETION: PASSED")

    resumed = second.launch(
        [
            sys.executable,
            "-c",
            "print('Lock released successfully')"
        ],
        "lock_test_third"
    )

    resumed.wait(timeout=15)

    assert resumed.snapshot()["status"] == "completed"

    print("NEXT PRODUCTION ALLOWED: PASSED")

    failed = second.launch(
        [
            sys.executable,
            "-c",
            "import sys; sys.exit(7)"
        ],
        "lock_test_failure"
    )

    failed.wait(timeout=15)

    assert failed.snapshot()["status"] == "failed"

    print("FAILED PRODUCTION HANDLING: PASSED")

    with ProductionLock(
        Path(directory) / "production.lock"
    ):

        pass

    print("LOCK RELEASE AFTER FAILURE: PASSED")

print("=" * 60)
print("TOTAL TESTS: 7")
print("FAILED: 0")
print("TOONFORGE EXECUTOR LOCK SUCCESS")
