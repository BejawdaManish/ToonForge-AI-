import sys
import tempfile

from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd() / "studio"))

from services.production_executor import ProductionManager
from services.production_lock import ProductionLock

print("=" * 60)
print("TOONFORGE LAUNCH SAFETY TEST")
print("=" * 60)

with tempfile.TemporaryDirectory() as directory:

    manager = ProductionManager(job_root=directory)

    command = [
        sys.executable,
        "production_main.py",
        "--episode",
        "launch_safety_test"
    ]

    for name, activity in (
        (
            "ORPHANED PROCESS PROTECTION",
            {
                "clear": False,
                "active_processes": [{"pid": 12345}],
                "inaccessible_processes": []
            }
        ),
        (
            "UNKNOWN PROCESS PROTECTION",
            {
                "clear": False,
                "active_processes": [],
                "inaccessible_processes": [12345]
            }
        )
    ):

        with patch(
            "services.production_executor.scan_production_activity",
            return_value=activity
        ), patch(
            "services.production_executor.subprocess.Popen"
        ) as process:

            try:

                manager.launch(
                    command,
                    "launch_safety_test"
                )

            except RuntimeError:

                assert not process.called

                print(name + ": PASSED")

            else:

                raise AssertionError(
                    "Unsafe production launch allowed"
                )

        with ProductionLock(
            Path(directory) / "production.lock"
        ):

            pass

    print("LOCK RELEASE AFTER BLOCKED LAUNCH: PASSED")

    assert not manager.list_jobs()

    print("BLOCKED JOB ISOLATION: PASSED")

print("=" * 60)
print("TOTAL TESTS: 4")
print("FAILED: 0")
print("TOONFORGE LAUNCH SAFETY SUCCESS")
