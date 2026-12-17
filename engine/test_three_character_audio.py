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

from multi_character_audio_engine import (
    validate_shared_timeline,
    attach_shared_audio,
    verify_shared_playback,
    get_audio_strips
)

from dialogue_sync_engine import load_audio_data

started = time.perf_counter()

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

manifest, timeline, cues, audio_path = (
    load_audio_data("multi_test")
)

specifications = [
    ("A", "gamer_01"),
    ("B", "doctor_01"),
    ("C", "student_01")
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

assert len(scene.objects) == 214

validation = validate_shared_timeline(
    actors,
    manifest,
    timeline,
    cues,
    audio_path
)

animation = animate_multi_character(
    scene,
    actors,
    manifest,
    timeline,
    cues
)

attachment_tests = 0

for attempt in range(3):

    sound = attach_shared_audio(
        scene,
        manifest,
        audio_path
    )

    assert len(get_audio_strips(scene)) == 1

    attachment_tests += 1

playback = verify_shared_playback(
    scene,
    actors,
    manifest,
    timeline,
    cues
)

total = manifest["total_frames"]
fps = manifest["fps"]

assert len(actors) == 3

assert manifest["total_lines"] == 4

assert animation["actor_frames"] == total * 3

assert animation["failed"] == 0

assert (
    playback["speaking_checks"]
    + playback["silence_checks"]
) == total * 3

# Verify speaker frame counts independently.

speaker_counts = {
    "A": 0,
    "B": 0,
    "C": 0
}

for frame in range(1, total + 1):

    t = (frame - 1) / fps

    active = [
        line["speaker"]
        for line in timeline
        if line["start"] <= t < line["end"]
    ]

    assert len(active) <= 1

    if active:

        speaker_counts[active[0]] += 1

for actor in actors:

    actor_id = actor["actor_id"]

    stats = animation["actor_statistics"][actor_id]

    assert stats["speaker_frames"] == (
        speaker_counts[actor_id]
    )

    assert stats["speaker_frames"] > 0

    assert stats["listener_frames"] > 0

    assert stats["head_keyframes"] == total

    assert stats["gesture_keyframes"] == total * 6

    assert stats["facial_frames"] == total

    assert (
        stats["speaker_frames"]
        + stats["listener_frames"]
        + stats["idle_frames"]
    ) == total

    print(
        "ACTOR VERIFIED:",
        actor_id,
        actor["profile"].type
    )

assert sum(speaker_counts.values()) == (
    playback["speaking_checks"]
)

assert playback["gap_frames"] == (
    total - sum(speaker_counts.values())
)

# Verify repeated speaker support.

assert [
    line["speaker"]
    for line in timeline
] == ["A", "B", "C", "A"]

assert playback["transition_checks"] == 8

results = {
    **validation,
    **playback,
    "actors": len(actors),
    "actor_frames": total * len(actors),
    "geometry_objects": sum(
        len(actor["objects"])
        for actor in actors
    ),
    "controllers": sum(
        len(actor["controllers"])
        for actor in actors
    ),
    "audio_tracks": len(get_audio_strips(scene)),
    "audio_strip_frames": sound.frame_final_duration,
    "attachment_tests": attachment_tests,
    "speaker_counts": speaker_counts,
    "repeated_speaker_test": "PASSED",
    "isolation_checks": animation["isolation_checks"],
    "playback_checks": animation["playback_checks"],
    "actor_statistics": animation["actor_statistics"],
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started,
        3
    )
}

output = ROOT / "outputs/multi_character"

output.mkdir(parents=True, exist_ok=True)

report = output / "three_character_audio_report.json"

report.write_text(
    json.dumps(results, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("THREE CHARACTER AUDIO SYNC SUMMARY")
print("=" * 60)

for key, value in results.items():

    if key != "actor_statistics":

        print(key.upper(), ":", value)

for actor_id, stats in results["actor_statistics"].items():

    print("\nACTOR:", actor_id)

    for key, value in stats.items():

        print(key.upper(), ":", value)

print("\nREPORT:", report)

print("TOONFORGE THREE CHARACTER AUDIO SYNC SUCCESS")
