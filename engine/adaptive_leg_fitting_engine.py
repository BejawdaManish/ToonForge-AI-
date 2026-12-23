import bpy
import sys
import hashlib

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from leg_geometry_engine import create_profile_leg

SOURCE = ROOT / "outputs/hand_fitting/upgraded"
OUTPUT = ROOT / "outputs/leg_fitting/upgraded"

CHARACTERS = (
    "athlete_01",
    "teacher_01",
    "student_01"
)


def checksum(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def world_points(obj):

    return [
        obj.matrix_world @ vertex.co
        for vertex in obj.data.vertices
    ]


def bounds(obj):

    points = world_points(obj)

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


def fit_leg(scene, character, side, actor=None):

    objects = scene.objects if actor is None else actor["objects"]

    original = objects.get(
        f"{side}_Leg"
    )

    shoe = objects.get(
        f"{side}_Shoe"
    )

    if original is None or shoe is None:
        raise RuntimeError(
            f"Missing leg geometry: {side}"
        )

    minimum, maximum = bounds(original)

    shoe_min, shoe_max = bounds(shoe)

    dimensions = maximum - minimum

    center = (minimum + maximum) * 0.5

    hip_z = maximum.z

    ankle_z = max(
        minimum.z,
        shoe_max.z - 0.025
    )

    total_length = hip_z - ankle_z

    base_radius = dimensions.x * 0.5

    if total_length <= 0 or base_radius <= 0:
        raise RuntimeError("Invalid leg dimensions")

    material = (
        original.data.materials[0]
        if original.data.materials
        else None
    )

    leg = create_profile_leg(
        character=character,
        side=side,
        total_length=total_length,
        base_radius=base_radius,
        material=material
    )

    origin = Vector((
        center.x,
        center.y,
        hip_z
    ))

    for obj in leg["objects"]:

        obj.location += origin

        if actor is not None:

            obj.name = f'{actor["actor_id"]}__{obj.name}'

            collection = actor["collection"]

            if collection not in obj.users_collection:
                collection.objects.link(obj)

            for old_collection in list(obj.users_collection):
                if old_collection != collection:
                    old_collection.objects.unlink(obj)

            obj["actor_id"] = actor["actor_id"]

        obj["advanced_leg"] = True
        obj["character_id"] = character

    bpy.context.view_layer.update()

    if actor is not None:
        for joint, obj in (
            ("Thigh", leg["thigh"]),
            ("Knee", leg["knee_mesh"]),
            ("Calf", leg["calf"])
        ):
            actor["objects"][f"{side}_{joint}"] = obj

    original.hide_render = True
    original.hide_set(True)

    leg["world_hip"] = origin.copy()

    leg["world_knee"] = (
        origin + Vector(leg["knee"])
    )

    leg["world_ankle"] = (
        origin + Vector(leg["ankle"])
    )

    print("LEG FIT:", character, side)
    print("PROFILE:", leg["profile"])
    print("LENGTH:", round(total_length, 6))
    print("HIP:", tuple(round(v, 4) for v in leg["world_hip"]))
    print("KNEE:", tuple(round(v, 4) for v in leg["world_knee"]))
    print("ANKLE:", tuple(round(v, 4) for v in leg["world_ankle"]))

    return leg


def main():

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    total_legs = 0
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

        legs = [
            fit_leg(scene, character, side)
            for side in ("Left", "Right")
        ]

        total_legs += len(legs)

        total_meshes += sum(
            len(leg["objects"])
            for leg in legs
        )

        bpy.context.view_layer.update()

        destination = OUTPUT / f"{character}.blend"

        bpy.ops.wm.save_as_mainfile(
            filepath=str(destination)
        )

        if checksum(source) != original_hash:
            raise RuntimeError(
                "Source character modified"
            )

        print("SOURCE UNCHANGED:", character)
        print("SAVED:", destination)

    print("=" * 60)
    print("ADAPTIVE LEG FITTING SUMMARY")
    print("=" * 60)
    print("CHARACTERS:", len(CHARACTERS))
    print("LEGS:", total_legs)
    print("LEG MESHES:", total_meshes)
    print("SOURCE FILES: UNCHANGED")
    print("ADAPTIVE LEG FITTING SUCCESS")


if __name__ == "__main__":
    main()
