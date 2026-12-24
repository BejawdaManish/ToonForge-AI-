import os
import sys
import math
import json

from pathlib import Path

import bpy
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

os.environ["TOONFORGE_ADVANCED_BODY"] = "1"

from multi_character_loader import load_character
from full_body_assembly_engine import assemble_full_body
from body_controller_engine import build_body_controllers

from adaptive_stride_engine import AdaptiveStrideEngine
from heel_toe_engine import HeelToeEngine
from walking_pelvis_engine import WalkingPelvisEngine
from walking_arm_swing_engine import WalkingArmSwingEngine
from ik_pelvis_compensation_engine import (
    IKPelvisCompensationEngine
)

CHARACTER = os.environ.get(
    "TOONFORGE_WALKING_CHARACTER",
    "college_student_01"
)

FPS = 30
FRAMES = 180
SIDES = ("Left", "Right")
TOLERANCE = 0.0001

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = FRAMES
scene.render.fps = FPS
scene.render.fps_base = 1.0

actor = load_character(scene, "A", CHARACTER)

assemble_full_body(scene, actor)

rig = actor["rig"]

build_body_controllers(scene, rig, actor=actor)

bpy.context.view_layer.update()

root = rig["root"]

pelvis = IKPelvisCompensationEngine(actor)

stride = AdaptiveStrideEngine.from_actor(
    actor,
    speed_factor=0.75
)

heel_toe = HeelToeEngine(
    heel_angle=12.0,
    toe_angle=20.0,
    swing_angle=8.0
)

walking_pelvis = WalkingPelvisEngine.from_stride(
    stride
)

arm_swing = WalkingArmSwingEngine(CHARACTER)

controllers = [
    root,
    pelvis.upper_pelvis,
    pelvis.lower_pelvis,
    rig["torso"],
    *rig["arms"].values(),
    *rig["elbows"].values(),
    *[
        obj
        for joints in pelvis.ik.joints.values()
        for obj in joints.values()
    ]
]

rest = {
    obj.name: obj.matrix_basis.copy()
    for obj in controllers
}

protected = {
    obj.name: obj.matrix_basis.copy()
    for obj in actor["collection"].objects
    if obj not in controllers
}

root_rest = root.matrix_world.copy()

ankle_rest = {}
sole_points = {}

for side in SIDES:

    ankle = pelvis.ik.joints[side]["Ankle"]

    ankle_rest[side] = ankle.matrix_world.copy()

    sole = actor["objects"][
        f"{side}_Advanced_Sole"
    ]

    evaluated = sole.evaluated_get(
        bpy.context.evaluated_depsgraph_get()
    )

    inverse = ankle.matrix_world.inverted()

    sole_points[side] = [
        inverse @ evaluated.matrix_world @ vertex.co
        for vertex in evaluated.data.vertices
    ]

ground_height = min(
    (ankle_rest[side] @ point).z
    for side in SIDES
    for point in sole_points[side]
)

center = (
    ankle_rest["Left"].translation
    + ankle_rest["Right"].translation
) * 0.5

def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )

def foot_target(side, foot, roll):

    position = Vector(foot["position"])

    original = ankle_rest[side]

    target = original.copy()

    target.translation = Vector((
        original.translation.x,
        center.y + position.y,
        original.translation.z
    ))

    points = sole_points[side]

    lowest = min(
        (target @ point).z
        for point in points
    )

    target.translation.z += ground_height - lowest

    pitch = roll["pitch_radians"]

    # Negative pitch means toe-up for -Y forward.
    rotation = Matrix.Rotation(pitch, 4, "X")

    rotated = rotation @ target
    rotated.translation = target.translation.copy()

    # Keep the selected heel or toe pivot fixed.
    if roll["pivot"] in ("heel", "toe"):

        minimum_z = min(
            (target @ point).z
            for point in points
        )

        bottom = [
            point for point in points
            if (target @ point).z
            <= minimum_z + 0.015
        ]

        if roll["pivot"] == "heel":

            pivot = max(
                bottom,
                key=lambda p: (target @ p).y
            )

        else:

            pivot = min(
                bottom,
                key=lambda p: (target @ p).y
            )

        rotated.translation += (
            target @ pivot
            - rotated @ pivot
        )

    # Prevent the rotated sole from penetrating
    # the calibrated ground plane.
    lowest = min(
        (rotated @ point).z
        for point in points
    )

    rotated.translation.z += (
        ground_height + position.z - lowest
    )

    return rotated

def sole_clearance(side):

    sole = actor["objects"][
        f"{side}_Advanced_Sole"
    ]

    evaluated = sole.evaluated_get(
        bpy.context.evaluated_depsgraph_get()
    )

    return min(
        (evaluated.matrix_world @ vertex.co).z
        for vertex in evaluated.data.vertices
    ) - ground_height

expected = {}

maximum_target_error = 0.0
maximum_penetration = 0.0
maximum_length_error = 0.0
maximum_rotation_error = 0.0
maximum_protected_error = 0.0
maximum_playback_error = 0.0
maximum_pelvis_offset = 0.0

stance_checks = 0
swing_checks = 0
keyframes = 0
playback_checks = 0

print("=" * 60)
print("INTEGRATED WALKING PREVIEW")
print("=" * 60)

print("CHARACTER:", CHARACTER)
print("CADENCE:", stride.cadence)
print("STEP LENGTH:", stride.step_length)
print("GROUND HEIGHT:", ground_height)

for frame in range(1, FRAMES + 1):

    scene.frame_set(frame)

    for obj in controllers:

        obj.matrix_basis = rest[obj.name]

    bpy.context.view_layer.update()

    time_seconds = (frame - 1) / FPS

    walking = stride.evaluate(time_seconds)

    rolls = heel_toe.evaluate(walking)

    body = walking_pelvis.evaluate(walking)

    arms = arm_swing.evaluate(walking)

    # Forward root translation.
    root_target = root_rest.copy()

    root_target.translation += Vector(
        walking["root_position"]
    )

    root.matrix_world = root_target

    bpy.context.view_layer.update()

    # Apply coordinated pelvis movement.
    for obj in (
        pelvis.upper_pelvis,
        pelvis.lower_pelvis
    ):

        obj.location += pelvis.local_offset(
            obj,
            Vector(body["translation"])
        )

        obj.rotation_euler.y += body["rotation"][1]
        obj.rotation_euler.z += body["rotation"][2]

    rig["torso"].rotation_euler.z += (
        arms["torso_twist_radians"]
    )

    # Negative X rotation moves downward-pointing
    # arm segments toward the forward -Y axis.
    for side in SIDES:

        arm = arms["arms"][side]

        rig["arms"][side].rotation_euler.x -= (
            arm["shoulder_pitch_radians"]
        )

        rig["elbows"][side].rotation_euler.x -= (
            arm["elbow_flexion_radians"]
        )

    bpy.context.view_layer.update()

    targets = {
        side: foot_target(
            side,
            walking["feet"][side],
            rolls[side]
        )
        for side in SIDES
    }

    baseline = pelvis.capture_baseline()

    result = pelvis.apply(
        targets,
        baseline,
        dt=1.0 / FPS,
        immediate=True
    )

    if not result["all_targets_reached"]:

        raise RuntimeError(
            f"Unreachable walking target: frame {frame}, "
            f"error {result['maximum_target_error']}"
        )

    maximum_pelvis_offset = max(
        maximum_pelvis_offset,
        result["offset_magnitude"]
    )

    for side in SIDES:

        leg = result["legs"][side]

        maximum_target_error = max(
            maximum_target_error,
            leg["target_error"]
        )

        maximum_length_error = max(
            maximum_length_error,
            leg["upper_length_error"],
            leg["lower_length_error"]
        )

        maximum_rotation_error = max(
            maximum_rotation_error,
            leg["rotation_error"]
        )

        clearance = sole_clearance(side)

        penetration = max(0.0, -clearance)

        maximum_penetration = max(
            maximum_penetration,
            penetration
        )

        assert penetration <= TOLERANCE, (
            frame, side, penetration
        )

        if walking["feet"][side]["planted"]:

            assert abs(clearance) <= TOLERANCE

            stance_checks += 1

        else:

            lift = walking["feet"][side]["lift_height"]

            assert abs(clearance - lift) <= TOLERANCE

            swing_checks += 1

    assert matrix_error(
        root.matrix_world,
        root_target
    ) <= TOLERANCE

    for name, original in protected.items():

        error = matrix_error(
            bpy.data.objects[name].matrix_basis,
            original
        )

        maximum_protected_error = max(
            maximum_protected_error,
            error
        )

        assert error <= TOLERANCE

    for obj in controllers:

        for channel in (
            "location",
            "rotation_euler",
            "scale"
        ):

            assert obj.keyframe_insert(
                data_path=channel,
                frame=frame
            )

            keyframes += 1

    expected[frame] = {
        obj.name: obj.matrix_basis.copy()
        for obj in controllers
    }

    if frame % 30 == 0:

        print("WALKING FRAME:", frame, "/", FRAMES)

print("WALKING PLAYBACK VERIFICATION")

for frame in range(1, FRAMES + 1):

    scene.frame_set(frame)

    bpy.context.view_layer.update()

    for obj in controllers:

        error = matrix_error(
            obj.matrix_basis,
            expected[frame][obj.name]
        )

        maximum_playback_error = max(
            maximum_playback_error,
            error
        )

        assert error <= TOLERANCE

        playback_checks += 1

    for side in SIDES:

        assert sole_clearance(side) >= -TOLERANCE

assert stance_checks + swing_checks == FRAMES * 2

assert maximum_rotation_error <= 0.001

distance = (
    root.matrix_world.translation
    - root_rest.translation
).length

# Add a visible floor covering the walking path.
bpy.ops.mesh.primitive_plane_add(
    size=max(20.0, distance * 3.0),
    location=(
        0,
        -distance * 0.5,
        ground_height
    )
)

floor = bpy.context.object
floor.name = "Walking_Ground"

material = bpy.data.materials.new(
    "Walking_Ground_Material"
)

material.diffuse_color = (
    0.22, 0.25, 0.28, 1.0
)

floor.data.materials.append(material)

scene.frame_set(1)

for obj in bpy.context.selected_objects:

    obj.select_set(False)

for screen in bpy.data.screens:

    for area in screen.areas:

        if area.type == "VIEW_3D":

            area.spaces.active.overlay.show_overlays = False

            area.spaces.active.shading.color_type = "MATERIAL"

output = ROOT / "outputs" / "walking"

output.mkdir(parents=True, exist_ok=True)

blend_path = output / f"{CHARACTER}_walking.blend"

report = {
    "CHARACTER": CHARACTER,
    "FRAMES": FRAMES,
    "FPS": FPS,
    "DURATION": FRAMES / FPS,
    "CADENCE": stride.cadence,
    "STEP_LENGTH": stride.step_length,
    "DISTANCE": distance,
    "STANCE_CHECKS": stance_checks,
    "SWING_CHECKS": swing_checks,
    "KEYFRAMES": keyframes,
    "PLAYBACK_CHECKS": playback_checks,
    "MAXIMUM_TARGET_ERROR": maximum_target_error,
    "MAXIMUM_PENETRATION": maximum_penetration,
    "MAXIMUM_LENGTH_ERROR": maximum_length_error,
    "MAXIMUM_ROTATION_ERROR": maximum_rotation_error,
    "MAXIMUM_PROTECTED_ERROR": maximum_protected_error,
    "MAXIMUM_PLAYBACK_ERROR": maximum_playback_error,
    "MAXIMUM_PELVIS_OFFSET": maximum_pelvis_offset,
    "FAILED": 0
}

bpy.context.preferences.filepaths.save_version = 0

bpy.ops.wm.save_as_mainfile(
    filepath=str(blend_path)
)

report_path = output / f"{CHARACTER}_walking_report.json"

report_path.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("INTEGRATED WALKING SUMMARY")
print("=" * 60)

for name, value in report.items():

    print(f"{name}: {value}")

print("REPORT:", report_path)
print("BLEND:", blend_path)
print("INTEGRATED WALKING SUCCESS")
