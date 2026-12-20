import bpy

from mathutils import Vector


def adaptive_closeup(scene, speaker):

    camera = scene.objects.get(
        f"Production_Close_{speaker}"
    )

    head = scene.objects.get(
        f"{speaker}__Head"
    )

    if camera is None or head is None:
        raise RuntimeError(
            f"Missing camera or head: {speaker}"
        )

    depsgraph = bpy.context.evaluated_depsgraph_get()

    evaluated = head.evaluated_get(depsgraph)

    points = [
        evaluated.matrix_world @ Vector(corner)
        for corner in evaluated.bound_box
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

    center = (minimum + maximum) / 2

    size = maximum - minimum

    target = center.copy()
    target.z -= size.z * 0.40

    offset_x = -0.35 if speaker == "A" else 0.35

    camera.location = target + Vector(
        (offset_x, -8.0, 0.15)
    )

    camera.rotation_euler = (
        target - camera.location
    ).to_track_quat("-Z", "Y").to_euler()

    camera.data.type = "ORTHO"

    aspect = (
        scene.render.resolution_x
        / scene.render.resolution_y
    )

    camera.data.ortho_scale = max(
        size.z * 2.80,
        size.x * 1.40 / aspect
    )

    bpy.context.view_layer.update()

    print("SPEAKER:", speaker)
    print("HEAD CENTER:", tuple(center))
    print("HEAD SIZE:", tuple(size))
    print("REFINED SCALE:", camera.data.ortho_scale)

    return camera
