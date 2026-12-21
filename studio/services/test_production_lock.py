import sys
import tempfile
import subprocess

from pathlib import Path

STUDIO = Path.cwd() / "studio"

sys.path.insert(0, str(STUDIO))

from services.production_lock import ProductionLock

print("=" * 60)
print("TOONFORGE CROSS PROCESS LOCK TEST")
print("=" * 60)


def run_child(path, crash=False):

    code = """
import sys
import os

sys.path.insert(0, sys.argv[1])

from services.production_lock import ProductionLock

lock = ProductionLock(sys.argv[2])

try:

    lock.acquire()

except RuntimeError:

    sys.exit(7)

if sys.argv[3] == "True":

    os._exit(0)

lock.release()
"""

    return subprocess.run(
        [
            sys.executable,
            "-c",
            code,
            str(STUDIO),
            str(path),
            str(crash)
        ],
        capture_output=True,
        text=True,
        timeout=15
    )


with tempfile.TemporaryDirectory() as directory:

    path = Path(directory) / "production.lock"

    lock = ProductionLock(path)

    lock.acquire()

    assert lock.handle is not None

    print("LOCK ACQUISITION: PASSED")

    try:

        lock.acquire()

    except RuntimeError:

        print("DUPLICATE ACQUISITION PROTECTION: PASSED")

    else:

        raise AssertionError("Duplicate acquisition allowed")

    result = run_child(path)

    assert result.returncode == 7, result.stderr

    print("CROSS PROCESS PROTECTION: PASSED")

    lock.release()

    assert lock.handle is None

    print("LOCK RELEASE: PASSED")

    result = run_child(path)

    assert result.returncode == 0, result.stderr

    print("CROSS PROCESS REACQUISITION: PASSED")

    with ProductionLock(path):

        result = run_child(path)

        assert result.returncode == 7

    print("CONTEXT MANAGER PROTECTION: PASSED")

    result = run_child(path, crash=True)

    assert result.returncode == 0, result.stderr

    with ProductionLock(path):

        pass

    print("PROCESS EXIT LOCK RELEASE: PASSED")

    try:

        with ProductionLock(path):

            raise ValueError("Simulated exception")

    except ValueError:

        pass

    with ProductionLock(path):

        pass

    print("EXCEPTION LOCK RELEASE: PASSED")

    lock.release()

    print("REPEATED RELEASE SAFETY: PASSED")

print("=" * 60)
print("TOTAL TESTS: 9")
print("FAILED: 0")
print("TOONFORGE CROSS PROCESS LOCK SUCCESS")
