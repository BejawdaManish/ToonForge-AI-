
import bpy
import sys

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from animated_root_translation_engine import (
    translate_animated_root_x
)

from locomotion_trajectory_engine import (
    measure_locomotion_trajectories
)

blend = (
    ROOT / "outputs" /
    "personality_full_movement" /
    "personality_full_movement.blend"
)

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

    actors.append({
        "actor_id": aid,
        "rig": {"root": root},
        "objects": objects
    })


def capture_animation():

    snapshots = {}

    for frame in range(
        scene.frame_start,
        scene.frame_end + 1
    ):

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        for actor in actors:

            aid = actor["actor_id"]
            root = actor["rig"]["root"]

            objects = [root] + list(
                root.children_recursive
            )

            for obj in objects:

                snapshots[(aid, frame, obj.name)] = {
                    "world": obj.matrix_world.copy(),
                    "local": obj.matrix_basis.copy(),
                    "is_root": obj == root
                }

    return snapshots


before = capture_animation()

original = measure_locomotion_trajectories(
    scene, actors
)

offsets = {
    "A": -0.15,
    "B": 0.15
}

translated = 0

for actor in actors:

    aid = actor["actor_id"]

    result = translate_animated_root_x(
        scene,
        actor["rig"]["root"],
        offsets[aid]
    )

    translated += result[
        "translated_keyframes"
    ]

after = capture_animation()

corrected = measure_locomotion_trajectories(
    scene, actors
)

assert before.keys() == after.keys()

maximum_world_error = 0.0
maximum_local_error = 0.0
maximum_bounds_error = 0.0

for key, previous in before.items():

    aid, frame, name = key

    current = after[key]

    expected = previous["world"].copy()

    expected.translation.x += offsets[aid]

    world_error = max(
        abs(
            current["world"][r][c]
            - expected[r][c]
        )
        for r in range(4)
        for c in range(4)
    )

    maximum_world_error = max(
        maximum_world_error,
        world_error
    )

    assert world_error <= 0.0001, key

    if not previous["is_root"]:

        local_error = max(
            abs(
                current["local"][r][c]
                - previous["local"][r][c]
            )
            for r in range(4)
            for c in range(4)
        )

        maximum_local_error = max(
            maximum_local_error,
            local_error
        )

        assert local_error <= 0.0001, key

bounds_checks = 0

for aid, frames in original.items():

    for frame, old in frames.items():

        new = corrected[aid][frame]

        for axis in ("x", "y", "z"):

            delta = (
                offsets[aid]
                if axis == "x"
                else 0.0
            )

            for side in ("minimum", "maximum"):

                key = f"{side}_{axis}"

                error = abs(
                    new[key] - old[key] - delta
                )

                maximum_bounds_error = max(
                    maximum_bounds_error,
                    error
                )

                assert error <= 0.0001

                bounds_checks += 1

assert translated == 948

print("=" * 60)
print("ANIMATED ROOT TRANSLATION SUMMARY")
print("=" * 60)

print("ACTORS:", len(actors))
print("TRANSLATED KEYFRAMES:", translated)
print("TRANSFORM CHECKS:", len(before))
print("BOUNDS CHECKS:", bounds_checks)

print(
    "MAXIMUM WORLD ERROR:",
    maximum_world_error
)

print(
    "MAXIMUM LOCAL ERROR:",
    maximum_local_error
)

print(
    "MAXIMUM BOUNDS ERROR:",
    maximum_bounds_error
)

print("FAILED: 0")
print("ANIMATED ROOT TRANSLATION SUCCESS")
