
import bpy
import sys
import math

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from locomotion_trajectory_engine import (
    measure_locomotion_trajectories
)

from locomotion_safety_layout import (
    LocomotionSafetyLayout
)

blend = (
    ROOT / "outputs" /
    "personality_full_movement" /
    "personality_full_movement.blend"
)

assert blend.exists()

bpy.ops.wm.open_mainfile(
    filepath=str(blend)
)

scene = bpy.context.scene

actors = []

for aid in ("A", "B"):

    root = bpy.data.objects[
        f"{aid}__Root_Controller"
    ]

    objects = {
        obj.name: obj
        for obj in root.children_recursive
        if obj.type == "MESH"
    }

    assert objects

    actors.append({
        "actor_id": aid,
        "rig": {"root": root},
        "objects": objects
    })

scene.frame_set(73)

original_frame = scene.frame_current

trajectories = measure_locomotion_trajectories(
    scene, actors
)

assert scene.frame_current == original_frame

total = (
    scene.frame_end
    - scene.frame_start
    + 1
)

checks = 0

for aid, frames in trajectories.items():

    assert len(frames) == total

    first = frames[scene.frame_start]
    last = frames[scene.frame_end]

    distance = math.dist(
        first["root_position"],
        last["root_position"]
    )

    assert distance > 0

    for frame, bounds in frames.items():

        for axis in ("x", "y", "z"):

            assert (
                bounds[f"maximum_{axis}"]
                >= bounds[f"minimum_{axis}"]
            )

            checks += 1

    print("ACTOR:", aid)
    print("FRAMES:", len(frames))
    print("ROOT DISPLACEMENT:", distance)

layout = LocomotionSafetyLayout(0.25)

result = layout.required_offset(
    trajectories["A"],
    trajectories["B"]
)

print("=" * 60)
print("LOCOMOTION TRAJECTORY SUMMARY")
print("=" * 60)

print("ACTORS:", len(actors))
print("FRAMES:", total)
print("ACTOR FRAMES:", total * len(actors))
print("BOUNDS CHECKS:", checks)
print("FRAME RESTORATION: PASSED")

for key, value in result.items():
    print(key.upper(), ":", value)

print("FAILED: 0")
print("LOCOMOTION TRAJECTORY SUCCESS")
