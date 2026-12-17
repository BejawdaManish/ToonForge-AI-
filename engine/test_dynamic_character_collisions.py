import bpy
import sys
import json
import time
import runpy

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from multi_character_positioning_engine import (
    actor_bounds,
    detect_overlaps
)

started = time.perf_counter()

context = runpy.run_path(
    str(ROOT / "engine/test_three_character_audio.py")
)

scene = context["scene"]
actors = context["actors"]
manifest = context["manifest"]

total = manifest["total_frames"]

TOLERANCE = 0.0001

collision_frames = []
pair_checks = 0
root_checks = 0
minimum_gap = float("inf")

scene.frame_set(1)

bpy.context.view_layer.update()

roots = {
    actor["actor_id"]:
        actor["rig"]["root"].matrix_world.copy()
    for actor in actors
}

print("\nSTARTING DYNAMIC COLLISION TEST")

for frame in range(1, total + 1):

    scene.frame_set(frame)

    bpy.context.view_layer.update()

    overlaps = detect_overlaps(actors)

    if overlaps:
        collision_frames.append({
            "frame": frame,
            "pairs": overlaps
        })

    bounds = [
        actor_bounds(actor)
        for actor in actors
    ]

    for i in range(len(actors)):

        for j in range(i + 1, len(actors)):

            pair_checks += 1

            gap = (
                bounds[j]["minimum"].x
                - bounds[i]["maximum"].x
            )

            minimum_gap = min(minimum_gap, gap)

    for actor in actors:

        actor_id = actor["actor_id"]

        current = actor["rig"]["root"].matrix_world

        original = roots[actor_id]

        error = max(
            abs(current[r][c] - original[r][c])
            for r in range(4)
            for c in range(4)
        )

        assert error < TOLERANCE, (
            f"Unexpected root movement: "
            f"{actor_id}, frame={frame}"
        )

        root_checks += 1

    if frame % 50 == 0:
        print("FRAMES VERIFIED:", frame)

scene.frame_set(1)

root_a = actors[0]["rig"]["root"]
root_b = actors[1]["rig"]["root"]

original_position = root_b.location.copy()

try:

    root_b.location = root_a.location.copy()

    bpy.context.view_layer.update()

    forced_overlaps = detect_overlaps(actors)

    assert ("A", "B") in forced_overlaps

    print("FORCED COLLISION DETECTION: PASSED")

finally:

    root_b.location = original_position

    bpy.context.view_layer.update()

assert not detect_overlaps(actors)

print("POSITION RESTORATION: PASSED")

results = {
    "actors": len(actors),
    "frames": total,
    "actor_frames": total * len(actors),
    "collision_pair_checks": pair_checks,
    "root_checks": root_checks,
    "collision_frames": len(collision_frames),
    "minimum_horizontal_gap": minimum_gap,
    "forced_collision_detection": "PASSED",
    "position_restoration": "PASSED",
    "collision_details": collision_frames,
    "failed": int(bool(collision_frames)),
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

output = ROOT / "outputs/multi_character"

output.mkdir(parents=True, exist_ok=True)

report = output / "dynamic_collision_report.json"

report.write_text(
    json.dumps(results, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("DYNAMIC COLLISION SUMMARY")
print("=" * 60)

for key, value in results.items():

    if key != "collision_details":
        print(key.upper(), ":", value)

print("REPORT:", report)

if collision_frames:

    print("FIRST COLLISIONS:", collision_frames[:5])

    raise RuntimeError(
        "Dynamic character overlaps detected"
    )

print("TOONFORGE DYNAMIC COLLISION SUCCESS")
