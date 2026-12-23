import bpy
import sys
import math

from pathlib import Path

sys.path.insert(0, "engine")

from leg_controller_engine import LegControllerEngine

scene = bpy.context.scene

engine = LegControllerEngine(scene)

footwear = [
    obj for obj in scene.objects
    if obj.get("advanced_footwear")
]

assert len(footwear) == 4

for obj in footwear:

    side = obj.name.split("_")[0]

    expected = engine.controllers[
        f"{side}_Ankle_Controller"
    ]

    assert obj.parent == expected

    print("ATTACHMENT VERIFIED:", obj.name)

poses = [
    (1,    0,  0,   0),
    (30, -25, 45, -15),
    (60,   0,  0,   0),
    (90,  20, 60, -20),
    (120,  0,  0,   0)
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

rest = {
    obj.name: (
        obj.parent.matrix_world.inverted()
        @ obj.matrix_world
    ).copy()
    for obj in footwear
}

maximum_error = 0.0

for frame in range(1, 121):

    scene.frame_set(frame)

    bpy.context.view_layer.update()

    for obj in footwear:

        relative = (
            obj.parent.matrix_world.inverted()
            @ obj.matrix_world
        )

        error = max(
            abs(relative[r][c] - rest[obj.name][r][c])
            for r in range(4)
            for c in range(4)
        )

        maximum_error = max(maximum_error, error)

assert maximum_error < 0.00001

scene.frame_set(1)

output = Path(
    "outputs/footwear_fitting/footwear_animation_preview.blend"
).resolve()

bpy.ops.wm.save_as_mainfile(
    filepath=str(output)
)

print("=" * 60)
print("FOOTWEAR ANIMATION SUMMARY")
print("=" * 60)
print("LEG CONTROLLERS:", len(engine.controllers))
print("ATTACHED FOOTWEAR MESHES:", len(footwear))
print("FRAMES:", 120)
print("ATTACHMENT CHECKS:", 120 * len(footwear))
print("MAXIMUM ATTACHMENT ERROR:", maximum_error)
print("FOOTWEAR ANIMATION SUCCESS")
