import bpy
import sys
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from regression_fixture_expectations import expected_playback_counts

from multi_character_loader import load_character

from multi_character_controller_engine import (
    build_actor_controllers
)

from multi_character_positioning_engine import (
    arrange_line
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

OUTPUT = ROOT / "outputs/multi_character"

started = time.perf_counter()

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

manifest, timeline, cues, audio_path = (
    load_audio_data("test")
)

actors = []

for actor_id, character_id in [
    ("A", "gamer_01"),
    ("B", "doctor_01")
]:

    actor = load_character(
        scene,
        actor_id,
        character_id
    )

    build_actor_controllers(scene, actor)

    actors.append(actor)

arrange_line(actors, gap=1.0)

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

# Repeated attachment must not duplicate audio.

attachment_tests = 0

for attempt in range(3):

    sound = attach_shared_audio(
        scene,
        manifest,
        audio_path
    )

    assert len(get_audio_strips(scene)) == 1

    attachment_tests += 1

    print(
        "ATTACHMENT PASSED:",
        attempt + 1
    )

playback = verify_shared_playback(
    scene,
    actors,
    manifest,
    timeline,
    cues
)

assert playback["speaking_checks"] == expected_playback_counts(manifest, timeline, len(actors))["speaking_checks"]

assert playback["silence_checks"] == expected_playback_counts(manifest, timeline, len(actors))["silence_checks"]

assert playback["gap_frames"] == 21

assert playback["transition_checks"] == expected_playback_counts(manifest, timeline, len(actors))["transition_checks"]

assert (
    playback["speaking_checks"]
    + playback["silence_checks"]
) == manifest["total_frames"] * len(actors)

assert animation["failed"] == 0

results = {
    **validation,
    **playback,
    "actors": len(actors),
    "audio_tracks": len(get_audio_strips(scene)),
    "audio_strip_frames": sound.frame_final_duration,
    "attachment_tests": attachment_tests,
    "duplicate_audio_tracks": 0,
    "animation_isolation_checks":
        animation["isolation_checks"],
    "animation_playback_checks":
        animation["playback_checks"],
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started,
        3
    )
}

OUTPUT.mkdir(parents=True, exist_ok=True)

report = OUTPUT / "audio_sync_report.json"

report.write_text(
    json.dumps(results, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("MULTI CHARACTER AUDIO SYNC SUMMARY")
print("=" * 60)

for key, value in results.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE MULTI CHARACTER AUDIO SYNC SUCCESS")
