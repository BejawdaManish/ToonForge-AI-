import bpy
import sys
import json
import math
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from multi_character_loader import load_character

from multi_character_controller_engine import (
    build_actor_controllers
)

from multi_character_positioning_engine import (
    arrange_line
)

from body_controller_engine import (
    build_body_controllers,
    matrix_error
)

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

TOLERANCE = 0.0001

start = time.perf_counter()

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

actors = []

for actor_id, character_id in [
    ("A", "gamer_01"),
    ("B", "doctor_01"),
    ("C", "teacher_01")
]:

    actor = load_character(
        scene,
        actor_id,
        character_id
    )

    build_actor_controllers(scene, actor)

    build_body_controllers(
        scene,
        actor["rig"],
        actor=actor
    )

    assert len(actor["controllers"]) == 16

    actors.append(actor)

arrange_line(actors, gap=1.0)

bpy.context.view_layer.update()


def snapshot(actor):

    return {
        obj.name: obj.matrix_world.copy()
        for obj in actor["collection"].objects
    }


baseline = {
    actor["actor_id"]: snapshot(actor)
    for actor in actors
}

movement_checks = 0
isolation_checks = 0
stationary_checks = 0
restore_checks = 0
hierarchy_checks = 0

for actor in actors:

    actor_id = actor["actor_id"]

    rig = actor["rig"]

    torso = rig["torso"]
    pelvis = rig["pelvis"]
    root = rig["root"]

    assert torso.parent == pelvis
    assert pelvis.parent == root
    assert rig["head"].parent == torso

    for shoulder in rig["arms"].values():
        assert shoulder.parent == torso

    hierarchy_checks += 5

    for controller in rig["body_controls"]:

        assert controller.get("actor_id") == actor_id

        assert controller.name in actor["collection"].objects

        hierarchy_checks += 2

    objects = {
        obj.name: obj
        for obj in rig["objects"]
    }

    groups = rig["body_groups"]

    print("\nTESTING ACTOR:", actor_id)

    for controller in (torso, pelvis):

        for axis in range(3):

            for angle in (-5, 5, 10):

                controller.rotation_euler = (0, 0, 0)

                controller.rotation_euler[axis] = (
                    math.radians(angle)
                )

                bpy.context.view_layer.update()

                moving = (
                    groups["head"]
                    + groups["arms"]
                    + groups["torso"]
                )

                stationary = list(
                    groups["lower_body"]
                )

                if controller == pelvis:
                    moving += groups["pelvis"]
                else:
                    stationary += groups["pelvis"]

                for name in moving:

                    error = matrix_error(
                        baseline[actor_id][name],
                        objects[name].matrix_world
                    )

                    assert error > TOLERANCE, name

                    movement_checks += 1

                for name in stationary:

                    error = matrix_error(
                        baseline[actor_id][name],
                        objects[name].matrix_world
                    )

                    assert error <= TOLERANCE, name

                    stationary_checks += 1

                assert matrix_error(
                    baseline[actor_id][root.name],
                    root.matrix_world
                ) <= TOLERANCE

                for other in actors:

                    other_id = other["actor_id"]

                    if other_id == actor_id:
                        continue

                    for obj in other["collection"].objects:

                        error = matrix_error(
                            baseline[other_id][obj.name],
                            obj.matrix_world
                        )

                        assert error <= TOLERANCE, (
                            f"Cross-character movement: "
                            f"{obj.name}"
                        )

                        isolation_checks += 1

                controller.rotation_euler = (0, 0, 0)

                bpy.context.view_layer.update()

    for obj in actor["collection"].objects:

        error = matrix_error(
            baseline[actor_id][obj.name],
            obj.matrix_world
        )

        assert error <= TOLERANCE, obj.name

        restore_checks += 1

    print("TORSO MOVEMENT: PASSED")
    print("PELVIS MOVEMENT: PASSED")
    print("LOWER BODY ISOLATION: PASSED")
    print("CROSS CHARACTER ISOLATION: PASSED")
    print("RESTORATION: PASSED")

summary = {
    "actors": len(actors),
    "controllers": sum(
        len(actor["controllers"])
        for actor in actors
    ),
    "body_controllers": 6,
    "geometry": sum(
        len(actor["objects"])
        for actor in actors
    ),
    "hierarchy_checks": hierarchy_checks,
    "movement_checks": movement_checks,
    "stationary_checks": stationary_checks,
    "isolation_checks": isolation_checks,
    "restore_checks": restore_checks,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

path = OUTPUT / "multi_character_body_report.json"

path.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("MULTI CHARACTER BODY CONTROLLER SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE MULTI CHARACTER BODY SUCCESS")
