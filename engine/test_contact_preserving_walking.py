import sys
import bpy

sys.path.insert(0, "engine")

from multi_character_loader import load_character
from full_body_assembly_engine import assemble_full_body
from body_controller_engine import build_body_controllers
from contact_preserving_walking_engine import ContactPreservingWalkingEngine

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

engine = ContactPreservingWalkingEngine(
    actor,
    duration=4.0
)

for key, value in engine.statistics().items():
    print(key.upper(), ":", value)

maximum_target_error = 0.0
maximum_penetration = 0.0
maximum_support_drift = 0.0

previous = {}

support_checks = 0

for frame in range(121):

    elapsed = frame / 30.0

    try:
        result = engine.apply(elapsed)
    except Exception as exc:

        tb = exc.__traceback__

        while tb is not None:

            if tb.tb_frame.f_code.co_name == "apply":

                print("APPLY FAILURE LINE:", tb.tb_lineno)

                for name, value in tb.tb_frame.f_locals.items():

                    if isinstance(value, (int, float, str, bool)):
                        print("LOCAL:", name, "=", value)

            tb = tb.tb_next

        data = engine.evaluate(elapsed)

        print("FAILED FRAME:", frame)
        print("ELAPSED:", elapsed)
        print("TRANSITION:", data["transition"])

        for side in engine.SIDES:

            target = data["targets"][side]

            expected = data["walking"]["feet"][side]["lift_height"]

            predicted = min(
                (target @ point).z
                for point in engine.sole_points[side]
            ) - engine.ground_height

            print("SIDE:", side)
            print("EXPECTED CLEARANCE:", expected)
            print("TARGET CLEARANCE:", predicted)
            print("TARGET POSITION:", tuple(target.translation))

        raise

    data = engine.evaluate(elapsed)

    maximum_target_error = max(
        maximum_target_error,
        result["maximum_target_error"]
    )

    maximum_penetration = max(
        maximum_penetration,
        result["maximum_penetration"]
    )

    planted_count = 0

    for side in engine.SIDES:

        foot = data["walking"]["feet"][side]

        planted = foot["planted"]

        ankle = engine.pelvis.ik.joints[side]["Ankle"]

        position = ankle.matrix_world.translation.copy()

        if planted:

            planted_count += 1

            if side in previous and previous[side]["planted"]:

                drift = (
                    position - previous[side]["position"]
                ).length

                maximum_support_drift = max(
                    maximum_support_drift,
                    drift
                )

                assert drift <= 0.0001

                support_checks += 1

        previous[side] = {
            "position": position,
            "planted": planted
        }

    assert planted_count >= 1

    if frame in (0, 120):

        assert planted_count == 2

        assert data["transition"]["standing"]

        assert data["body"]["translation"] == (
            0.0, 0.0, 0.0
        )

    if frame % 30 == 0:
        print("FRAME:", frame, "/ 120")

print("=" * 60)
print("CONTACT PRESERVING WALKING SUMMARY")
print("=" * 60)
print("FRAME_CHECKS: 121")
print("SUPPORT_CHECKS:", support_checks)
print("MAXIMUM_TARGET_ERROR:", maximum_target_error)
print("MAXIMUM_PENETRATION:", maximum_penetration)
print("MAXIMUM_SUPPORT_DRIFT:", maximum_support_drift)
print("FAILED: 0")
print("TOONFORGE CONTACT PRESERVING WALKING SUCCESS")
