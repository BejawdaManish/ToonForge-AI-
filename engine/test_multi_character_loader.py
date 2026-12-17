import bpy
import sys
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from multi_character_loader import load_character

OUTPUT = ROOT / "outputs/multi_character"

started = time.perf_counter()

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

specifications = [
    ("A", "gamer_01", 54),
    ("B", "doctor_01", 66),
    ("C", "student_01", 52),
    ("D", "gamer_01", 54)
]

actors = {}

snapshots = {}

isolation_checks = 0

for actor_id, character_id, expected_count in specifications:

    print("\n" + "=" * 60)

    actor = load_character(
        scene,
        actor_id,
        character_id
    )

    actors[actor_id] = actor

    assert len(actor["objects"]) == expected_count

    assert len(
        actor["collection"].objects
    ) == expected_count

    for name, obj in actor["objects"].items():

        assert obj.name == f"{actor_id}__{name}"

        assert obj["actor_id"] == actor_id

        assert obj["original_name"] == name

        assert obj.parent is None

        assert len(obj.users_collection) == 1

        assert obj.users_collection[0] == actor["collection"]

    # Ensure previously loaded actors remain unchanged.

    for name, matrix in snapshots.items():

        obj = scene.objects.get(name)

        if obj is None:
            raise RuntimeError(f"Actor object lost: {name}")

        error = max(
            abs(obj.matrix_world[r][c] - matrix[r][c])
            for r in range(4)
            for c in range(4)
        )

        if error > 0.0001:
            raise RuntimeError(
                f"Actor transform changed: {name}"
            )

        isolation_checks += 1

    for obj in actor["objects"].values():

        snapshots[obj.name] = obj.matrix_world.copy()

    print("STATUS: PASSED")

# Verify independent actor object identities.

all_objects = [
    obj
    for actor in actors.values()
    for obj in actor["objects"].values()
]

assert len(all_objects) == 226

assert len({
    obj.as_pointer() for obj in all_objects
}) == len(all_objects)

assert len({
    obj.name for obj in all_objects
}) == len(all_objects)

# Verify that loading the same template twice
# creates independent objects.

duplicate_checks = 0

for name, first in actors["A"]["objects"].items():

    second = actors["D"]["objects"][name]

    assert first != second

    original_first = first.location.copy()
    original_second = second.location.copy()

    try:

        first.location.x += 0.5

        bpy.context.view_layer.update()

        assert (
            second.location - original_second
        ).length < 0.0001

        duplicate_checks += 1

    finally:

        first.location = original_first

        bpy.context.view_layer.update()

# Verify no duplicated environment objects.

assert len(scene.objects) == 226

assert not any(
    obj.type in {"CAMERA", "LIGHT"}
    for obj in scene.objects
)

assert not any(
    obj.get("original_name") == "Ground"
    for obj in scene.objects
)

# Verify duplicate actor IDs are rejected.

try:

    load_character(scene, "A", "doctor_01")

except RuntimeError:

    print("DUPLICATE ACTOR REJECTION: PASSED")

else:

    raise RuntimeError("Duplicate actor ID accepted")

results = {
    "actors": len(actors),
    "unique_templates": 3,
    "geometry_objects": len(all_objects),
    "unique_names": len({
        obj.name for obj in all_objects
    }),
    "isolation_checks": isolation_checks,
    "duplicate_template_checks": duplicate_checks,
    "collections": len(scene.collection.children),
    "cameras": 0,
    "lights": 0,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

OUTPUT.mkdir(parents=True, exist_ok=True)

report = OUTPUT / "loader_report.json"

report.write_text(
    json.dumps(results, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("MULTI CHARACTER LOADER SUMMARY")
print("=" * 60)

for key, value in results.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE MULTI CHARACTER LOADER SUCCESS")
