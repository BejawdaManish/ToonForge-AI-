import bpy
import sys
import hashlib

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from footwear_geometry_engine import (
    create_character_footwear
)

SOURCE = ROOT / "outputs/leg_fitting/upgraded"
OUTPUT = ROOT / "outputs/footwear_fitting/upgraded"

CHARACTERS = (
    "athlete_01",
    "teacher_01",
    "student_01"
)


def checksum(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def bounds(obj):

    depsgraph = bpy.context.evaluated_depsgraph_get()

    evaluated = obj.evaluated_get(depsgraph)

    points = [
        evaluated.matrix_world @ v.co
        for v in evaluated.data.vertices
    ]

    minimum = Vector((
        min(p.x for p in points),
        min(p.y for p in points),
        min(p.z for p in points)
    ))

    maximum = Vector((
        max(p.x for p in points),
        max(p.y for p in points),
        max(p.z for p in points)
    ))

    return minimum, maximum


def material_of(obj):

    return (
        obj.data.materials[0]
        if obj.data.materials
        else None
    )


def attach(obj, parent):

    if parent is None:
        return

    bpy.context.view_layer.update()

    world = obj.matrix_world.copy()

    obj.parent = parent

    obj.matrix_parent_inverse = (
        parent.matrix_world.inverted()
    )

    obj.matrix_world = world

    bpy.context.view_layer.update()


def fit_footwear(scene, character, side, actor=None):

    objects = scene.objects if actor is None else actor["objects"]

    original = objects.get(f"{side}_Shoe")
    original_sole = objects.get(f"{side}_Shoe_Sole")
    calf = objects.get(f"{side}_Calf")

    if any(o is None for o in (
        original, original_sole, calf
    )):
        raise RuntimeError(
            f"Missing footwear geometry: {side}"
        )

    minimum, maximum = bounds(original)

    sole_min, sole_max = bounds(original_sole)

    calf_min, calf_max = bounds(calf)

    dimensions = maximum - minimum

    center = (minimum + maximum) * 0.5

    ground_z = sole_min.z

    footwear = create_character_footwear(
        character=character,
        side=side,
        length=dimensions.y,
        width=dimensions.x,
        height=dimensions.z,
        upper_material=material_of(original),
        sole_material=material_of(original_sole)
    )

    origin = Vector((
        center.x,
        center.y,
        ground_z
    ))

    for obj in footwear["objects"]:

        obj.location += origin

        obj["advanced_footwear"] = True

        if actor is not None:

            obj.name = f'{actor["actor_id"]}__{obj.name}'

            collection = actor["collection"]

            if collection not in obj.users_collection:
                collection.objects.link(obj)

            for old_collection in list(obj.users_collection):
                if old_collection != collection:
                    old_collection.objects.unlink(obj)

            obj["actor_id"] = actor["actor_id"]

    bpy.context.view_layer.update()

    upper = footwear["upper"]
    sole = footwear["sole"]

    new_sole_min, new_sole_max = bounds(sole)

    correction = ground_z - new_sole_min.z

    for obj in footwear["objects"]:

        obj.location.z += correction

    bpy.context.view_layer.update()

    upper_min, upper_max = bounds(upper)

    # Preserve vertical ankle coverage.
    required_top = calf_min.z + 0.025

    if upper_max.z < required_top:

        current_height = upper_max.z - upper_min.z

        required_height = required_top - upper_min.z

        upper.scale.z *= (
            required_height / current_height
        )

    bpy.context.view_layer.update()

    parent = original.parent

    for obj in footwear["objects"]:

        attach(obj, parent)

    original.hide_render = True
    original.hide_set(True)

    original_sole.hide_render = True
    original_sole.hide_set(True)

    bpy.context.view_layer.update()

    final_min, final_max = bounds(sole)

    ground_error = abs(final_min.z - ground_z)

    if ground_error > 0.001:

        raise RuntimeError(
            f"Ground alignment failed: {side}"
        )

    print("FOOTWEAR:", character, side)
    print("STYLE:", footwear["style"])
    print("GROUND ERROR:", round(ground_error, 8))

    if actor is not None:

        objects[f"{side}_Advanced_Shoe"] = upper
        objects[f"{side}_Advanced_Sole"] = sole

    return footwear


def main():

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    total_shoes = 0
    total_meshes = 0

    for character in CHARACTERS:

        source = SOURCE / f"{character}.blend"

        if not source.is_file():
            raise FileNotFoundError(source)

        original_hash = checksum(source)

        bpy.ops.wm.open_mainfile(
            filepath=str(source)
        )

        scene = bpy.context.scene

        footwear = [
            fit_footwear(scene, character, side)
            for side in ("Left", "Right")
        ]

        total_shoes += len(footwear)

        total_meshes += sum(
            len(f["objects"]) for f in footwear
        )

        destination = OUTPUT / f"{character}.blend"

        bpy.ops.wm.save_as_mainfile(
            filepath=str(destination)
        )

        if checksum(source) != original_hash:
            raise RuntimeError("Source modified")

        print("SOURCE UNCHANGED:", character)
        print("SAVED:", destination)

    print("=" * 60)
    print("ADAPTIVE FOOTWEAR FITTING SUMMARY")
    print("=" * 60)
    print("CHARACTERS:", len(CHARACTERS))
    print("SHOES:", total_shoes)
    print("FOOTWEAR MESHES:", total_meshes)
    print("SOURCE FILES: UNCHANGED")
    print("ADAPTIVE FOOTWEAR FITTING SUCCESS")


if __name__ == "__main__":
    main()
