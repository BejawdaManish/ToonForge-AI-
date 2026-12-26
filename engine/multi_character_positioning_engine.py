import bpy
import math

from mathutils import Vector

TOLERANCE = 0.0001


def actor_bounds(actor):

    bpy.context.view_layer.update()

    points = [
        obj.matrix_world @ Vector(point)
        for obj in actor["objects"].values()
        if not obj.hide_render
        for point in obj.bound_box
    ]

    if not points:
        raise RuntimeError("Actor has no visible geometry")

    minimum = Vector(tuple(
        min(point[i] for point in points)
        for i in range(3)
    ))

    maximum = Vector(tuple(
        max(point[i] for point in points)
        for i in range(3)
    ))

    size = maximum - minimum

    if not all(
        math.isfinite(v) and v > 0
        for v in size
    ):
        raise RuntimeError("Invalid actor dimensions")

    return {
        "minimum": minimum,
        "maximum": maximum,
        "size": size,
        "center": (minimum + maximum) / 2
    }


def position_actor(actor, position, yaw=0.0):

    position = Vector(position)

    if len(position) != 3 or not all(
        math.isfinite(v) for v in position
    ):
        raise ValueError("Invalid actor position")

    if not math.isfinite(yaw):
        raise ValueError("Invalid actor rotation")

    root = actor["rig"]["root"]

    root.location = position
    root.rotation_euler = (
        0,
        0,
        math.radians(yaw)
    )

    bpy.context.view_layer.update()

    return actor_bounds(actor)


def align_to_ground(actor, ground_z=0.0):

    if not math.isfinite(ground_z):
        raise ValueError("Invalid ground height")

    bounds = actor_bounds(actor)

    root = actor["rig"]["root"]

    root.location.z += (
        ground_z - bounds["minimum"].z
    )

    bpy.context.view_layer.update()

    return actor_bounds(actor)


def arrange_line(
    actors,
    gap=0.6,
    ground_z=0.0,
    conversational=False,
    inward_yaw=35.0
):

    actors = list(actors)

    if not actors:
        raise ValueError("No actors supplied")

    if len({
        actor["actor_id"] for actor in actors
    }) != len(actors):
        raise ValueError("Duplicate actor IDs")

    if not math.isfinite(gap) or gap < 0:
        raise ValueError("Invalid actor spacing")

    if not math.isfinite(inward_yaw) or not 0 <= inward_yaw <= 45:
        raise ValueError("Invalid conversational yaw")

    widths = []
    center_index = (len(actors) - 1) / 2.0

    for index, actor in enumerate(actors):

        yaw = 0.0

        if conversational and len(actors) > 1:
            yaw = (
                (center_index - index)
                / center_index
                * inward_yaw
            )

        position_actor(actor, (0, 0, 0), yaw=yaw)

        align_to_ground(actor, ground_z)

        bounds = actor_bounds(actor)

        widths.append(bounds["size"].x)

    total_width = (
        sum(widths)
        + gap * (len(actors) - 1)
    )

    cursor = -total_width / 2

    layout = []

    for actor, width in zip(actors, widths):

        bounds = actor_bounds(actor)

        root = actor["rig"]["root"]

        root.location.x += (
            cursor - bounds["minimum"].x
        )

        bpy.context.view_layer.update()

        bounds = actor_bounds(actor)

        layout.append({
            "actor_id": actor["actor_id"],
            "character_id": actor["character_id"],
            "position": list(root.location),
            "minimum": list(bounds["minimum"]),
            "maximum": list(bounds["maximum"]),
            "width": bounds["size"].x,
            "height": bounds["size"].z
        })

        cursor += width + gap

    print("LAYOUT ACTORS:", len(actors))
    print("LAYOUT WIDTH:", total_width)
    print("ACTOR GAP:", gap)

    return layout


def detect_overlaps(actors):

    actors = list(actors)

    bounds = [
        actor_bounds(actor)
        for actor in actors
    ]

    overlaps = []

    for i in range(len(actors)):

        for j in range(i + 1, len(actors)):

            a = bounds[i]
            b = bounds[j]

            intersects = all(
                min(a["maximum"][axis],
                    b["maximum"][axis])
                - max(a["minimum"][axis],
                      b["minimum"][axis])
                > TOLERANCE
                for axis in range(3)
            )

            if intersects:

                overlaps.append((
                    actors[i]["actor_id"],
                    actors[j]["actor_id"]
                ))

    return overlaps
