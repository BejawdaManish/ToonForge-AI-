import bpy
import re
import json
import math

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/characters/templates"

PIVOT_KEYS = (
    "head_pivot",
    "Left_shoulder_pivot",
    "Left_elbow_pivot",
    "Left_wrist_pivot",
    "Right_shoulder_pivot",
    "Right_elbow_pivot",
    "Right_wrist_pivot"
)

REQUIRED_OBJECTS = (
    "Head",
    "Body",
    "Mouth",
    "Tongue",
    "Left_Upper_Arm",
    "Left_Forearm",
    "Left_Hand",
    "Right_Upper_Arm",
    "Right_Forearm",
    "Right_Hand"
)


def load_character(scene, actor_id, character_id):

    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", actor_id):
        raise ValueError("Invalid actor ID")

    if not re.fullmatch(r"[A-Za-z0-9_]+", character_id):
        raise ValueError("Invalid character ID")

    collection_name = f"Actor_{actor_id}"
    prefix = f"{actor_id}__"

    if bpy.data.collections.get(collection_name):
        raise RuntimeError("Actor already exists")

    if any(o.name.startswith(prefix) for o in bpy.data.objects):
        raise RuntimeError("Actor namespace already exists")

    path = ASSETS / f"{character_id}.blend"

    if not path.exists():
        raise FileNotFoundError(path)

    existing_objects = {
        obj.as_pointer() for obj in bpy.data.objects
    }

    # Append the source scene and retain original object names.

    with bpy.data.libraries.load(
        str(path),
        link=False
    ) as (source, target):

        if len(source.scenes) != 1:
            raise RuntimeError("Expected one template scene")

        original_names = list(source.objects)

        target.scenes = list(source.scenes)


    source_scene = target.scenes[0]

    if source_scene is None:
        raise RuntimeError("Template scene loading failed")

    config = json.loads(
        source_scene["character_template"]
    )

    if config["id"] != character_id:
        raise RuntimeError("Character ID mismatch")

    metadata = {
        "character_id": character_id,
        "character_template": config
    }

    for key in PIVOT_KEYS:

        if key in source_scene:

            pivot = tuple(source_scene[key])

            if len(pivot) != 3 or not all(
                math.isfinite(v) for v in pivot
            ):
                raise RuntimeError(f"Invalid pivot: {key}")

            metadata[key] = pivot


    geometry = {}

    for obj in source_scene.objects:

        name = obj.name

        if name not in original_names:
            base = re.sub(r"\.[0-9]+$", "", name)

            if base in original_names:
                name = base

        if obj.type not in {"MESH", "CURVE"}:
            continue

        if name == "Ground":
            continue

        if obj.as_pointer() in existing_objects:
            raise RuntimeError("Unexpected shared object")

        if obj.parent is not None:
            raise RuntimeError(f"Unexpected parent: {name}")

        if obj.animation_data:
            raise RuntimeError(f"Unexpected animation: {name}")

        if name in geometry:
            raise RuntimeError(f"Duplicate geometry: {name}")

        geometry[name] = obj

    print("IMPORTED GEOMETRY:", len(geometry))
    print("HEAD FOUND:", "Head" in geometry)

    for name in REQUIRED_OBJECTS:

        if name not in geometry:
            raise RuntimeError(f"Missing geometry: {name}")

    collection = bpy.data.collections.new(
        collection_name
    )

    scene.collection.children.link(collection)

    original_matrices = {
        name: obj.matrix_basis.copy()
        for name, obj in geometry.items()
    }

    for name, obj in geometry.items():

        collection.objects.link(obj)

        for old_collection in list(obj.users_collection):

            if old_collection != collection:
                old_collection.objects.unlink(obj)

        obj.name = prefix + name

        if obj.name != prefix + name:
            raise RuntimeError("Namespace collision")

        obj.matrix_basis = original_matrices[name].copy()

        obj["actor_id"] = actor_id
        obj["original_name"] = name

    bpy.data.scenes.remove(source_scene)

    retained = {
        obj.as_pointer() for obj in geometry.values()
    }

    # Remove only objects imported by this operation
    # that are not part of the character.

    for obj in list(bpy.data.objects):

        pointer = obj.as_pointer()

        if pointer in existing_objects:
            continue

        if pointer in retained:
            continue

        bpy.data.objects.remove(obj, do_unlink=True)

    collection["actor_id"] = actor_id
    collection["character_id"] = character_id

    collection["character_template"] = json.dumps(
        config
    )

    for key in PIVOT_KEYS:

        if key in metadata:
            collection[key] = metadata[key]

    bpy.context.view_layer.update()

    maximum_error = 0.0

    for name, obj in geometry.items():

        before = original_matrices[name]
        after = obj.matrix_world

        error = max(
            abs(before[r][c] - after[r][c])
            for r in range(4)
            for c in range(4)
        )

        maximum_error = max(maximum_error, error)

        if error > 0.0001:
            raise RuntimeError(
                f"Geometry transform changed: {name}, error={error}"
            )

    print("ACTOR:", actor_id)
    print("CHARACTER:", character_id)
    print("COLLECTION:", collection.name)
    print("GEOMETRY:", len(geometry))
    print("PIVOTS:", sum(
        key in metadata for key in PIVOT_KEYS
    ))
    print("REST POSE ERROR:", maximum_error)

    return {
        "actor_id": actor_id,
        "character_id": character_id,
        "collection": collection,
        "objects": geometry,
        "metadata": metadata,
        "maximum_error": maximum_error
    }
