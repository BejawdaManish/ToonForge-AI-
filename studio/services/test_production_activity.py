import sys
import psutil

from pathlib import Path
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path.cwd() / "studio"))

from services.production_activity import (
    scan_production_activity
)


def fake_process(pid, name, command):

    process = Mock()

    process.pid = pid

    process.info = {
        "pid": pid,
        "name": name,
        "cmdline": command
    }

    return process


def scan(processes):

    with patch(
        "services.production_activity.psutil.process_iter",
        return_value=processes
    ):

        return scan_production_activity()


print("=" * 60)
print("TOONFORGE PRODUCTION ACTIVITY TEST")
print("=" * 60)

assert scan([])["clear"]

print("NO ACTIVE PRODUCTION: PASSED")

for name, command in (
    (
        "python.exe",
        ["python", "production_main.py"]
    ),
    (
        "python.exe",
        ["python", "production_audio_engine.py"]
    ),
    (
        "blender.exe",
        ["blender", "-b", "scene.blend"]
    ),
    (
        "ffmpeg.exe",
        ["ffmpeg", "-i", "video.mp4"]
    ),
    (
        "rhubarb.exe",
        ["rhubarb", "audio.wav"]
    )
):

    result = scan([
        fake_process(100, name, command)
    ])

    assert not result["clear"]
    assert result["active_count"] == 1

    print(name.upper(), "DETECTION: PASSED")

result = scan([
    fake_process(
        200,
        "notepad.exe",
        ["notepad.exe"]
    )
])

assert result["clear"]

print("UNRELATED PROCESS FILTER: PASSED")

result = scan([
    fake_process(
        300,
        "python.exe",
        None
    )
])

assert not result["clear"]
assert result["inaccessible_processes"] == [300]

print("UNKNOWN PROCESS PROTECTION: PASSED")

result = scan([
    fake_process(
        400,
        "blender.exe",
        ["blender"]
    ),
    fake_process(
        401,
        "ffmpeg.exe",
        ["ffmpeg"]
    )
])

assert result["active_count"] == 2

print("MULTIPLE PROCESS DETECTION: PASSED")

print("=" * 60)
print("TOTAL TESTS: 9")
print("FAILED: 0")
print("TOONFORGE PRODUCTION ACTIVITY SUCCESS")
