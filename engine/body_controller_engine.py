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

        # Align new body controllers with the actor's
        # coordinate system while preserving the world pivot.
        from mathutils import Matrix

        bpy.context.view_layer.update()

        controller.parent = parent
        controller.matrix_parent_inverse = Matrix.Identity(4)

        controller.location = (
            parent.matrix_world.inverted() @ pivot
        )

        controller.rotation_euler = (0.0, 0.0, 0.0)
        controller.scale = (1.0, 1.0, 1.0)

        bpy.context.view_layer.update()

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

    # Preserve existing animation axes and local channels
    # when inserting the torso into the controller hierarchy.
    def attach_animation_controller(obj, parent):

        bpy.context.view_layer.update()

        world = obj.matrix_world.copy()
        basis = obj.matrix_basis.copy()

        obj.parent = parent

        obj.matrix_parent_inverse = (
            parent.matrix_world.inverted()
            @ world
            @ basis.inverted()
        )

        obj.matrix_basis = basis

        bpy.context.view_layer.update()

        error = matrix_error(world, obj.matrix_world)

        if error > TOLERANCE:
            raise RuntimeError(
                f"Controller transform changed: {obj.name}: {error}"
            )

    # Upper-body controllers inherit torso movement.
    attach_animation_controller(rig["head"], torso)

    for shoulder in rig["arms"].values():
        attach_animation_controller(shoulder, torso)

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
