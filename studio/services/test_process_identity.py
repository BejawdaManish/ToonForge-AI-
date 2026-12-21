import sys
import tempfile
import time
import psutil

from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "studio"))

from services.production_executor import ProductionManager
from services.job_metadata import load_job_metadata
from services.process_detector import inspect_process

with tempfile.TemporaryDirectory() as directory:

    manager = ProductionManager(job_root=directory)

    job = manager.launch(
        [
            sys.executable,
            "-c",
            "import time; time.sleep(5)"
        ],
        "identity_test"
    )

    try:

        deadline = time.monotonic() + 3

        while time.monotonic() < deadline:

            metadata = load_job_metadata(job.folder)

            if metadata.get("process_created_at"):

                break

            time.sleep(0.1)

        pid = metadata["process_id"]

        created_at = metadata["process_created_at"]

        assert isinstance(pid, int)

        print("PROCESS ID PERSISTENCE: PASSED")

        assert isinstance(created_at, float)

        print("CREATION TIMESTAMP PERSISTENCE: PASSED")

        result = inspect_process(pid, created_at)

        assert result["status"] == "running"

        print("PROCESS IDENTITY MATCH: PASSED")

    finally:

        job.wait(timeout=15)

    metadata = load_job_metadata(job.folder)

    assert metadata["status"] == "completed"

    print("FINAL STATUS PERSISTENCE: PASSED")

    assert metadata["process_created_at"] == created_at

    print("IDENTITY PRESERVATION: PASSED")

print("=" * 60)
print("TOTAL TESTS: 5")
print("FAILED: 0")
print("TOONFORGE PROCESS IDENTITY SUCCESS")
