import bpy
import sys
import json
import time
import runpy

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from adaptive_collision_engine import (
    arrange_animation_safe,
    verify_animation_spacing
)

from multi_character_audio_engine import (
    verify_shared_playback
)

started = time.perf_counter()

context = runpy.run_path(
    str(ROOT / "engine/test_three_character_audio.py")
)

scene = context["scene"]
actors = context["actors"]
manifest = context["manifest"]
timeline = context["timeline"]
cues = context["cues"]

before = verify_animation_spacing(
    scene,
    actors
)

print("BEFORE CORRECTION:", before["collision_frames"])

assert before["collision_frames"] > 0

layout = arrange_animation_safe(
    scene,
    actors,
    safety_gap=0.25
)

after = verify_animation_spacing(
    scene,
    actors
)

playback = verify_shared_playback(
    scene,
    actors,
    manifest,
    timeline,
    cues
)

results = {
    "actors": len(actors),
    "frames": manifest["total_frames"],
    "before_collision_frames":
        before["collision_frames"],
    "after_collision_frames":
        after["collision_frames"],
    "before_minimum_gap":
        before["minimum_horizontal_gap"],
    "after_minimum_gap":
        after["minimum_horizontal_gap"],
    "collision_pair_checks":
        after["pair_checks"],
    "maximum_sync_error":
        playback["maximum_sync_error"],
    "layout": layout,
    "failed": int(
        after["collision_frames"] != 0
        or after["minimum_horizontal_gap"] < 0.2499
    ),
    "execution_time": round(
        time.perf_counter() - started,
        3
    )
}

output = ROOT / "outputs/multi_character"

output.mkdir(parents=True, exist_ok=True)

report = output / "adaptive_collision_report.json"

report.write_text(
    json.dumps(results, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("ADAPTIVE COLLISION CORRECTION SUMMARY")
print("=" * 60)

for key, value in results.items():
    print(key.upper(), ":", value)

print("REPORT:", report)

assert results["failed"] == 0

print("TOONFORGE ADAPTIVE COLLISION SUCCESS")
