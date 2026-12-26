import bpy
import sys
import math

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers
from personality_standing_engine import PersonalityStandingEngine
from natural_arm_relaxation_engine import NaturalArmRelaxationEngine

character = "college_student_01"

bpy.ops.wm.open_mainfile(
    filepath=str(
        ROOT / "assets/characters/templates"
        / f"{character}.blend"
    )
)

scene = bpy.context.scene

rig = build_controllers(scene)

standing = PersonalityStandingEngine(rig, character)

relaxation = NaturalArmRelaxationEngine(rig, character)

scene.frame_start = 1
scene.frame_end = 180
scene.render.fps = 30

for marker in list(scene.timeline_markers):
    scene.timeline_markers.remove(marker)


def keyframe(frame):

    for obj in relaxation.controls:

        obj.keyframe_insert(
            data_path="rotation_euler",
            frame=frame
        )


# Existing standing pose.

scene.frame_set(1)

standing.apply()

keyframe(1)
keyframe(60)

scene.timeline_markers.new(
    "ORIGINAL STANDING POSE",
    frame=1
)

# New relaxed arm pose.

scene.frame_set(90)

relaxation.apply()

keyframe(90)
keyframe(150)

scene.timeline_markers.new(
    "NATURAL ARM RELAXATION",
    frame=90
)

# Return to original pose.

scene.frame_set(180)

standing.apply()

keyframe(180)

scene.frame_set(1)

output = ROOT / "outputs/natural_arm_relaxation"

output.mkdir(parents=True, exist_ok=True)

path = output / "arm_relaxation_preview.blend"

bpy.ops.wm.save_as_mainfile(filepath=str(path))

print("=" * 60)
print("CHARACTER:", character)
print("CONTROLLERS:", len(relaxation.controls))
print("FRAMES:", scene.frame_end)
print("OUTPUT:", path)
print("NATURAL ARM RELAXATION PREVIEW SUCCESS")
