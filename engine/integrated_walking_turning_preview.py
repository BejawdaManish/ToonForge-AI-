import sys
import json
import time

from pathlib import Path

import bpy

sys.path.insert(0, "engine")

from multi_character_loader import load_character
from full_body_assembly_engine import assemble_full_body
from body_controller_engine import build_body_controllers
from integrated_walking_turning_engine import IntegratedWalkingTurningEngine

started = time.perf_counter()

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

actor = load_character(
    scene,
    "A",
    "college_student_01"
)

assemble_full_body(scene, actor)

build_body_controllers(
    scene,
    actor["rig"],
    actor=actor
)

bpy.context.view_layer.update()

instructions = [
    {"mode": "stand", "duration": 1.0},
    {"mode": "walk", "duration": 4.0, "speed_factor": 0.75},
    {"mode": "turn", "duration": 4.0, "angle": 90},
    {"mode": "walk", "duration": 4.0, "speed_factor": 0.75},
    {"mode": "turn", "duration": 4.0, "angle": -45},
    {"mode": "walk", "duration": 4.0, "speed_factor": 0.75},
    {"mode": "stand", "duration": 1.0}
]

engine = IntegratedWalkingTurningEngine(
    actor,
    instructions,
    fps=30
)

report = engine.animate(scene)

report["execution_time"] = (
    time.perf_counter() - started
)

output = Path("outputs/integrated_walking_turning")
output.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.save_as_mainfile(
    filepath=str(
        (output / "walking_turning.blend").resolve()
    )
)

(output / "report.json").write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("INTEGRATED WALKING TURNING SUMMARY")
print("=" * 60)

for key, value in report.items():
    print(key.upper(), ":", value)

print("TOONFORGE INTEGRATED WALKING TURNING SUCCESS")
