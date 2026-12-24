import bpy
import sys
import json
import time
import os
import math

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

os.environ["TOONFORGE_ADVANCED_BODY"] = "1"

from dialogue_sync_engine import load_audio_data

from production_animation_engine import (
    build_production_animation
)

started = time.perf_counter()

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

manifest, timeline, cues, audio_path = (
    load_audio_data("story")
)

assert int(manifest["total_frames"]) >= 421
assert float(manifest["fps"]) == 30.0

character_id = os.environ.get(
    "TOONFORGE_TEST_CHARACTER",
    "student_01"
)

partner_id = (
    "student_01"
    if character_id == "teacher_01"
    else "teacher_01"
)

characters = [
    ("A", partner_id),
    ("B", character_id)
]

print("TEST CHARACTER:", character_id)


instructions = [
    {
        "actor_id": "B",
        "mode": "walk",
        "start_frame": 31,
        "end_frame": 151,
        "speed_factor": 0.75
    },
    {
        "actor_id": "B",
        "mode": "turn",
        "start_frame": 151,
        "end_frame": 271,
        "angle": 90
    },
    {
        "actor_id": "B",
        "mode": "walk",
        "start_frame": 271,
        "end_frame": 391,
        "speed_factor": 0.75
    }
]

actors, report = build_production_animation(
    scene,
    characters,
    manifest,
    timeline,
    cues,
    audio_path,
    locomotion_instructions=instructions
)

movement = report["locomotion"]

total = int(manifest["total_frames"])

assert movement["gesture_conflict_checks"] == total * 6
assert movement["gesture_transition_checks"] == total

assert movement["arm_overlay_frames"] > 0
assert movement["torso_overlay_frames"] > 0
assert movement["head_overlay_frames"] > 0

assert movement["arm_overlay_playback_checks"] == total * 4
assert movement["torso_overlay_playback_checks"] == total
assert movement["head_overlay_playback_checks"] == total

assert (
    movement["arm_overlay_speaker_checks"]
    == movement["speaker_frames"]
)

assert (
    movement["head_dialogue_protection_checks"]
    == movement["speaker_frames"]
    + movement["listener_frames"]
)

for key in (
    "maximum_arm_overlay_error",
    "maximum_torso_overlay_error",
    "maximum_head_overlay_error",
    "maximum_shape_key_error"
):
    assert movement[key] <= 0.0001, key

assert movement["maximum_gesture_weight_change"] <= (
    1.875 / (0.35 * float(manifest["fps"])) + 1e-9
)

assert report["final_spacing"]["unsafe_pair_frames"] == 0



assert movement["failed"] == 0
assert movement["moving_actors"] == 1
assert movement["stationary_actors"] == 1

assert movement["walking_segments"] == 2
assert movement["turning_segments"] == 1

for key in (
    "maximum_target_error",
    "maximum_penetration",
    "maximum_boundary_error",
    "maximum_protected_error",
    "maximum_playback_error"
):

    assert movement[key] <= 0.0001, key

assert movement["maximum_heading_error"] <= 0.001

assert movement["distances"]["B"] > 0

assert report["foot_locking"]["failed"] == 0
assert report["gaze"]["failed"] == 0

assert report["final_spacing"]["collision_frames"] == 0

actor_map = {
    actor["actor_id"]: actor
    for actor in actors
}

teacher = actor_map["A"]["rig"]["root"]
student = actor_map["B"]["rig"]["root"]


def heading(root):

    forward = root.matrix_world.to_3x3() @ Vector(
        (0.0, -1.0, 0.0)
    )

    return math.degrees(
        math.atan2(forward.x, -forward.y)
    )


scene.frame_set(1)
bpy.context.view_layer.update()

teacher_start = teacher.matrix_world.translation.copy()
student_start = student.matrix_world.translation.copy()

initial_heading = heading(student)

teacher_displacement = 0.0
student_before = 0.0
student_after = 0.0

positions = {}
headings = {}

for frame in range(
    1, int(manifest["total_frames"]) + 1
):

    scene.frame_set(frame)
    bpy.context.view_layer.update()

    teacher_position = teacher.matrix_world.translation
    student_position = student.matrix_world.translation.copy()

    teacher_displacement = max(
        teacher_displacement,
        (teacher_position - teacher_start).length
    )

    if frame <= 31:

        student_before = max(
            student_before,
            (student_position - student_start).length
        )

    if frame in (31, 151, 271, 391):

        positions[frame] = student_position.copy()
        headings[frame] = heading(student)

    if frame >= 391:

        student_after = max(
            student_after,
            (student_position - positions[391]).length
        )

assert teacher_displacement <= 0.0001
assert student_before <= 0.0001
assert student_after <= 0.0001

first_walk = positions[151] - positions[31]
second_walk = positions[391] - positions[271]

assert first_walk.length > 0
assert second_walk.length > 0

direction_angle = math.degrees(
    first_walk.angle(second_walk)
)

assert abs(direction_angle - 90.0) <= 0.01

final_heading_error = abs(
    (
        heading(student)
        - initial_heading
        - 90.0
        + 180.0
    ) % 360.0 - 180.0
)

assert final_heading_error <= 0.001

report["movement_verification"] = {
    "teacher_displacement": teacher_displacement,
    "student_before_displacement": student_before,
    "student_after_displacement": student_after,
    "first_walking_distance": first_walk.length,
    "second_walking_distance": second_walk.length,
    "walking_direction_change": direction_angle,
    "initial_heading": initial_heading,
    "final_heading": heading(student),
    "final_heading_error": final_heading_error,
    "failed": 0
}

report["summary"]["execution_time"] = round(
    time.perf_counter() - started, 3
)

output = ROOT / "outputs" / "universal_gestures" / character_id

output.mkdir(parents=True, exist_ok=True)

report_path = output / "production_movement_report.json"

report_path.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

scene.frame_set(1)

print("=" * 60)
print("PRODUCTION MOVEMENT INTEGRATION SUMMARY")
print("=" * 60)

for key, value in report["summary"].items():
    print(key.upper(), ":", value)

for key, value in movement.items():
    print(key.upper(), ":", value)

for key, value in report["movement_verification"].items():
    print(key.upper(), ":", value)

print("REPORT:", report_path)
print("CHARACTER:", character_id)

print("TOONFORGE UNIVERSAL GESTURE SUCCESS")
