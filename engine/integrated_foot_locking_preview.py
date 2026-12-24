import bpy
import sys
import os
import math
import json

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT / "engine"))

os.environ["TOONFORGE_ADVANCED_BODY"] = "1"

from multi_character_loader import load_character
from full_body_assembly_engine import assemble_full_body
from body_controller_engine import build_body_controllers
from ground_detection_engine import GroundDetectionEngine
from foot_contact_engine import FootContactEngine
from foot_locking_engine import FootLockingEngine
from ground_penetration_engine import GroundPenetrationEngine
from ik_pelvis_compensation_engine import IKPelvisCompensationEngine

CHARACTER = os.environ.get(
    "TOONFORGE_FOOT_LOCK_CHARACTER",
    "college_student_01"
)

FPS = 30
FRAMES = 360
TOLERANCE = 0.0001

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = FRAMES

actor = load_character(scene, "A", CHARACTER)

assemble_full_body(scene, actor)

build_body_controllers(
    scene,
    actor["rig"],
    actor=actor
)

bpy.context.view_layer.update()

# Establish the ground from the initial sole geometry.

depsgraph = bpy.context.evaluated_depsgraph_get()

ground_height = min(
    (obj.matrix_world @ vertex.co).z
    for side in ("Left", "Right")
    for obj in [
        actor["objects"][
            f"{side}_Advanced_Sole"
        ].evaluated_get(depsgraph)
    ]
    for vertex in obj.data.vertices
)

ground = GroundDetectionEngine(
    ground_height=ground_height
)

contact = FootContactEngine(actor, ground)
locking = FootLockingEngine(actor)
penetration = GroundPenetrationEngine(actor, ground)
pelvis = IKPelvisCompensationEngine(actor)

baseline = pelvis.capture_baseline()

root = actor["rig"]["root"]
root_matrix = root.matrix_world.copy()

initial_contact = contact.evaluate()

assert initial_contact["contact_count"] == 2

initial_lock = locking.evaluate(initial_contact)

assert initial_lock["locked_count"] == 2

targets = {
    side: locking.get_target(side)
    for side in ("Left", "Right")
}

# Correct initial targets if necessary.

for side in targets:

    result = penetration.correct_target(
        side, targets[side]
    )

    targets[side] = result["target"]

controllers = [
    pelvis.upper_pelvis,
    pelvis.lower_pelvis
]

for joints in pelvis.ik.joints.values():
    controllers.extend(joints.values())

modified = set(controllers)

protected = {
    obj: obj.matrix_basis.copy()
    for obj in actor["collection"].objects
    if obj not in modified
}

rest = {
    obj: obj.matrix_basis.copy()
    for obj in controllers
}

maximum_target_error = 0.0
maximum_penetration = 0.0
maximum_length_error = 0.0
maximum_root_error = 0.0
maximum_protected_error = 0.0
maximum_playback_error = 0.0
maximum_body_motion = 0.0

contact_checks = 0
lock_checks = 0
keyframes = 0
playback_checks = 0

expected = {}


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


for frame in range(1, FRAMES + 1):

    scene.frame_set(frame)

    for obj, matrix in rest.items():
        obj.matrix_basis = matrix.copy()

    bpy.context.view_layer.update()

    time = (frame - 1) / FPS

    phase = 2.0 * math.pi * time / 6.0

    # Deliberate body movement with planted feet.

    motion = Vector((
        0.08 * math.sin(phase),
        0.035 * math.sin(phase * 2.0),
        -0.025 - 0.015 * (
            1.0 - math.cos(phase)
        )
    ))

    maximum_body_motion = max(
        maximum_body_motion,
        motion.length
    )

    animated_baseline = {
        "upper": (
            baseline["upper"]
            + pelvis.local_offset(
                pelvis.upper_pelvis, motion
            )
        ),
        "lower": (
            baseline["lower"]
            + pelvis.local_offset(
                pelvis.lower_pelvis, motion
            )
        )
    }

    result = pelvis.apply(
        targets,
        animated_baseline,
        dt=1.0 / FPS,
        immediate=True
    )

    assert result["all_targets_reached"], result

    maximum_target_error = max(
        maximum_target_error,
        result["maximum_target_error"]
    )

    for leg in result["legs"].values():

        maximum_length_error = max(
            maximum_length_error,
            leg["upper_length_error"],
            leg["lower_length_error"]
        )

        assert leg["rotation_error"] <= 0.001

    contacts = contact.evaluate()

    assert contacts["contact_count"] == 2, contacts

    contact_checks += 2

    locks = locking.evaluate(
        contacts,
        intended_planted={
            "Left": True,
            "Right": True
        }
    )

    assert locks["locked_count"] == 2

    for side in targets:

        ankle = pelvis.ik.joints[side]["Ankle"]

        error = (
            ankle.matrix_world.translation
            - targets[side].translation
        ).length

        assert error <= TOLERANCE

        lock_checks += 1

    ground_result = penetration.evaluate()

    assert not ground_result["unsupported_feet"]

    depth = ground_result["maximum_penetration"]

    maximum_penetration = max(
        maximum_penetration, depth
    )

    assert depth <= TOLERANCE, ground_result

    root_error = matrix_error(
        root_matrix, root.matrix_world
    )

    maximum_root_error = max(
        maximum_root_error, root_error
    )

    assert root_error <= TOLERANCE

    for obj, original in protected.items():

        error = matrix_error(
            original, obj.matrix_basis
        )

        maximum_protected_error = max(
            maximum_protected_error, error
        )

        assert error <= TOLERANCE, obj.name

    expected[frame] = {}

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

        expected[frame][obj] = (
            obj.matrix_basis.copy()
        )

    if frame % 60 == 0:

        print(
            "FRAME:", frame,
            "LOCKED:", locks["locked_count"],
            "CONTACTS:", contacts["contact_count"],
            "PENETRATION:", depth
        )

# Verify animation playback.

for frame in range(1, FRAMES + 1):

    scene.frame_set(frame)

    bpy.context.view_layer.update()

    for obj, matrix in expected[frame].items():

        error = matrix_error(
            matrix, obj.matrix_basis
        )

        maximum_playback_error = max(
            maximum_playback_error, error
        )

        assert error <= TOLERANCE

        playback_checks += 1

    assert matrix_error(
        root_matrix, root.matrix_world
    ) <= TOLERANCE

    for side, target in targets.items():

        ankle = pelvis.ik.joints[side]["Ankle"]

        assert (
            ankle.matrix_world.translation
            - target.translation
        ).length <= TOLERANCE

    ground_result = penetration.evaluate()

    assert not ground_result["unsupported_feet"]

    assert (
        ground_result["maximum_penetration"]
        <= TOLERANCE
    )

assert maximum_body_motion > 0.05

# Add a visible floor for the preview.

scene.frame_set(1)

bpy.ops.mesh.primitive_plane_add(
    size=12.0,
    location=(0, 0, ground_height)
)

floor = bpy.context.object
floor.name = "TF_Foot_Locking_Ground"

material = bpy.data.materials.new(
    "TF_Preview_Ground"
)

material.diffuse_color = (
    0.24, 0.28, 0.32, 1.0
)

floor.data.materials.append(material)

bpy.ops.object.select_all(action="DESELECT")

for obj in scene.objects:

    if obj.type == "EMPTY":
        obj.hide_set(True)

for screen in bpy.data.screens:

    for area in screen.areas:

        if area.type == "VIEW_3D":

            area.spaces.active.overlay.show_overlays = False

            area.spaces.active.shading.color_type = "MATERIAL"

output = ROOT / "outputs" / "foot_locking"
output.mkdir(parents=True, exist_ok=True)

blend_path = output / f"{CHARACTER}_foot_locking.blend"

report = {
    "CHARACTER": CHARACTER,
    "FRAMES": FRAMES,
    "FPS": FPS,
    "DURATION": FRAMES / FPS,
    "CONTACT_CHECKS": contact_checks,
    "LOCK_CHECKS": lock_checks,
    "LOCK_ACQUISITIONS": locking.acquisitions,
    "LOCK_RELEASES": locking.releases,
    "KEYFRAMES": keyframes,
    "PLAYBACK_CHECKS": playback_checks,
    "MAXIMUM_BODY_MOTION": maximum_body_motion,
    "MAXIMUM_TARGET_ERROR": maximum_target_error,
    "MAXIMUM_PENETRATION": maximum_penetration,
    "MAXIMUM_LENGTH_ERROR": maximum_length_error,
    "MAXIMUM_ROOT_ERROR": maximum_root_error,
    "MAXIMUM_PROTECTED_ERROR": maximum_protected_error,
    "MAXIMUM_PLAYBACK_ERROR": maximum_playback_error,
    "FAILED": 0
}

report_path = output / f"{CHARACTER}_foot_locking_report.json"

report_path.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

bpy.ops.wm.save_as_mainfile(
    filepath=str(blend_path)
)

print("=" * 60)
print("INTEGRATED FOOT LOCKING SUMMARY")
print("=" * 60)

for name, value in report.items():
    print(f"{name}: {value}")

print("REPORT:", report_path)
print("BLEND:", blend_path)
print("INTEGRATED FOOT LOCKING SUCCESS")
