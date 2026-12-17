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
    arrange_line
)

from multi_character_personality_engine import (
    animate_multi_character,
    snapshot_actor,
    verify_snapshot
)

from multi_character_audio_engine import (
    validate_shared_timeline,
    attach_shared_audio,
    verify_shared_playback,
    get_audio_strips
)

from adaptive_collision_engine import (
    arrange_animation_safe,
    verify_animation_spacing
)

from dialogue_sync_engine import load_audio_data

started = time.perf_counter()

bpy.ops.wm.read_factory_settings(
    use_empty=True
)

scene = bpy.context.scene

manifest, timeline, cues, audio_path = (
    load_audio_data("multi_test")
)

actors = []

for actor_id in ("A", "B", "C"):

    actor = load_character(
        scene,
        actor_id,
        "gamer_01"
    )

    build_actor_controllers(
        scene,
        actor
    )

    actors.append(actor)

arrange_line(actors, gap=1.0)

validate_shared_timeline(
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

arrange_animation_safe(
    scene,
    actors,
    safety_gap=0.25
)

collision = verify_animation_spacing(
    scene,
    actors
)

attach_shared_audio(
    scene,
    manifest,
    audio_path
)

playback = verify_shared_playback(
    scene,
    actors,
    manifest,
    timeline,
    cues
)

objects = [
    obj
    for actor in actors
    for obj in actor["collection"].objects
]

controllers = [
    controller
    for actor in actors
    for controller in actor["controllers"]
]

assert len(objects) == 204

assert len(controllers) == 42

assert len({
    obj.name for obj in objects
}) == 204

assert len({
    obj.as_pointer() for obj in objects
}) == 204

assert animation["failed"] == 0

assert collision["collision_frames"] == 0

assert collision["minimum_horizontal_gap"] >= 0.2499

assert len(get_audio_strips(scene)) == 1

scene.frame_set(1)

bpy.context.view_layer.update()

isolation_checks = 0
movement_tests = 0

for target in actors:

    others = [
        actor for actor in actors
        if actor is not target
    ]

    snapshots = [
        (actor, snapshot_actor(actor))
        for actor in others
    ]

    original = snapshot_actor(target)

    root = target["rig"]["root"]

    previous = root.location.copy()

    try:

        root.location.x += 0.5

        bpy.context.view_layer.update()

        moved = snapshot_actor(target)

        assert any(
            abs(a - b) > 0.0001
            for name in original
            for a, b in zip(
                original[name],
                moved[name]
            )
        )

        for actor, expected in snapshots:

            isolation_checks += verify_snapshot(
                actor,
                expected
            )

        movement_tests += 1

    finally:

        root.location = previous

        bpy.context.view_layer.update()

    verify_snapshot(target, original)

    print(
        "DUPLICATE ACTOR ISOLATION PASSED:",
        target["actor_id"]
    )

results = {
    "unique_templates": 1,
    "actors": len(actors),
    "geometry_objects": sum(
        len(actor["objects"])
        for actor in actors
    ),
    "controllers": len(controllers),
    "unique_objects": len(objects),
    "frames": manifest["total_frames"],
    "actor_frames": animation["actor_frames"],
    "animation_isolation_checks":
        animation["isolation_checks"],
    "additional_isolation_checks":
        isolation_checks,
    "movement_tests": movement_tests,
    "playback_checks":
        animation["playback_checks"],
    "speaking_checks":
        playback["speaking_checks"],
    "silence_checks":
        playback["silence_checks"],
    "collision_frames":
        collision["collision_frames"],
    "minimum_safe_gap":
        collision["minimum_horizontal_gap"],
    "maximum_sync_error":
        playback["maximum_sync_error"],
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started,
        3
    )
}

output = ROOT / "outputs/multi_character"

output.mkdir(parents=True, exist_ok=True)

report = output / "duplicate_character_report.json"

report.write_text(
    json.dumps(results, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("DUPLICATE CHARACTER ANIMATION SUMMARY")
print("=" * 60)

for key, value in results.items():
    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE DUPLICATE CHARACTER SUCCESS")
