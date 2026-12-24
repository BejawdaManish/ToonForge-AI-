import bpy
import sys
import os

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

os.environ["TOONFORGE_ADVANCED_BODY"] = "1"

from multi_character_loader import load_character
from full_body_assembly_engine import assemble_full_body
from full_body_standing_engine import FullBodyStandingEngine
from dynamic_balance_engine import DynamicBalanceEngine
from adaptive_pelvis_compensation_engine import (
    AdaptivePelvisCompensationEngine
)


OUTPUT = ROOT / "outputs" / "dynamic_balance"

OUTPUT.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

actor = load_character(
    scene,
    "A",
    "student_01"
)

assemble_full_body(scene, actor)

from body_controller_engine import build_body_controllers

build_body_controllers(
    scene,
    actor["rig"],
    actor=actor
)

assert "pelvis" in actor["rig"]
assert "torso" in actor["rig"]

print("UPPER BODY CONTROLLERS INITIALIZED")

standing = FullBodyStandingEngine(actor)

standing.apply(
    strength=1.0,
    direction=0.0
)

balance = DynamicBalanceEngine(
    actor,
    safety_margin=0.20
)

compensation = AdaptivePelvisCompensationEngine(
    actor
)

pelvis = actor["rig"]["pelvis"]
root = actor["rig"]["root"]

base = pelvis.location.copy()

root_rest = root.matrix_world.copy()

protected = {
    obj.name: (
        obj,
        obj.matrix_world.copy()
    )
    for obj in actor["leg_rig"].controllers.values()
}

for side in ("Left", "Right"):

    obj = actor["objects"][
        f"{side}_Advanced_Sole"
    ]

    protected[obj.name] = (
        obj,
        obj.matrix_world.copy()
    )


def matrix_error(a, b):

    return max(
        abs(a[row][col] - b[row][col])
        for row in range(4)
        for col in range(4)
    )


parent_transform = (
    root.matrix_world
    @ pelvis.matrix_parent_inverse
).to_3x3()

inverse = parent_transform.inverted()

scene.frame_start = 1
scene.frame_end = 180
scene.render.fps = 30

max_root_error = 0.0
max_protected_error = 0.0
max_offset = 0.0

improved_frames = 0
active_frames = 0

print("=" * 60)
print("ADAPTIVE PELVIS COMPENSATION")
print("=" * 60)

for frame in range(1, 181):

    scene.frame_set(frame)

    if frame <= 30:
        shift = 0.0

    elif frame <= 60:
        shift = 0.30 * (frame - 30) / 30

    elif frame <= 90:
        shift = 0.30

    elif frame <= 120:
        shift = 0.30 - 0.60 * (
            frame - 90
        ) / 30

    elif frame <= 150:
        shift = -0.30

    else:
        shift = -0.30 * (
            180 - frame
        ) / 30

    baseline = base + inverse @ Vector(
        (shift, 0.0, 0.0)
    )

    pelvis.location = baseline

    bpy.context.view_layer.update()

    before = balance.evaluate()

    result = compensation.apply(
        before,
        baseline
    )

    after_mass = balance.mass_engine.evaluate()

    after = balance.support_engine.evaluate(
        after_mass["ground_projection"]
    )

    if result["offset_magnitude"] > 1e-6:

        active_frames += 1

        if (
            after["balance_margin"]
            > before["current_margin"] + 1e-6
        ):
            improved_frames += 1

    pelvis.keyframe_insert(
        data_path="location",
        frame=frame
    )

    max_offset = max(
        max_offset,
        result["offset_magnitude"]
    )

    max_root_error = max(
        max_root_error,
        matrix_error(
            root.matrix_world,
            root_rest
        )
    )

    for obj, original in protected.values():

        max_protected_error = max(
            max_protected_error,
            matrix_error(
                obj.matrix_world,
                original
            )
        )

    if frame % 30 == 0:

        print(
            "FRAME:", frame,
            "STATE:", before["state"],
            "BEFORE:", round(
                before["current_margin"], 5
            ),
            "AFTER:", round(
                after["balance_margin"], 5
            ),
            "OFFSET:", round(
                result["offset_magnitude"], 5
            )
        )

assert active_frames > 0, "Compensation never activated"
assert improved_frames > 0, "Balance did not improve"
assert max_offset > 0.0
assert max_root_error < 1e-5
assert max_protected_error < 1e-5
assert max_offset <= 0.120001

for obj in scene.objects:

    if obj.type == "EMPTY":
        obj.hide_set(True)

scene.frame_set(1)

print("=" * 60)
print("PELVIS COMPENSATION SUMMARY")
print("=" * 60)

print("FRAMES:", 180)
print("ACTIVE_FRAMES:", active_frames)
print("IMPROVED_FRAMES:", improved_frames)
print("MAXIMUM_OFFSET:", max_offset)
print("MAXIMUM_ROOT_ERROR:", max_root_error)
print(
    "MAXIMUM_PROTECTED_ERROR:",
    max_protected_error
)

path = OUTPUT / "pelvis_compensation_preview.blend"

bpy.ops.wm.save_as_mainfile(
    filepath=str(path)
)

print("OUTPUT:", path)
print("PELVIS COMPENSATION PREVIEW SUCCESS")
