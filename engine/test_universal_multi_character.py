import bpy
import sys
import json
import time
import traceback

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

from adaptive_collision_engine import (
    arrange_animation_safe,
    verify_animation_spacing
)

from dialogue_sync_engine import load_audio_data

started = time.perf_counter()

templates = sorted(
    path.stem
    for path in (
        ROOT / "assets/characters/templates"
    ).glob("*.blend")
)

assert len(templates) == 11

results = []
failures = []

totals = {
    "actor_instances": 0,
    "actor_frames": 0,
    "geometry_objects": 0,
    "controllers": 0,
    "isolation_checks": 0,
    "playback_checks": 0,
    "speaking_checks": 0,
    "silence_checks": 0,
    "collision_pair_checks": 0,
    "collision_frames": 0
}

minimum_gap = float("inf")
maximum_sync_error = 0.0

for character_id in templates:

    for speaker in ("A", "B"):

        test_name = f"{character_id}_{speaker}"

        print("\n" + "=" * 60)
        print("COMPATIBILITY TEST:", test_name)
        print("=" * 60)

        try:

            bpy.ops.wm.read_factory_settings(
                use_empty=True
            )

            scene = bpy.context.scene

            manifest, timeline, cues, audio_path = (
                load_audio_data("test")
            )

            specifications = [
                (
                    "A",
                    character_id
                    if speaker == "A"
                    else "gamer_01"
                ),
                (
                    "B",
                    character_id
                    if speaker == "B"
                    else "gamer_01"
                )
            ]

            actors = []

            for actor_id, template in specifications:

                actor = load_character(
                    scene,
                    actor_id,
                    template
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

            sound = attach_shared_audio(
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

            controllers = [
                controller
                for actor in actors
                for controller in actor["controllers"]
            ]

            assert len(controllers) == 28

            assert len({
                controller.as_pointer()
                for controller in controllers
            }) == 28

            assert len({
                controller.name
                for controller in controllers
            }) == 28

            assert animation["failed"] == 0

            assert collision["collision_frames"] == 0

            assert (
                collision["minimum_horizontal_gap"]
                >= 0.2499
            )

            assert len(get_audio_strips(scene)) == 1

            assert playback["speaking_checks"] == expected_playback_counts(manifest, timeline, len(actors))["speaking_checks"]

            assert playback["silence_checks"] == expected_playback_counts(manifest, timeline, len(actors))["silence_checks"]

            assert playback["transition_checks"] == expected_playback_counts(manifest, timeline, len(actors))["transition_checks"]

            assert playback["maximum_sync_error"] < 0.0001

            for actor in actors:

                stats = animation[
                    "actor_statistics"
                ][actor["actor_id"]]

                assert stats["head_keyframes"] == manifest["total_frames"]

                assert stats["gesture_keyframes"] == manifest["total_frames"] * 6

                assert stats["facial_frames"] == manifest["total_frames"]

                assert stats["speaker_frames"] > 0

                assert stats["listener_frames"] > 0

            result = {
                "test": test_name,
                "character": character_id,
                "speaker": speaker,
                "status": "PASSED",
                "actor_instances": len(actors),
                "actor_frames":
                    animation["actor_frames"],
                "geometry_objects": sum(
                    len(actor["objects"])
                    for actor in actors
                ),
                "controllers": len(controllers),
                "isolation_checks":
                    animation["isolation_checks"],
                "playback_checks":
                    animation["playback_checks"],
                "speaking_checks":
                    playback["speaking_checks"],
                "silence_checks":
                    playback["silence_checks"],
                "collision_pair_checks":
                    collision["pair_checks"],
                "collision_frames":
                    collision["collision_frames"],
                "minimum_gap":
                    collision["minimum_horizontal_gap"],
                "maximum_sync_error":
                    playback["maximum_sync_error"]
            }

            results.append(result)

            for key in totals:
                totals[key] += result[key]

            minimum_gap = min(
                minimum_gap,
                result["minimum_gap"]
            )

            maximum_sync_error = max(
                maximum_sync_error,
                result["maximum_sync_error"]
            )

            print("COMPATIBILITY PASSED:", test_name)

        except Exception as error:

            failures.append({
                "test": test_name,
                "error": str(error),
                "traceback": traceback.format_exc()
            })

            print("COMPATIBILITY FAILED:", test_name)

            traceback.print_exc()

summary = {
    "character_templates": len(templates),
    "total_tests": len(templates) * 2,
    "passed": len(results),
    "failed": len(failures),
    **totals,
    "minimum_safe_gap":
        minimum_gap if results else None,
    "maximum_sync_error": maximum_sync_error,
    "execution_time": round(
        time.perf_counter() - started,
        3
    ),
    "results": results,
    "failures": failures
}

output = ROOT / "outputs/multi_character"

output.mkdir(parents=True, exist_ok=True)

report = output / "universal_compatibility_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("UNIVERSAL MULTI CHARACTER COMPATIBILITY SUMMARY")
print("=" * 60)

for key, value in summary.items():

    if key not in ("results", "failures"):
        print(key.upper(), ":", value)

print("\nINDIVIDUAL TEST RESULTS")

for result in results:
    print(result["test"], ": PASSED")

for failure in failures:
    print(
        failure["test"],
        ": FAILED",
        failure["error"]
    )

print("\nREPORT:", report)

assert summary["failed"] == 0

assert summary["passed"] == 22

assert summary["actor_frames"] == manifest["total_frames"] * 2 * summary["total_tests"]

assert summary["controllers"] == 616

assert summary["collision_frames"] == 0

print("TOONFORGE UNIVERSAL MULTI CHARACTER SUCCESS")
