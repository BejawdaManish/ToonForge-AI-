import bpy
import sys

from pathlib import Path

sys.path.insert(0, "engine")

from leg_controller_engine import LegControllerEngine

scene = bpy.context.scene

engine = LegControllerEngine(scene)

print("LEG CONTROLLERS:", engine.statistics())

poses = [
    (1,   0,  0,   0),
    (30, -25, 45, -15),
    (60,  0,  0,   0),
    (90,  20, 60, -20),
    (120, 0,  0,   0)
]

for frame, hip, knee, ankle in poses:

    scene.frame_set(frame)

    engine.reset()

    engine.apply_pose(
        "Left",
        hip=hip,
        knee=knee,
        ankle=ankle
    )

    engine.keyframe(frame)

scene.frame_start = 1
scene.frame_end = 120
scene.render.fps = 30

scene.frame_set(1)

output = Path(
    "outputs/leg_fitting/leg_animation_preview.blend"
).resolve()

bpy.ops.wm.save_as_mainfile(
    filepath=str(output)
)

print("FRAMES:", scene.frame_end)
print("OUTPUT:", output)
print("LEG CONTROLLER INTEGRATION SUCCESS")
