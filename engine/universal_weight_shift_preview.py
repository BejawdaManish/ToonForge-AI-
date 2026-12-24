import bpy
import os
import sys
import math

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

os.environ["TOONFORGE_ADVANCED_BODY"] = "1"

from multi_character_loader import load_character
from full_body_assembly_engine import assemble_full_body
from body_controller_engine import build_body_controllers
from full_body_standing_engine import FullBodyStandingEngine
from full_body_weight_shift_engine import FullBodyWeightShiftEngine


OUTPUT = ROOT / "outputs" / "weight_shifting"
OUTPUT.mkdir(parents=True, exist_ok=True)

CHARACTER = os.environ["TOONFORGE_PREVIEW_CHARACTER"]

FPS = 30
FRAMES = 270

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

actor = load_character(
    scene,
    "A",
    CHARACTER
)

assemble_full_body(scene, actor)

build_body_controllers(
    scene,
    actor["rig"],
    actor=actor
)

standing = FullBodyStandingEngine(actor)

standing.apply(
    strength=0.65,
    direction=0.0
)

engine = FullBodyWeightShiftEngine(actor)

root = actor["rig"]["root"]
pelvis = actor["rig"]["pelvis"]
torso = actor["rig"]["torso"]

root_base = root.matrix_world.copy()

scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = FRAMES

stable_frames = 0
accepted_frames = 0
rejected_frames = 0
double_contact_frames = 0

minimum_left = 1.0
maximum_left = 0.0

maximum_offset = 0.0
maximum_root_error = 0.0
maximum_weight_error = 0.0

total_weight_error = 0.0

minimum_margin = float("inf")

for frame in range(1, FRAMES + 1):

    scene.frame_set(frame)

    if frame <= 90:
        role = "speaker"
    elif frame <= 180:
        role = "listener"
    else:
        role = "idle"

    result = engine.apply(
        dt=1.0 / FPS,
        role=role,
        intensity=1.0
    )

    measured = result["measured"]

    left = measured["left_weight"]
    right = measured["right_weight"]

    assert math.isfinite(left)
    assert math.isfinite(right)
    assert abs(left + right - 1.0) < 1e-6

    stable_frames += int(result["stable"])

    double_contact_frames += int(
        result["contact_count"] == 2
    )

    accepted = result["pelvis"]["accepted"]

    accepted_frames += int(accepted)
    rejected_frames += int(not accepted)

    minimum_left = min(minimum_left, left)
    maximum_left = max(maximum_left, left)

    maximum_offset = max(
        maximum_offset,
        abs(result["pelvis"]["offset"])
    )

    error = result["weight_error"]

    maximum_weight_error = max(
        maximum_weight_error,
        error
    )

    total_weight_error += error

    minimum_margin = min(
        minimum_margin,
        measured["balance_margin"]
    )

    root_error = max(
        abs(root.matrix_world[i][j] - root_base[i][j])
        for i in range(4)
        for j in range(4)
    )

    maximum_root_error = max(
        maximum_root_error,
        root_error
    )

    assert root_error < 1e-5

    pelvis.keyframe_insert(
        data_path="location",
        frame=frame
    )

    torso.keyframe_insert(
        data_path="rotation_euler",
        frame=frame
    )

    actor["leg_rig"].keyframe(frame)

    if frame % 30 == 0:

        print(
            "FRAME:", frame,
            "ROLE:", role,
            "TARGET LEFT:", round(
                result["target"]["left_weight"], 4
            ),
            "MEASURED LEFT:", round(left, 4),
            "MARGIN:", round(
                measured["balance_margin"], 4
            ),
            "ACCEPTED:", accepted
        )

scene.frame_set(1)

for obj in scene.objects:

    if obj.type == "EMPTY":
        obj.hide_set(True)

for screen in bpy.data.screens:

    for area in screen.areas:

        if area.type == "VIEW_3D":

            area.spaces.active.shading.color_type = (
                "MATERIAL"
            )

            area.spaces.active.overlay.show_overlays = (
                False
            )


assert stable_frames == FRAMES, "Unstable frames detected"
assert double_contact_frames == FRAMES, "Contact loss detected"
assert rejected_frames == 0, "Rejected corrections detected"
assert maximum_left - minimum_left > 0.01, "Insufficient weight transfer"
assert maximum_root_error < 1e-5, "Root movement detected"
assert math.isfinite(minimum_margin)
assert minimum_margin >= 0.0

path = OUTPUT / f"{CHARACTER}_weight_shift.blend"


bpy.ops.wm.save_as_mainfile(
    filepath=str(path)
)

print("=" * 60)
print("FULL BODY WEIGHT SHIFT PREVIEW SUMMARY")
print("=" * 60)

print("CHARACTER:", CHARACTER)
print("PERSONALITY:", engine.personality)
print("FRAMES:", FRAMES)
print("FPS:", FPS)
print("DURATION:", FRAMES / FPS)
print("STABLE_FRAMES:", stable_frames)
print("DOUBLE_CONTACT_FRAMES:", double_contact_frames)
print("ACCEPTED_FRAMES:", accepted_frames)
print("REJECTED_FRAMES:", rejected_frames)
print("MINIMUM_LEFT_WEIGHT:", minimum_left)
print("MAXIMUM_LEFT_WEIGHT:", maximum_left)
print("WEIGHT_TRANSFER_RANGE:", maximum_left - minimum_left)
print("MAXIMUM_PELVIS_OFFSET:", maximum_offset)
print("MAXIMUM_WEIGHT_ERROR:", maximum_weight_error)
print("MEAN_WEIGHT_ERROR:", total_weight_error / FRAMES)
print("MINIMUM_BALANCE_MARGIN:", minimum_margin)
print("MAXIMUM_ROOT_ERROR:", maximum_root_error)
print("OUTPUT:", path)

print("FULL BODY WEIGHT SHIFT PREVIEW GENERATED")
