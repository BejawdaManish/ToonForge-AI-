import bpy
import sys
import hashlib

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from production_config import ProductionConfig
from production_camera_engine import setup_episode_camera
from camera_report_validator import validate_camera_report

config = ProductionConfig(
    episode_id="005",
    language="hi",
    voice_backend="indic-parler"
)

source = config.animation / "conversation.blend"

original_hash = hashlib.sha256(
    source.read_bytes()
).hexdigest()

bpy.ops.wm.open_mainfile(filepath=str(source))

scene = bpy.context.scene

report = setup_episode_camera(scene, config)

summary = report["summary"]

assert report["camera_version"] == "V4"
assert summary["cameras"] == 7
assert summary["total_shots"] == 10
assert summary["dynamic_shots"] == 2
assert summary["static_shots"] == 8
assert summary["total_markers"] == 10
assert summary["frame_checks"] == 583
assert summary["failed"] == 0

assert validate_camera_report(report)

assert hashlib.sha256(
    source.read_bytes()
).hexdigest() == original_hash

print("=" * 60)
print("CAMERA VERSION:", report["camera_version"])

for key, value in summary.items():
    print(key.upper(), ":", value)

print("SOURCE BLEND PRESERVED: YES")
print("PRODUCTION EPISODE FILES MODIFIED: 0")
print("TOONFORGE PRODUCTION CAMERA V4 SUCCESS")
