import sys
import json
import time
import traceback

from pathlib import Path

import bpy

sys.path.insert(0, "engine")

from multi_character_loader import load_character
from full_body_assembly_engine import assemble_full_body
from body_controller_engine import build_body_controllers
from integrated_walking_turning_engine import IntegratedWalkingTurningEngine


CHARACTERS = [
    "athlete_01",
    "businessman_01",
    "college_student_01",
    "developer_01",
    "doctor_01",
    "gamer_01",
    "scientist_01",
    "student_01",
    "tall_student_01",
    "teacher_01",
    "traveller_01"
]

INSTRUCTIONS = [
    {"mode": "stand", "duration": 1.0},
    {"mode": "walk", "duration": 4.0, "speed_factor": 0.75},
    {"mode": "turn", "duration": 4.0, "angle": 90},
    {"mode": "walk", "duration": 4.0, "speed_factor": 0.75},
    {"mode": "turn", "duration": 4.0, "angle": -45},
    {"mode": "walk", "duration": 4.0, "speed_factor": 0.75},
    {"mode": "stand", "duration": 1.0}
]

for instruction in INSTRUCTIONS:

    if instruction["mode"] in ("walk", "turn"):
        instruction["personality_movement"] = True

started = time.perf_counter()

reports = []
failures = []

for index, character in enumerate(CHARACTERS, 1):

    print("=" * 60)
    print(f"CHARACTER {index}/11: {character}")
    print("=" * 60)

    character_started = time.perf_counter()

    try:

        bpy.ops.wm.read_factory_settings(
            use_empty=True
        )

        scene = bpy.context.scene

        actor = load_character(
            scene,
            "A",
            character
        )

        assemble_full_body(scene, actor)

        build_body_controllers(
            scene,
            actor["rig"],
            actor=actor
        )

        bpy.context.view_layer.update()

        engine = IntegratedWalkingTurningEngine(
            actor,
            INSTRUCTIONS,
            fps=30
        )

        movement_segments = [
            segment
            for segment in engine.coordinator.segments
            if segment["mode"] in ("walk", "turn")
        ]

        assert len(movement_segments) == 5

        assert all(
            segment["personality_movement"]
            for segment in movement_segments
        )

        report = engine.animate(scene)

        report["personality_segments"] = len(
            movement_segments
        )

        assert report["failed"] == 0
        assert report["frames"] == 661
        assert report["segments"] == 7
        assert report["boundary_checks"] == 6

        assert abs(
            report["final_heading"] - 45.0
        ) <= 0.001

        assert report["maximum_target_error"] <= 0.0001
        assert report["maximum_penetration"] <= 0.0001
        assert report["maximum_boundary_error"] <= 0.0001
        assert report["maximum_heading_error"] <= 0.001
        assert report["maximum_playback_error"] <= 0.0001

        assert report["walking_distance"] > 0

        report["execution_time"] = (
            time.perf_counter() - character_started
        )

        reports.append(report)

        print("CHARACTER:", character)
        print("FRAMES:", report["frames"])
        print("DISTANCE:", report["walking_distance"])
        print("FINAL HEADING:", report["final_heading"])
        print("BOUNDARY ERROR:", report["maximum_boundary_error"])
        print("RESULT: PASSED")

    except Exception as exc:

        failures.append({
            "character": character,
            "error": str(exc),
            "traceback": traceback.format_exc()
        })

        print("CHARACTER:", character)
        print("RESULT: FAILED")
        traceback.print_exc()


summary = {
    "total_characters": len(CHARACTERS),
    "passed": len(reports),
    "failed": len(failures),
    "total_frames": sum(
        r["frames"] for r in reports
    ),
    "total_keyframe_insertions": sum(
        r["keyframe_insertions"] for r in reports
    ),
    "total_boundary_checks": sum(
        r["boundary_checks"] for r in reports
    ),
    "execution_time": time.perf_counter() - started
}

for metric in (
    "maximum_target_error",
    "maximum_penetration",
    "maximum_boundary_error",
    "maximum_heading_error",
    "maximum_playback_error"
):

    summary[metric] = max(
        (r[metric] for r in reports),
        default=None
    )

output = Path("outputs/universal_personality_walking_turning")

output.mkdir(
    parents=True,
    exist_ok=True
)

report_path = output / "compatibility_report.json"

report_path.write_text(
    json.dumps({
        "summary": summary,
        "characters": reports,
        "failures": failures
    }, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("UNIVERSAL PERSONALITY WALKING TURNING SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report_path.resolve())

if failures:

    for failure in failures:

        print(
            "FAILED CHARACTER:",
            failure["character"],
            failure["error"]
        )

    raise RuntimeError(
        "Universal compatibility verification failed"
    )

print("TOONFORGE UNIVERSAL PERSONALITY WALKING TURNING SUCCESS")
