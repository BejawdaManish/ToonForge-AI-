import bpy
import sys
import json
import time
import traceback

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
    animate_multi_character
)

from multi_character_audio_engine import (
    validate_shared_timeline,
    attach_shared_audio,
    verify_shared_playback
)

from adaptive_collision_engine import (
    arrange_animation_safe,
    verify_animation_spacing
)

from dialogue_sync_engine import load_audio_data

started = time.perf_counter()

SCENARIOS = [
    ("athlete_tall_student",
     ["athlete_01", "tall_student_01"], 0.1),

    ("teacher_doctor",
     ["teacher_01", "doctor_01"], 0.2),

    ("triple_gamer",
     ["gamer_01", "gamer_01", "gamer_01"], 0.1),

    ("mixed_proportions",
     ["athlete_01", "student_01", "traveller_01"], 0.2),

    ("professional_characters",
     ["businessman_01", "scientist_01", "developer_01"], 0.3)
]

SAFETY_GAP = 0.25
TOLERANCE = 0.0001

results = []
failures = []


def capture_local_animation(scene, actors):

    snapshots = {}

    for frame in range(
        scene.frame_start,
        scene.frame_end + 1
    ):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        for actor in actors:

            root = actor["rig"]["root"]

            for controller in actor["controllers"]:

                if controller == root:
                    continue

                snapshots[(frame, controller.name)] = (
                    tuple(controller.location)
                    + tuple(controller.rotation_euler)
                    + tuple(controller.scale)
                )

    scene.frame_set(scene.frame_start)

    return snapshots


for name, templates, initial_gap in SCENARIOS:

    print("\n" + "=" * 60)
    print("COLLISION STRESS TEST:", name)
    print("=" * 60)

    try:

        bpy.ops.wm.read_factory_settings(
            use_empty=True
        )

        scene = bpy.context.scene

        fixture = (
            "test"
            if len(templates) == 2
            else "multi_test"
        )

        manifest, timeline, cues, audio_path = (
            load_audio_data(fixture)
        )

        actors = []

        for actor_id, character_id in zip(
            ("A", "B", "C"),
            templates
        ):

            actor = load_character(
                scene,
                actor_id,
                character_id
            )

            build_actor_controllers(scene, actor)

            actors.append(actor)

        arrange_line(actors, gap=initial_gap)

        validate_shared_timeline(
            actors, manifest,
            timeline, cues, audio_path
        )

        animation = animate_multi_character(
            scene, actors,
            manifest, timeline, cues
        )

        assert animation["failed"] == 0

        before = verify_animation_spacing(
            scene, actors
        )

        original_animation = (
            capture_local_animation(scene, actors)
        )

        original_root_yz = {
            actor["actor_id"]:
                tuple(actor["rig"]["root"].location)[1:]
            for actor in actors
        }

        layout = arrange_animation_safe(
            scene,
            actors,
            safety_gap=SAFETY_GAP
        )

        after = verify_animation_spacing(
            scene, actors
        )

        assert after["collision_frames"] == 0

        assert (
            after["minimum_horizontal_gap"]
            >= SAFETY_GAP - TOLERANCE
        )

        corrected_positions = {
            actor["actor_id"]:
                actor["rig"]["root"].location.copy()
            for actor in actors
        }

        # Repeat correction to verify stable positioning.

        arrange_animation_safe(
            scene,
            actors,
            safety_gap=SAFETY_GAP
        )

        root_checks = 0

        for actor in actors:

            actor_id = actor["actor_id"]

            root = actor["rig"]["root"]

            assert (
                root.location
                - corrected_positions[actor_id]
            ).length < TOLERANCE

            assert all(
                abs(a - b) < TOLERANCE
                for a, b in zip(
                    tuple(root.location)[1:],
                    original_root_yz[actor_id]
                )
            )

        for frame in range(
            scene.frame_start,
            scene.frame_end + 1
        ):

            scene.frame_set(frame)
            bpy.context.view_layer.update()

            for actor in actors:

                root = actor["rig"]["root"]

                assert (
                    root.location
                    - corrected_positions[
                        actor["actor_id"]
                    ]
                ).length < TOLERANCE

                root_checks += 1

        final_spacing = verify_animation_spacing(
            scene, actors
        )

        assert final_spacing["collision_frames"] == 0

        assert (
            final_spacing["minimum_horizontal_gap"]
            >= SAFETY_GAP - TOLERANCE
        )

        corrected_animation = (
            capture_local_animation(scene, actors)
        )

        assert (
            original_animation.keys()
            == corrected_animation.keys()
        )

        maximum_animation_error = 0.0

        for key, original in original_animation.items():

            corrected = corrected_animation[key]

            error = max(
                abs(a - b)
                for a, b in zip(
                    original,
                    corrected
                )
            )

            maximum_animation_error = max(
                maximum_animation_error,
                error
            )

            assert error < TOLERANCE

        attach_shared_audio(
            scene, manifest, audio_path
        )

        playback = verify_shared_playback(
            scene, actors,
            manifest, timeline, cues
        )

        assert (
            playback["maximum_sync_error"]
            < TOLERANCE
        )

        result = {
            "scenario": name,
            "actors": len(actors),
            "frames": manifest["total_frames"],
            "actor_frames": animation["actor_frames"],
            "initial_gap": initial_gap,
            "before_collision_frames":
                before["collision_frames"],
            "after_collision_frames":
                final_spacing["collision_frames"],
            "before_minimum_gap":
                before["minimum_horizontal_gap"],
            "after_minimum_gap":
                final_spacing["minimum_horizontal_gap"],
            "collision_pair_checks":
                final_spacing["pair_checks"],
            "animation_preservation_checks":
                len(original_animation),
            "root_checks": root_checks,
            "maximum_animation_error":
                maximum_animation_error,
            "maximum_sync_error":
                playback["maximum_sync_error"],
            "repeated_correction": "PASSED",
            "status": "PASSED"
        }

        results.append(result)

        print("\nSCENARIO RESULTS")

        for key, value in result.items():
            print(key.upper(), ":", value)

    except Exception as error:

        failures.append({
            "scenario": name,
            "error": str(error),
            "traceback": traceback.format_exc()
        })

        traceback.print_exc()


summary = {
    "total_scenarios": len(SCENARIOS),
    "passed": len(results),
    "failed": len(failures),
    "actor_instances": sum(
        r["actors"] for r in results
    ),
    "actor_frames": sum(
        r["actor_frames"] for r in results
    ),
    "before_collision_frames": sum(
        r["before_collision_frames"] for r in results
    ),
    "after_collision_frames": sum(
        r["after_collision_frames"] for r in results
    ),
    "collision_pair_checks": sum(
        r["collision_pair_checks"] for r in results
    ),
    "animation_preservation_checks": sum(
        r["animation_preservation_checks"]
        for r in results
    ),
    "root_checks": sum(
        r["root_checks"] for r in results
    ),
    "minimum_safe_gap": min(
        (r["after_minimum_gap"] for r in results),
        default=None
    ),
    "maximum_animation_error": max(
        (r["maximum_animation_error"] for r in results),
        default=None
    ),
    "maximum_sync_error": max(
        (r["maximum_sync_error"] for r in results),
        default=None
    ),
    "execution_time": round(
        time.perf_counter() - started, 3
    ),
    "results": results,
    "failures": failures
}

output = ROOT / "outputs/multi_character"

output.mkdir(parents=True, exist_ok=True)

report = output / "collision_stress_report.json"

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("ADAPTIVE COLLISION STRESS TEST SUMMARY")
print("=" * 60)

for key, value in summary.items():

    if key not in ("results", "failures"):
        print(key.upper(), ":", value)

for failure in failures:
    print("FAILED SCENARIO:", failure["scenario"])
    print("ERROR:", failure["error"])

print("REPORT:", report)

assert summary["failed"] == 0
assert summary["passed"] == 5
assert summary["after_collision_frames"] == 0
assert summary["before_collision_frames"] > 0

print("TOONFORGE COLLISION STRESS TEST SUCCESS")
