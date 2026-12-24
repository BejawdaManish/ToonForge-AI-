import bpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path("engine").resolve()))

from adaptive_gesture_engine import resolve_controllers
from natural_pose_engine import NaturalPoseEngine

source = Path(
    "outputs/full_body/characters/student_01.blend"
).resolve()

bpy.ops.wm.open_mainfile(filepath=str(source))

scene = bpy.context.scene

rig = resolve_controllers(scene, prefix="A__")

engine = NaturalPoseEngine(rig)

scene.frame_start = 1
scene.frame_end = 120
scene.render.fps = 30

poses = [
    (1,   0.0,  0.0),
    (30,  1.0,  0.35),
    (60,  1.0, -0.35),
    (90,  1.0,  0.50),
    (120, 0.0,  0.0)
]

for frame, strength, asymmetry in poses:

    scene.frame_set(frame)

    engine.apply_standing(
        strength=strength,
        asymmetry=asymmetry
    )

    for obj in engine.controls:

        obj.keyframe_insert(
            data_path="rotation_euler",
            frame=frame
        )

    print("POSE FRAME:", frame)

scene.frame_set(30)

output = Path(
    "outputs/natural_standing/standing_preview.blend"
).resolve()

output.parent.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.save_as_mainfile(filepath=str(output))

print("CONTROLLERS:", len(engine.controls))
print("FRAMES:", scene.frame_end)
print("OUTPUT:", output)
print("NATURAL STANDING PREVIEW SUCCESS")
