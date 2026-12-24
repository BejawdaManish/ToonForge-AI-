import bpy
import sys
import json
import time
import os

from pathlib import Path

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

characters = [
    ("A", "teacher_01"),
    ("B", "student_01")
]

instructions = [
    {
        "actor_id": "B",
        "start_frame": 61,
        "end_frame": 240,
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

locomotion = report["locomotion"]

assert locomotion["failed"] == 0
assert locomotion["walking_actors"] == 1
assert locomotion["stationary_actors"] == 1

assert locomotion["maximum_target_error"] <= 0.0001
assert locomotion["maximum_penetration"] <= 0.0001
assert locomotion["maximum_playback_error"] <= 0.0001
assert locomotion["maximum_protected_error"] <= 0.0001

assert locomotion["distances"]["B"] > 0

assert report["final_spacing"]["collision_frames"] == 0

assert report["foot_locking"]["failed"] == 0

assert report["gaze"]["failed"] == 0

actor_map = {
    actor["actor_id"]: actor
    for actor in actors
}

teacher_root = actor_map["A"]["rig"]["root"]
student_root = actor_map["B"]["rig"]["root"]

scene.frame_set(1)
bpy.context.view_layer.update()

teacher_start = teacher_root.matrix_world.translation.copy()
student_start = student_root.matrix_world.translation.copy()

maximum_teacher_displacement = 0.0
maximum_student_before = 0.0
maximum_student_after = 0.0

student_stop = None

for frame in range(
    1,
    int(manifest["total_frames"]) + 1
):

    scene.frame_set(frame)
    bpy.context.view_layer.update()

    teacher_position = (
        teacher_root.matrix_world.translation.copy()
    )

    student_position = (
        student_root.matrix_world.translation.copy()
    )

    maximum_teacher_displacement = max(
        maximum_teacher_displacement,
        (teacher_position - teacher_start).length
    )

    if frame <= 61:

        maximum_student_before = max(
            maximum_student_before,
            (student_position - student_start).length
        )

    if frame == 240:

        student_stop = student_position.copy()

    if frame >= 240:

        maximum_student_after = max(
            maximum_student_after,
            (student_position - student_stop).length
        )

assert maximum_teacher_displacement <= 0.0001
assert maximum_student_before <= 0.0001
assert maximum_student_after <= 0.0001

student_distance = (
    student_stop - student_start
).length

assert student_distance > 0.0

assert abs(
    student_distance
    - locomotion["distances"]["B"]
) <= 0.0001

report["locomotion_verification"] = {
    "teacher_displacement":
        maximum_teacher_displacement,
    "student_before_displacement":
        maximum_student_before,
    "student_after_displacement":
        maximum_student_after,
    "student_walking_distance":
        student_distance,
    "actor_isolation": True,
    "collision_frames":
        report["final_spacing"]["collision_frames"],
    "failed": 0
}

report["summary"]["execution_time"] = round(
    time.perf_counter() - started,
    3
)

output = ROOT / "outputs" / "production_locomotion"

output.mkdir(
    parents=True,
    exist_ok=True
)

report_path = (
    output / "production_locomotion_report.json"
)

report_path.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

scene.frame_set(1)

blend_path = (
    output / "production_locomotion.blend"
)

bpy.context.preferences.filepaths.save_version = 0

bpy.ops.wm.save_as_mainfile(
    filepath=str(blend_path)
)

print("=" * 60)
print("PRODUCTION LOCOMOTION INTEGRATION SUMMARY")
print("=" * 60)

for key, value in report["summary"].items():

    print(key.upper(), ":", value)

print("=" * 60)
print("LOCOMOTION VERIFICATION")
print("=" * 60)

for key, value in locomotion.items():

    print(key.upper(), ":", value)

for key, value in report[
    "locomotion_verification"
].items():

    print(key.upper(), ":", value)

print("REPORT:", report_path)
print("BLEND:", blend_path)

print("TOONFORGE PRODUCTION LOCOMOTION SUCCESS")
