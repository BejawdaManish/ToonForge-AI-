import bpy
import sys
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from multi_character_loader import load_character

from multi_character_controller_engine import (
    build_actor_controllers
)

from multi_character_positioning_engine import (
    arrange_line,
    detect_overlaps
)

from multi_character_personality_engine import (
    animate_multi_character
)

from dialogue_sync_engine import load_audio_data

OUTPUT = ROOT / "outputs/multi_character"

started = time.perf_counter()

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

manifest, timeline, cues, audio_path = (
    load_audio_data("test")
)

specifications = [
    ("A", "gamer_01"),
    ("B", "doctor_01")
]

actors = []

for actor_id, character_id in specifications:

    actor = load_character(
        scene,
        actor_id,
        character_id
    )

    build_actor_controllers(scene, actor)

    actors.append(actor)

layout = arrange_line(
    actors,
    gap=1.0
)

assert not detect_overlaps(actors)

assert len(scene.objects) == 148

results = animate_multi_character(
    scene,
    actors,
    manifest,
    timeline,
    cues
)

total = manifest["total_frames"]

assert results["actors"] == 2
assert results["actor_frames"] == total * 2
assert results["mouth_checks"] == total * 2
assert results["root_checks"] == total * 2
assert results["failed"] == 0

for actor in actors:

    actor_id = actor["actor_id"]

    stats = results["actor_statistics"][actor_id]

    assert stats["head_keyframes"] == total

    assert stats["gesture_keyframes"] == total * 6

    assert stats["facial_frames"] == total

    assert stats["speaker_frames"] > 0

    assert stats["listener_frames"] > 0

    assert (
        stats["speaker_frames"]
        + stats["listener_frames"]
        + stats["idle_frames"]
    ) == total

    print(
        "PERSONALITY VERIFIED:",
        actor_id,
        actor["profile"].type
    )

# Compare gesture movement during shared idle frames.

gesture_difference_checks = 0
maximum_gesture_difference = 0.0

for frame in range(1, total + 1):

    scene.frame_set(frame)

    t = (frame - 1) / manifest["fps"]

    speaking = any(
        line["start"] <= t < line["end"]
        for line in timeline
    )

    if speaking:
        continue

    for side in ("Left", "Right"):

        a = actors[0]["rig"]["arms"][side]

        b = actors[1]["rig"]["arms"][side]

        difference = max(
            abs(x - y)
            for x, y in zip(
                a.rotation_euler,
                b.rotation_euler
            )
        )

        maximum_gesture_difference = max(
            maximum_gesture_difference,
            difference
        )

        gesture_difference_checks += 1

assert gesture_difference_checks > 0

assert maximum_gesture_difference > 0.0001

scene.frame_set(1)

results["geometry_objects"] = sum(
    len(actor["objects"])
    for actor in actors
)

results["controllers"] = sum(
    len(actor["controllers"])
    for actor in actors
)

results["gesture_difference_checks"] = (
    gesture_difference_checks
)

results["maximum_gesture_difference"] = (
    maximum_gesture_difference
)

results["execution_time"] = round(
    time.perf_counter() - started,
    3
)

results["layout"] = layout

OUTPUT.mkdir(parents=True, exist_ok=True)

report = OUTPUT / "personality_report.json"

report.write_text(
    json.dumps(results, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("MULTI CHARACTER PERSONALITY SUMMARY")
print("=" * 60)

for key, value in results.items():

    if key not in ("actor_statistics", "layout"):

        print(key.upper(), ":", value)

for actor_id, stats in results["actor_statistics"].items():

    print("\nACTOR:", actor_id)

    for key, value in stats.items():

        print(key.upper(), ":", value)

print("\nREPORT:", report)

print("TOONFORGE MULTI CHARACTER PERSONALITY SUCCESS")
