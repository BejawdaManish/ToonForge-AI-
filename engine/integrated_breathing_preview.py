import bpy
import sys
import os

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

os.environ["TOONFORGE_ADVANCED_BODY"] = "1"

from multi_character_loader import load_character
from full_body_assembly_engine import assemble_full_body
from body_controller_engine import build_body_controllers
from full_body_standing_engine import FullBodyStandingEngine
from conversational_breathing_engine import ConversationalBreathingEngine
from breathing_deformation_engine import BreathingDeformationEngine


CHARACTER = os.environ.get("TOONFORGE_BREATHING_CHARACTER", "college_student_01")

FPS = 30
FRAMES = 360

OUTPUT = ROOT / "outputs/breathing"

OUTPUT.mkdir(parents=True, exist_ok=True)


def matrix_values(matrix):

    return tuple(
        value
        for row in matrix
        for value in row
    )


def error_between(a, b):

    return max(
        abs(x - y)
        for x, y in zip(a, b)
    )


bpy.ops.wm.read_factory_settings(
    use_empty=True
)

scene = bpy.context.scene

actor = load_character(
    scene, "A", CHARACTER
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

deformation = BreathingDeformationEngine(actor)

breathing = ConversationalBreathingEngine(
    CHARACTER
)

baseline_shoulders = (
    deformation.capture_shoulders()
)

root = actor["rig"]["root"]

root_base = matrix_values(
    root.matrix_world
)

protected = [
    obj
    for obj in actor["collection"].objects
    if obj not in deformation.shoulders.values()
]

protected_base = {
    obj.name: matrix_values(obj.matrix_basis)
    for obj in protected
}

soles = [
    actor["objects"][f"{side}_Advanced_Sole"]
    for side in ("Left", "Right")
]

sole_base = {
    obj.name: matrix_values(obj.matrix_world)
    for obj in soles
}

scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = FRAMES

maximum_chest = 0.0
maximum_abdomen = 0.0

maximum_root_error = 0.0
maximum_protected_error = 0.0
maximum_foot_error = 0.0
maximum_playback_error = 0.0

keyframes = 0
expected = {}

for frame in range(1, FRAMES + 1):

    scene.frame_set(frame)

    if frame <= 120:

        role = "idle"
        emotion = "neutral"

    elif frame <= 240:

        role = "speaker"
        emotion = "talking"

    else:

        role = "listener"
        emotion = "listen_happy"

    result = breathing.evaluate(
        dt=1.0 / FPS,
        role=role,
        emotion=emotion
    )

    applied = deformation.apply(
        result,
        baseline_shoulders
    )

    keyframes += deformation.keyframe(frame)

    expected[frame] = (
        applied["chest_weight"],
        applied["abdomen_weight"],
        deformation.capture_shoulders()
    )

    maximum_chest = max(
        maximum_chest,
        applied["chest_weight"]
    )

    maximum_abdomen = max(
        maximum_abdomen,
        applied["abdomen_weight"]
    )

    if frame % 30 == 0:

        print(
            "FRAME:", frame,
            "ROLE:", role,
            "CHEST:", round(applied["chest_weight"], 5),
            "ABDOMEN:", round(applied["abdomen_weight"], 5)
        )


print("BREATHING: PLAYBACK VERIFICATION")

for frame in range(1, FRAMES + 1):

    scene.frame_set(frame)

    bpy.context.view_layer.update()

    chest, abdomen, shoulders = expected[frame]

    for keys in deformation.keys.values():

        maximum_playback_error = max(
            maximum_playback_error,
            abs(keys["chest"].value - chest),
            abs(keys["abdomen"].value - abdomen)
        )

    for side, obj in deformation.shoulders.items():

        maximum_playback_error = max(
            maximum_playback_error,
            error_between(
                tuple(obj.rotation_euler),
                shoulders[side]
            )
        )

    maximum_root_error = max(
        maximum_root_error,
        error_between(
            matrix_values(root.matrix_world),
            root_base
        )
    )

    for obj in protected:

        maximum_protected_error = max(
            maximum_protected_error,
            error_between(
                matrix_values(obj.matrix_basis),
                protected_base[obj.name]
            )
        )

    for obj in soles:

        maximum_foot_error = max(
            maximum_foot_error,
            error_between(
                matrix_values(obj.matrix_world),
                sole_base[obj.name]
            )
        )

assert maximum_chest > 0.0
assert maximum_abdomen > 0.0

assert maximum_root_error <= 1e-5
assert maximum_protected_error <= 1e-5
assert maximum_foot_error <= 1e-5
assert maximum_playback_error <= 1e-5

assert keyframes == FRAMES * 6

scene.frame_set(1)

for obj in scene.objects:

    if obj.type == "EMPTY":

        obj.hide_set(True)

for screen in bpy.data.screens:

    for area in screen.areas:

        if area.type == "VIEW_3D":

            area.spaces.active.shading.type = "MATERIAL"
            area.spaces.active.overlay.show_overlays = False

destination = (
    OUTPUT / f"{CHARACTER}_breathing_preview.blend"
)

bpy.ops.wm.save_as_mainfile(
    filepath=str(destination)
)

print("=" * 60)
print("INTEGRATED BREATHING SUMMARY")
print("=" * 60)
print("CHARACTER:", CHARACTER)
print("FRAMES:", FRAMES)
print("FPS:", FPS)
print("DURATION:", FRAMES / FPS)
print("DEFORMED_MESHES:", len(deformation.objects))
print("SHAPE_KEYS:", len(deformation.objects) * 2)
print("KEYFRAMES:", keyframes)
print("MAXIMUM_CHEST_WEIGHT:", maximum_chest)
print("MAXIMUM_ABDOMEN_WEIGHT:", maximum_abdomen)
print("MAXIMUM_ROOT_ERROR:", maximum_root_error)
print("MAXIMUM_PROTECTED_ERROR:", maximum_protected_error)
print("MAXIMUM_FOOT_ERROR:", maximum_foot_error)
print("MAXIMUM_PLAYBACK_ERROR:", maximum_playback_error)
print("FAILED: 0")
print("BLEND:", destination)
print("INTEGRATED BREATHING PREVIEW SUCCESS")
