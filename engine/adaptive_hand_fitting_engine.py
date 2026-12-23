import bpy
import sys
import hashlib

from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from hand_geometry_engine import create_hand
from finger_controller_engine import FingerControllerEngine
from universal_controller_engine import build_controllers
from arm_joint_validation_engine import surface_distance

SOURCE = ROOT / "outputs/arm_fitting/upgraded"
OUTPUT = ROOT / "outputs/hand_fitting/upgraded"

OUTPUT.mkdir(parents=True, exist_ok=True)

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


def center(obj):

    points = world_points(obj)

    return sum(
        points, Vector((0, 0, 0))
    ) / len(points)


def fit_hand(scene, rig, side, actor=None):

    objects = scene.objects if actor is None else actor["objects"]

    original = objects[f"{side}_Hand"]
    forearm = objects[f"{side}_Forearm"]

    prefix = "" if actor is None else f'{actor["actor_id"]}__'

    wrist = rig["hands"][side]

    if not original.data.materials:
        raise RuntimeError("Missing hand material")

    material = original.data.materials[0]

    midpoint = center(original)

    axis = (
        midpoint - center(forearm)
    ).normalized()

    reference = Vector((0, -1, 0))

    radial_x = reference.cross(axis).normalized()
    radial_y = axis.cross(radial_x).normalized()

    rotation = Matrix((
        radial_x,
        radial_y,
        axis
    )).transposed()

    points = world_points(original)

    axial = [
        (point - midpoint).dot(axis)
        for point in points
    ]

    width = [
        (point - midpoint).dot(radial_x)
        for point in points
    ]

    original_length = max(axial) - min(axial)
    original_width = max(width) - min(width)

    size = min(
        original_length / 0.80,
        original_width / 0.44
    )

    if size <= 0.000001:
        raise RuntimeError("Invalid hand dimensions")

    hand = create_hand(
        f"{prefix}{side}_AdvancedHand",
        side=side,
        size=size,
        material=material
    )

    controller = FingerControllerEngine(hand)

    root = controller.root

    bpy.context.view_layer.update()

    # Align the proximal palm with the original
    # hand's wrist-facing boundary.

    proximal = midpoint + axis * min(axial)

    target = (
        proximal + axis * (0.20 * size)
    )

    root.matrix_world = (
        Matrix.Translation(target)
        @ rotation.to_4x4()
    )

    bpy.context.view_layer.update()

    controller.attach(root, wrist)

    controller.apply("relaxed")

    bpy.context.view_layer.update()

    gap, intersections = surface_distance(
        forearm,
        hand["palm"]
    )

    # Keep the original named hand as a hidden
    # compatibility reference in experimental assets.

    original.hide_render = True
    original.hide_set(True)

    print("HAND:", side)
    print("ORIGINAL LENGTH:", round(original_length, 6))
    print("ORIGINAL WIDTH:", round(original_width, 6))
    print("HAND SIZE:", round(size, 6))
    print("DIGITS:", len(hand["fingers"]))
    print("CONTROLLERS:", controller.statistics()["controllers"])
    print("WRIST GAP:", round(gap, 6))
    print("WRIST INTERSECTIONS:", intersections)

    if gap > 0.01:
        print("WRIST ALIGNMENT: REVIEW REQUIRED")
    else:
        print("WRIST ALIGNMENT: PASSED")

    if actor is not None:

        collection = actor["collection"]

        generated = [
            controller.root,
            *hand["objects"],
            *[
                joint["object"]
                for joints in controller.controllers.values()
                for joint in joints
            ]
        ]

        for obj in generated:

            if collection not in obj.users_collection:
                collection.objects.link(obj)

            for old_collection in list(obj.users_collection):

                if old_collection != collection:
                    old_collection.objects.unlink(obj)

            obj["actor_id"] = actor["actor_id"]
            obj["advanced_hand"] = True

    return controller, gap


def main():

    total_hands = 0
    total_controllers = 0
    review_required = 0

    for character in CHARACTERS:

        source = SOURCE / f"{character}.blend"

        original_hash = checksum(source)

        bpy.ops.wm.open_mainfile(
            filepath=str(source)
        )

        bpy.context.view_layer.update()

        scene = bpy.context.scene

        print("=" * 60)
        print("CHARACTER:", character)

        # Build the existing arm and wrist rig first.
        # New finger hierarchies are attached afterward.

        rig = build_controllers(scene)

        for side in ("Left", "Right"):

            controller, gap = fit_hand(
                scene, rig, side
            )

            total_hands += 1

            total_controllers += (
                controller.statistics()["controllers"]
            )

            if gap > 0.01:
                review_required += 1

        scene.render.engine = "BLENDER_EEVEE_NEXT"

        scene.render.resolution_x = 540
        scene.render.resolution_y = 960
        scene.render.resolution_percentage = 100

        scene.render.image_settings.file_format = "PNG"

        scene.render.filepath = str(
            OUTPUT / f"{character}.png"
        )

        bpy.ops.render.render(write_still=True)

        bpy.ops.wm.save_as_mainfile(
            filepath=str(
                OUTPUT / f"{character}.blend"
            )
        )

        if checksum(source) != original_hash:
            raise RuntimeError("Source asset changed")

        print("SOURCE ASSET: UNCHANGED")

    print("=" * 60)
    print("TOONFORGE ADAPTIVE HAND FITTING SUMMARY")
    print("=" * 60)
    print("CHARACTERS:", len(CHARACTERS))
    print("HANDS FITTED:", total_hands)
    print("FINGER CONTROLLERS:", total_controllers)
    print("WRISTS REQUIRING REVIEW:", review_required)

    print("TOONFORGE ADAPTIVE HAND FITTING COMPLETE")


if __name__ == "__main__":
    main()



def initialize_actor_hands(scene, actor):

    if "finger_rigs" in actor:
        return actor["finger_rigs"]

    rig = actor["rig"]

    finger_rigs = {}

    for side in ("Left", "Right"):

        controller, gap = fit_hand(
            scene,
            rig,
            side,
            actor=actor
        )

        if gap > 0.01:
            raise RuntimeError(
                f"Invalid wrist alignment: {side}"
            )

        finger_rigs[side] = controller

    actor["finger_rigs"] = finger_rigs

    print("ARTICULATED ACTOR:", actor["actor_id"])
    print("HANDS:", len(finger_rigs))
    print("FINGER CONTROLLERS:", sum(
        controller.statistics()["controllers"]
        for controller in finger_rigs.values()
    ))

    return finger_rigs
