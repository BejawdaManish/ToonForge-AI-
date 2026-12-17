import bpy
import sys
import json
import time
import math

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from multi_character_loader import load_character

from multi_character_controller_engine import (
    build_actor_controllers
)

from universal_facial_engine import (
    apply_expression,
    EMOTIONS,
    NEUTRAL
)

from universal_lipsync_engine import (
    apply_mouth,
    matrix_error
)

OUTPUT = ROOT / "outputs/multi_character"

TOLERANCE = 0.0001

started = time.perf_counter()

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

specifications = [
    ("A", "gamer_01"),
    ("B", "doctor_01"),
    ("C", "student_01"),
    ("D", "gamer_01")
]

actors = {}

for actor_id, character_id in specifications:

    print("\n" + "=" * 60)

    actor = load_character(
        scene,
        actor_id,
        character_id
    )

    build_actor_controllers(scene, actor)

    actors[actor_id] = actor

    assert len(actor["controllers"]) == 14

    print("RIG STATUS: PASSED")

# Verify unique controller identities.

controllers = [
    controller
    for actor in actors.values()
    for controller in actor["controllers"]
]

assert len(controllers) == 56

assert len({
    obj.as_pointer() for obj in controllers
}) == 56

assert len({
    obj.name for obj in controllers
}) == 56

assert len(scene.objects) == 282

hierarchy_checks = 0

for actor_id, actor in actors.items():

    rig = actor["rig"]
    face = actor["face"]
    mouth = actor["mouth_rig"]

    assert rig["head"].parent == rig["root"]

    hierarchy_checks += 1

    for side in ("Left", "Right"):

        assert rig["arms"][side].parent == rig["root"]

        assert rig["elbows"][side].parent == rig["arms"][side]

        assert rig["hands"][side].parent == rig["elbows"][side]

        assert face["eyes"][side]["controller"].parent == rig["head"]

        assert face["brows"][side]["controller"].parent == rig["head"]

        hierarchy_checks += 5

    assert mouth["controller"].parent == rig["head"]

    assert mouth["tongue_controller"].parent == mouth["controller"]

    hierarchy_checks += 2

    for obj in actor["collection"].objects:

        assert obj.name.startswith(actor_id + "__")

        assert obj.get("actor_id") == actor_id

        assert len(obj.users_collection) == 1

        assert obj.users_collection[0] == actor["collection"]

        if obj.parent is not None:

            assert obj.parent.get("actor_id") == actor_id

# Independent movement testing.

isolation_checks = 0
movement_tests = 0
restore_checks = 0

for actor_id, actor in actors.items():

    rig = actor["rig"]
    face = actor["face"]
    mouth = actor["mouth_rig"]

    root = rig["root"]
    head = rig["head"]
    shoulder = rig["arms"]["Left"]

    tests = [
        "root",
        "head",
        "shoulder",
        "facial",
        "mouth"
    ]

    for test in tests:

        bpy.context.view_layer.update()

        protected = {
            obj.name: obj.matrix_world.copy()
            for other_id, other in actors.items()
            if other_id != actor_id
            for obj in other["collection"].objects
        }

        own_before = {
            obj.name: obj.matrix_world.copy()
            for obj in actor["objects"].values()
        }

        root_location = root.location.copy()
        head_rotation = head.rotation_euler.copy()
        arm_rotation = shoulder.rotation_euler.copy()

        try:

            if test == "root":

                root.location.x += 2.0

            elif test == "head":

                head.rotation_euler.y += math.radians(15)

            elif test == "shoulder":

                shoulder.rotation_euler.y += math.radians(25)

            elif test == "facial":

                apply_expression(
                    face,
                    EMOTIONS["happy"],
                    blink=0.2
                )

            elif test == "mouth":

                apply_mouth(
                    mouth,
                    width=1.2,
                    opening=1.5
                )

            bpy.context.view_layer.update()

            # Verify actual actor geometry moved.

            movement = max(
                matrix_error(
                    own_before[obj.name],
                    obj.matrix_world
                )
                for obj in actor["objects"].values()
            )

            if movement <= TOLERANCE:

                raise RuntimeError(
                    f"No movement: {actor_id} {test}"
                )

            # Verify other actors remain unchanged.

            for name, before in protected.items():

                obj = scene.objects[name]

                error = matrix_error(
                    before,
                    obj.matrix_world
                )

                if error > TOLERANCE:

                    raise RuntimeError(
                        f"Isolation failed: {name}: {error}"
                    )

                isolation_checks += 1

            movement_tests += 1

            print(
                "MOVEMENT PASSED:",
                actor_id,
                test
            )

        finally:

            root.location = root_location
            head.rotation_euler = head_rotation
            shoulder.rotation_euler = arm_rotation

            apply_expression(face, NEUTRAL)
            apply_mouth(mouth)

            bpy.context.view_layer.update()

        for name, before in own_before.items():

            error = matrix_error(
                before,
                scene.objects[name].matrix_world
            )

            if error > TOLERANCE:

                raise RuntimeError(
                    f"Restore failed: {name}: {error}"
                )

            restore_checks += 1

results = {
    "actors": len(actors),
    "geometry_objects": 226,
    "controllers": len(controllers),
    "scene_objects": len(scene.objects),
    "hierarchy_checks": hierarchy_checks,
    "movement_tests": movement_tests,
    "isolation_checks": isolation_checks,
    "restore_checks": restore_checks,
    "maximum_rest_error": max(
        actor["rig_rest_error"]
        for actor in actors.values()
    ),
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started,
        3
    )
}

OUTPUT.mkdir(parents=True, exist_ok=True)

report = OUTPUT / "controller_report.json"

report.write_text(
    json.dumps(results, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("MULTI CHARACTER CONTROLLER SUMMARY")
print("=" * 60)

for key, value in results.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE MULTI CHARACTER CONTROLLER SUCCESS")
