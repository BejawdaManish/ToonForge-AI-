import sys
import bpy

sys.path.insert(0, "engine")

from multi_character_loader import load_character
from full_body_assembly_engine import assemble_full_body
from body_controller_engine import build_body_controllers
from production_turning_engine import ProductionTurningEngine

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

actor = load_character(
    scene,
    "A",
    "college_student_01"
)

assemble_full_body(scene, actor)

build_body_controllers(
    scene,
    actor["rig"],
    actor=actor
)

bpy.context.view_layer.update()

print("RIG KEYS:", list(actor["rig"].keys()))

engine = ProductionTurningEngine(
    actor,
    angle=90.0,
    duration=4.0
)

for key, value in engine.statistics().items():
    print(key.upper(), ":", value)

maximum_error = 0.0
maximum_penetration = 0.0
maximum_support_drift = 0.0

previous = None

for frame in range(121):

    result = engine.apply(frame / 30.0)

    maximum_error = max(
        maximum_error,
        result["maximum_target_error"]
    )

    maximum_penetration = max(
        maximum_penetration,
        result["maximum_penetration"]
    )

    current = {}

    for side in engine.SIDES:

        ankle = engine.pelvis.ik.joints[side]["Ankle"]

        planted = result["data"]["body"]["feet"][side]["planted"]

        current[side] = {
            "position": ankle.matrix_world.translation.copy(),
            "matrix": ankle.matrix_world.copy(),
            "planted": planted
        }

        if (
            previous is not None
            and planted
            and previous[side]["planted"]
        ):

            drift = (
                current[side]["position"]
                - previous[side]["position"]
            ).length

            maximum_support_drift = max(
                maximum_support_drift,
                drift
            )

            assert drift <= 0.0001

            assert engine.matrix_error(
                current[side]["matrix"],
                previous[side]["matrix"]
            ) <= 0.0001

    previous = current

    if frame % 30 == 0:
        print("TURNING FRAME:", frame, "/ 120")

print("=" * 60)
print("PHYSICAL TURNING SUMMARY")
print("=" * 60)
print("CHARACTER: college_student_01")
print("TURN_ANGLE: 90")
print("FRAME_CHECKS: 121")
print("MAXIMUM_TARGET_ERROR:", maximum_error)
print("MAXIMUM_PENETRATION:", maximum_penetration)
print("MAXIMUM_SUPPORT_DRIFT:", maximum_support_drift)
print("FAILED: 0")
print("TOONFORGE PHYSICAL TURNING SUCCESS")
