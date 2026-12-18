import bpy
import math

from mathutils import Vector

from body_language_engine import BodyLanguageEngine

from universal_controller_engine import (
    attach,
    create_controller
)


TOLERANCE = 0.0001


def matrix_error(before, after):

    return max(
        abs(before[r][c] - after[r][c])
        for r in range(4)
        for c in range(4)
    )


def geometry_center(obj):

    return sum(
        (
            obj.matrix_world @ Vector(corner)
            for corner in obj.bound_box
        ),
        Vector((0, 0, 0))
    ) / 8.0


def build_body_controllers(scene, rig, actor=None):

    if "torso" in rig or "pelvis" in rig:
        raise RuntimeError("Body controllers already exist")

    bpy.context.view_layer.update()

    root = rig["root"]

    objects = {}

    for obj in rig["objects"]:

        if actor is not None:

            if obj.get("actor_id") != actor["actor_id"]:
                raise RuntimeError("Body geometry ownership mismatch")

            name = obj.get("original_name")

            if not name:
                raise RuntimeError("Missing original geometry name")

        else:

            name = obj.name

        if name in objects:
            raise RuntimeError("Duplicate body geometry")

        objects[name] = obj

    groups = BodyLanguageEngine.classify_geometry(
        objects.keys()
    )

    if groups["unknown"]:
        raise RuntimeError(
            f"Unknown geometry: {groups['unknown']}"
        )

    if len(groups["pelvis"]) != 1:
        raise RuntimeError("Invalid pelvis geometry")

    if not groups["torso"]:
        raise RuntimeError("Missing torso geometry")

    # Only extend fresh, unanimated rigs.
    for obj in [root, *root.children_recursive]:

        if obj.animation_data is not None:
            raise RuntimeError(
                "Body controllers require a fresh rig"
            )

    original = {
        name: obj.matrix_world.copy()
        for name, obj in objects.items()
    }

    prefix = (
        actor["actor_id"] + "__"
        if actor else ""
    )

    pelvis_geometry = objects[
        groups["pelvis"][0]
    ]

    pivot = geometry_center(pelvis_geometry)

    if not all(math.isfinite(v) for v in pivot):
        raise RuntimeError("Invalid body pivot")

    def create(name, parent):

        controller = create_controller(
            scene,
            prefix + name,
            pivot,
            parent,
            size=0.25
        )

        if actor:

            collection = actor["collection"]

            collection.objects.link(controller)

            for old in list(controller.users_collection):

                if old != collection:
                    old.objects.unlink(controller)

            controller["actor_id"] = actor["actor_id"]

        bpy.context.view_layer.update()

        return controller

    pelvis = create(
        "Pelvis_Controller",
        root
    )

    torso = create(
        "Torso_Controller",
        pelvis
    )

    # Attach waist geometry to pelvis.
    for name in groups["pelvis"]:
        attach(objects[name], pelvis)

    # Attach torso, neck and clothing.
    for name in groups["torso"]:
        attach(objects[name], torso)

    # Upper-body controllers inherit torso movement.
    attach(rig["head"], torso)

    for shoulder in rig["arms"].values():
        attach(shoulder, torso)

    # Legs and shoes remain attached to root.

    bpy.context.view_layer.update()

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
                f"Rest pose changed: {name}: {error}"
            )

    rig["pelvis"] = pelvis
    rig["torso"] = torso

    # Keep legacy control lists unchanged.
    rig["body_controls"] = [pelvis, torso]
    rig["body_groups"] = groups

    if actor:

        actor["controllers"].extend(
            [pelvis, torso]
        )

    print("BODY CONTROLLERS: 2")
    print("PELVIS PIVOT:", tuple(pivot))
    print("REST POSE ERROR:", maximum_error)

    return {
        "pelvis": pelvis,
        "torso": torso,
        "groups": groups,
        "maximum_error": maximum_error
    }
