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

characters = [
    ("A", "teacher_01"),
    ("B", "student_01")
]

instructions = [
    {
        "actor_id": "A",
        "mode": "walk",
        "start_frame": 31,
        "end_frame": 151,
        "speed_factor": 0.75,
        "personality_movement": True,
        "emotion_movement": True
    },
    {
        "actor_id": "A",
        "mode": "turn",
        "start_frame": 151,
        "end_frame": 271,
        "angle": -90,
        "personality_movement": True
    },
    {
        "actor_id": "A",
        "mode": "walk",
        "start_frame": 271,
        "end_frame": 391,
        "speed_factor": 0.75,
        "personality_movement": True,
        "emotion_movement": True
    },
    {
        "actor_id": "B",
        "mode": "walk",
        "start_frame": 31,
        "end_frame": 151,
        "speed_factor": 0.75,
        "personality_movement": True,
        "emotion_movement": True
    },
    {
        "actor_id": "B",
        "mode": "turn",
        "start_frame": 151,
        "end_frame": 271,
        "angle": 90,
        "personality_movement": True
    },
    {
        "actor_id": "B",
        "mode": "walk",
        "start_frame": 271,
        "end_frame": 391,
        "speed_factor": 0.75,
        "personality_movement": True,
        "emotion_movement": True
    }
]

walking_modes = {
    ("A", 31): (True, True),
    ("A", 271): (False, False),
    ("B", 31): (False, True),
    ("B", 271): (True, False)
}

for instruction in instructions:

    if instruction["mode"] != "walk":
        continue

    key = (
        instruction["actor_id"],
        instruction["start_frame"]
    )

    personality, emotion = walking_modes[key]

    instruction["personality_movement"] = personality
    instruction["emotion_movement"] = emotion


from emotional_contact_walking_engine import (
    EmotionalContactWalkingEngine
)

from unittest.mock import patch

adapter_calls = []

original_init = EmotionalContactWalkingEngine.__init__


def tracked_init(self, actor, speed_plan, fps, ground_height=None):

    original_init(
        self,
        actor,
        speed_plan,
        fps,
        ground_height=ground_height
    )

    adapter_calls.append({
        "actor_id": actor["actor_id"],
        "start_frame": speed_plan["start_frame"],
        "end_frame": speed_plan["end_frame"],
        "resolved_speed": speed_plan["resolved_speed_factor"],
        "minimum_speed": speed_plan["minimum_speed_factor"],
        "maximum_speed": speed_plan["maximum_speed_factor"],
        "personality_movement": speed_plan["personality_movement"],
        "dynamic": not self.transition.constant_speed
    })


EmotionalContactWalkingEngine.__init__ = tracked_init

from production_turning_engine import ProductionTurningEngine

turning_calls = []
turning_frame_checks = []

for instruction in instructions:

    if instruction["mode"] == "turn":

        instruction["emotion_movement"] = True

        instruction["personality_movement"] = (
            instruction["actor_id"] == "A"
        )

original_turning_init = ProductionTurningEngine.__init__
original_turning_apply = ProductionTurningEngine.apply


def tracked_turning_init(self, actor, *args, **kwargs):

    original_turning_init(
        self, actor, *args, **kwargs
    )

    turning_calls.append({
        "actor_id": actor["actor_id"],
        "clock": self.emotional_clock is not None,
        "upper_body": self.emotional_upper_body is not None,
        "personality": self.personality_motion is not None
    })


def tracked_turning_apply(self, elapsed, *args, **kwargs):

    result = original_turning_apply(
        self, elapsed, *args, **kwargs
    )

    if self.emotional_clock is not None:

        timing = self.emotional_clock.evaluate(
            elapsed / self.turn.duration
        )

        motion = self.turn.evaluate(elapsed)

        assert abs(
            timing["adjusted_progress"]
            - motion["adjusted_progress"]
        ) <= 1e-10

        assert result["failed"] == 0
        assert result["maximum_target_error"] <= 0.0001
        assert result["maximum_penetration"] <= 0.0001
        assert result["root_error"] <= 0.0001

        turning_frame_checks.append({
            "elapsed": elapsed,
            "target_error": result["maximum_target_error"],
            "penetration": result["maximum_penetration"]
        })

    return result


ProductionTurningEngine.__init__ = tracked_turning_init
ProductionTurningEngine.apply = tracked_turning_apply

actors, report = build_production_animation(
    scene,
    characters,
    manifest,
    timeline,
    cues,
    audio_path,
    locomotion_instructions=instructions
)

EmotionalContactWalkingEngine.__init__ = original_init

ProductionTurningEngine.__init__ = original_turning_init
ProductionTurningEngine.apply = original_turning_apply

assert len(turning_calls) == 2

assert all(
    call["clock"] and call["upper_body"]
    for call in turning_calls
)

assert {
    call["actor_id"]: call["personality"]
    for call in turning_calls
} == {
    "A": True,
    "B": False
}

assert len(turning_frame_checks) > 0

print("=" * 60)
print("EMOTIONAL PRODUCTION TURNING ROUTING SUMMARY")
print("=" * 60)

print("TURNING ENGINES:", len(turning_calls))
print("TURNING CALLS:", turning_calls)
print("PHYSICAL FRAME CHECKS:", len(turning_frame_checks))

print("MAXIMUM TARGET ERROR:", max(
    item["target_error"]
    for item in turning_frame_checks
))

print("MAXIMUM PENETRATION:", max(
    item["penetration"]
    for item in turning_frame_checks
))

print("FAILED: 0")


assert len(adapter_calls) == 2

expected_adapters = {
    ("A", 31): True,
    ("B", 31): False
}

actual_adapters = {
    (
        call["actor_id"],
        call["start_frame"]
    ): call["personality_movement"]
    for call in adapter_calls
}

assert actual_adapters == expected_adapters

print("MIXED ADAPTER ROUTING: PASSED")
print("LEGACY SEGMENTS EXCLUDED: PASSED")
print("PERSONALITY ONLY SEGMENTS EXCLUDED: PASSED")

assert any(
    call["dynamic"]
    for call in adapter_calls
), "No dynamic emotional walking exercised"

assert report["locomotion_safety"]["failed"] == 0

report["emotional_walking_verification"] = {
    "adapter_calls": adapter_calls,
    "emotional_segments": len(adapter_calls),
    "dynamic_segments": sum(
        call["dynamic"]
        for call in adapter_calls
    ),
    "failed": 0
}

for call in adapter_calls:
    print("EMOTIONAL WALKING SEGMENT:", call)

movement = report["locomotion"]

assert movement["failed"] == 0
assert movement["moving_actors"] == 2
assert movement["stationary_actors"] == 0
assert movement["walking_segments"] == 4
assert movement["turning_segments"] == 2

total = int(manifest["total_frames"])

assert movement["actor_frames"] == total * 2
assert movement["dialogue_guard_checks"] == total * 6
assert movement["shape_key_checks"] > 0

for key in (
    "maximum_target_error",
    "maximum_penetration",
    "maximum_boundary_error",
    "maximum_protected_error",
    "maximum_playback_error",
    "maximum_shape_key_error"
):

    assert movement[key] <= 0.0001, key

assert movement["maximum_heading_error"] <= 0.001

spacing = report["final_spacing"]

assert spacing["collision_frames"] == 0
assert spacing["unsafe_pair_frames"] == 0
assert spacing["pair_checks"] == total
assert spacing["minimum_horizontal_gap"] >= 0.2499

assert report["gaze"]["failed"] == 0

actor_map = {
    actor["actor_id"]: actor
    for actor in actors
}

roots = {
    aid: actor["rig"]["root"]
    for aid, actor in actor_map.items()
}


def heading(root):

    forward = root.matrix_world.to_3x3() @ Vector(
        (0.0, -1.0, 0.0)
    )

    return math.degrees(
        math.atan2(forward.x, -forward.y)
    )


positions = {
    aid: {} for aid in roots
}

headings = {
    aid: {} for aid in roots
}

before = {
    aid: 0.0 for aid in roots
}

after = {
    aid: 0.0 for aid in roots
}

simultaneous_movement_frames = 0

previous_positions = {}

for frame in range(1, total + 1):

    scene.frame_set(frame)
    bpy.context.view_layer.update()

    moving_count = 0

    for aid, root in roots.items():

        position = root.matrix_world.translation.copy()

        if frame in (1, 31, 151, 271, 391, total):

            positions[aid][frame] = position.copy()
            headings[aid][frame] = heading(root)

        if frame <= 31:

            before[aid] = max(
                before[aid],
                (position - positions[aid][1]).length
            )

        if frame >= 391:

            after[aid] = max(
                after[aid],
                (position - positions[aid][391]).length
            )

        if aid in previous_positions:

            displacement = (
                position - previous_positions[aid]
            ).length

            if displacement > 0.000001:
                moving_count += 1

        previous_positions[aid] = position.copy()

    if moving_count == len(roots):
        simultaneous_movement_frames += 1

verification = {}

for aid in roots:

    first = (
        positions[aid][151] - positions[aid][31]
    )

    second = (
        positions[aid][391] - positions[aid][271]
    )

    assert first.length > 0
    assert second.length > 0

    direction_change = math.degrees(
        first.angle(second)
    )

    assert abs(direction_change - 90.0) <= 0.01

    expected_turn = -90.0 if aid == "A" else 90.0

    heading_error = abs(
        (
            headings[aid][total]
            - headings[aid][1]
            - expected_turn
            + 180.0
        ) % 360.0 - 180.0
    )

    assert heading_error <= 0.001
    assert before[aid] <= 0.0001
    assert after[aid] <= 0.0001

    verification[aid] = {
        "first_walk_distance": first.length,
        "second_walk_distance": second.length,
        "direction_change": direction_change,
        "final_heading": headings[aid][total],
        "heading_error": heading_error,
        "before_displacement": before[aid],
        "after_displacement": after[aid]
    }

assert simultaneous_movement_frames > 0

report["movement_verification"] = {
    "actors": verification,
    "simultaneous_movement_frames":
        simultaneous_movement_frames,
    "pair_checks": spacing["pair_checks"],
    "collision_frames": spacing["collision_frames"],
    "unsafe_pair_frames": spacing["unsafe_pair_frames"],
    "minimum_safe_gap":
        spacing["minimum_horizontal_gap"],
    "failed": 0
}

report["summary"]["execution_time"] = round(
    time.perf_counter() - started, 3
)

output = ROOT / "outputs" / "emotional_turning_full_movement"

output.mkdir(parents=True, exist_ok=True)

report_path = output / "emotional_turning_full_movement_report.json"

report_path.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

scene.frame_set(1)

blend_path = output / "emotional_turning_full_movement.blend"

bpy.context.preferences.filepaths.save_version = 0

bpy.ops.wm.save_as_mainfile(
    filepath=str(blend_path)
)

print("=" * 60)
print("MULTI CHARACTER MOVEMENT SUMMARY")
print("=" * 60)

for key, value in report["summary"].items():
    print(key.upper(), ":", value)

for key, value in movement.items():
    print(key.upper(), ":", value)

for key, value in report["movement_verification"].items():
    print(key.upper(), ":", value)

print("REPORT:", report_path)
print("BLEND:", blend_path)

print("TOONFORGE EMOTIONAL TURNING FULL MOVEMENT SUCCESS")
