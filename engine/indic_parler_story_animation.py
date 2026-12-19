
import bpy
import sys
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from dialogue_sync_engine import load_audio_data
from production_animation_engine import (
    build_production_animation
)

started = time.perf_counter()

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

manifest, timeline, cues, audio_path = (
    load_audio_data("story_hi_parler")
)

characters = [
    ("A", "teacher_01"),
    ("B", "student_01")
]

actors, report = build_production_animation(
    scene,
    characters,
    manifest,
    timeline,
    cues,
    audio_path
)

output = ROOT / "outputs/production"
output.mkdir(parents=True, exist_ok=True)

report["summary"]["execution_time"] = round(
    time.perf_counter() - started, 3
)

report_path = output / "indic_parler_story_animation_report.json"
report_path.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

blend_path = output / "indic_parler_story_conversation.blend"

bpy.ops.wm.save_as_mainfile(
    filepath=str(blend_path)
)

print("=" * 60)
print("PRODUCTION ANIMATION INTEGRATION SUMMARY")
print("=" * 60)

for key, value in report["summary"].items():
    print(key.upper(), ":", value)

print("REPORT:", report_path)
print("BLEND:", blend_path)
print("TOONFORGE PRODUCTION INTEGRATION SUCCESS")
