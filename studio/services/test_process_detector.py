import os
import sys
import psutil
import subprocess

from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd() / "studio"))

from services.process_detector import inspect_process

print("=" * 60)
print("TOONFORGE PROCESS DETECTION TEST")
print("=" * 60)

pid = os.getpid()

result = inspect_process(pid)

assert result["status"] == "running"
assert not result["safe_to_resume"]

print("ACTIVE PROCESS DETECTION: PASSED")

created_at = psutil.Process(pid).create_time()

result = inspect_process(pid, created_at)

assert result["status"] == "running"

print("PROCESS IDENTITY VERIFICATION: PASSED")

result = inspect_process(pid, created_at - 100)

assert result["status"] == "identity_mismatch"
assert not result["safe_to_resume"]

print("PROCESS ID REUSE PROTECTION: PASSED")

for value in (None, -1, 0, "invalid", True):

    result = inspect_process(value)

    assert result["status"] == "unknown"
    assert not result["safe_to_resume"]

print("INVALID PROCESS ID PROTECTION: PASSED")

child = subprocess.Popen([
    sys.executable,
    "-c",
    "import time; time.sleep(30)"
])

try:

    child_created_at = psutil.Process(
        child.pid
    ).create_time()

    result = inspect_process(
        child.pid,
        child_created_at
    )

    assert result["status"] == "running"

    print("CHILD PROCESS DETECTION: PASSED")

finally:

    child.terminate()
    child.wait(timeout=10)

result = inspect_process(
    child.pid,
    child_created_at
)

assert result["status"] in (
    "stopped",
    "identity_mismatch"
)

assert not result["safe_to_resume"]

print("STOPPED PROCESS DETECTION: PASSED")

with patch(
    "services.process_detector.psutil.Process",
    side_effect=psutil.AccessDenied(pid)
):

    result = inspect_process(pid)

    assert result["status"] == "unknown"
    assert not result["safe_to_resume"]

print("ACCESS DENIED PROTECTION: PASSED")

with patch(
    "services.process_detector.psutil.Process",
    side_effect=psutil.NoSuchProcess(pid)
):

    result = inspect_process(pid)

    assert result["status"] == "stopped"

print("MISSING PROCESS DETECTION: PASSED")

print("=" * 60)
print("TOTAL TESTS: 8")
print("FAILED: 0")
print("TOONFORGE PROCESS DETECTION SUCCESS")
