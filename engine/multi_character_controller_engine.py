import bpy
from types import SimpleNamespace

from universal_controller_engine import (
    get_pivot,
    attach,
    create_controller
)

from universal_facial_engine import geometry_center

from universal_lipsync_engine import (
    world_dimensions,
    matrix_error
)

SIDES = ("Left", "Right")
TOLERANCE = 0.0001


def build_actor_controllers(scene, actor):

    actor_id = actor["actor_id"]
    objects = actor["objects"]
    collection = actor["collection"]

    prefix = actor_id + "__"

    if actor.get("rig"):
        raise RuntimeError("Actor already rigged")

    bpy.context.view_layer.update()

    original = {
        name: obj.matrix_world.copy()
        for name, obj in objects.items()
    }

    controls = []

    # Actor-specific controller creation.

    def create(name, position, parent=None, size=0.15):

        controller = create_controller(
            scene,
            prefix + name,
            position,
            parent,
            size=size
        )

        collection.objects.link(controller)

        for old in list(controller.users_collection):

            if old != collection:
                old.objects.unlink(controller)

        controller["actor_id"] = actor_id

        controls.append(controller)

        bpy.context.view_layer.update()

        return controller

    # Preserve existing pivot calculation.

    def pivot(key, default):

        return get_pivot(
            collection,
            key,
            default
        )

    # Root and head controllers.

    root = create(
        "Root_Controller",
        (0, 0, 0),
        size=0.35
    )

    head = create(
        "Head_Motion_Controller",
        pivot("head_pivot", (0, 0, 2.65)),
        root,
        size=0.25
    )

    arms = {}
    elbows = {}
    hands = {}

    attached = set()

    # Independent arm hierarchies.

    for side, sign in [
        ("Left", -1),
        ("Right", 1)
    ]:

        arms[side] = create(
            f"Gesture_{side}_Shoulder",
            pivot(
                f"{side}_shoulder_pivot",
                (sign * 0.4, 0, 2.3)
            ),
            root
        )

        elbows[side] = create(
            f"Gesture_{side}_Elbow",
            pivot(
                f"{side}_elbow_pivot",
                (sign * 0.85, 0, 1.85)
            ),
            arms[side]
        )

        hands[side] = create(
            f"Gesture_{side}_Wrist",
            pivot(
                f"{side}_wrist_pivot",
                (sign * 0.7, 0, 1.45)
            ),
            elbows[side]
        )

        for suffix, controller in [
            ("Upper_Arm", arms[side]),
            ("Forearm", elbows[side]),
            ("Hand", hands[side])
        ]:

            name = f"{side}_{suffix}"

            attach(objects[name], controller)

            attached.add(name)

    # Attach body and head geometry.

    for name, obj in objects.items():

        if name in attached:
            continue

        is_head = (
            name == "Head"
            or name.startswith("Head_")
            or name.startswith("Left_Eye")
            or name.startswith("Right_Eye")
            or name in {
                "Left_Pupil",
                "Right_Pupil",
                "Mouth",
                "Tongue"
            }
        )

        attach(
            obj,
            head if is_head else root
        )

    rig = {
        "root": root,
        "head": head,
        "arms": arms,
        "elbows": elbows,
        "hands": hands,
        "controls": list(controls),
        "objects": list(objects.values())
    }

    # Independent facial controllers.

    eyes = {}
    brows = {}

    for side in SIDES:

        eye_names = [
            f"{side}_Eye",
            f"{side}_Eye_White",
            f"{side}_Eye_Iris",
            f"{side}_Pupil",
            f"{side}_Eye_Highlight"
        ]

        brow_name = f"Head_{side}_Eyebrow"

        eye = objects[eye_names[0]]

        eye_control = create(
            f"Face_{side}_Eye_Controller",
            geometry_center(eye),
            head,
            size=0.08
        )

        for name in eye_names:

            attach(
                objects[name],
                eye_control
            )

        eyes[side] = {
            "controller": eye_control,
            "objects": [
                objects[name].name
                for name in eye_names
            ]
        }

        brow = objects[brow_name]

        brow_control = create(
            f"Face_{side}_Brow_Controller",
            geometry_center(brow),
            head,
            size=0.08
        )

        attach(brow, brow_control)

        brows[side] = {
            "controller": brow_control,
            "location": brow_control.location.copy(),
            "object": brow
        }

    face = {
        "eyes": eyes,
        "brows": brows,
        "lift_scale": (
            objects["Head"].dimensions.z / 1.56
        )
    }

    # Independent mouth and tongue controllers.

    mouth = objects["Mouth"]
    tongue = objects["Tongue"]

    center = geometry_center(mouth)
    dimensions = world_dimensions(mouth)

    if dimensions.x <= 0 or dimensions.z <= 0:
        raise RuntimeError("Invalid mouth geometry")

    mouth_controller = create(
        "Face_Mouth_Controller",
        center,
        head,
        size=0.10
    )

    attach(mouth, mouth_controller)

    tongue_controller = create(
        "Face_Tongue_Controller",
        geometry_center(tongue),
        mouth_controller,
        size=0.05
    )

    attach(tongue, tongue_controller)

    tongue.hide_render = True
    tongue.hide_set(True)

    mouth_rig = {
        "mouth": mouth,
        "tongue": tongue,
        "controller": mouth_controller,
        "tongue_controller": tongue_controller,
        "base_dimensions": dimensions,
        "base_center": center
    }

    bpy.context.view_layer.update()

    # Verify rest pose preservation.

    maximum_error = 0.0

    for name, obj in objects.items():

        error = matrix_error(
            original[name],
            obj.matrix_world
        )

        maximum_error = max(
            maximum_error,
            error
        )

        if error > TOLERANCE:

            raise RuntimeError(
                f"Rest pose changed: {obj.name}: {error}"
            )

    if len(controls) != 14:
        raise RuntimeError("Invalid controller count")

    # Verify that every object belongs to this actor.

    for obj in collection.objects:

        if obj.get("actor_id") != actor_id:
            raise RuntimeError("Actor ownership mismatch")

        if obj == root:

            if obj.parent is not None:
                raise RuntimeError("Invalid root parent")

            continue

        if obj.parent is None:
            raise RuntimeError(f"Missing parent: {obj.name}")

        current = obj
        visited = set()

        while current.parent is not None:

            if current.as_pointer() in visited:
                raise RuntimeError("Parent cycle")

            visited.add(current.as_pointer())

            current = current.parent

            if current.get("actor_id") != actor_id:
                raise RuntimeError("Cross-character parenting")

        if current != root:
            raise RuntimeError("Invalid root hierarchy")

    actor["rig"] = rig
    actor["face"] = face
    actor["mouth_rig"] = mouth_rig
    actor["controllers"] = controls
    actor["rig_rest_error"] = maximum_error

    collection["rigged"] = True

    print("RIGGED ACTOR:", actor_id)
    print("CONTROLLERS:", len(controls))
    print("GEOMETRY:", len(objects))
    print("REST POSE ERROR:", maximum_error)

    return actor
