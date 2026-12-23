import math

from mathutils import Vector


FINGER_PROFILES = {
    "Index": (0.92, 0.095),
    "Middle": (1.00, 0.100),
    "Ring": (0.93, 0.092),
    "Pinky": (0.73, 0.078),
}

SEGMENT_RATIOS = (0.44, 0.33, 0.23)


def create_ellipsoid(
    name,
    center,
    dimensions,
    material=None,
    direction=None
):

    import bpy

    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=24,
        ring_count=16,
        location=center
    )

    obj = bpy.context.object
    obj.name = name

    obj.scale = tuple(
        value / 2 for value in dimensions
    )

    if direction is not None:

        axis = Vector(direction).normalized()

        obj.rotation_euler = (
            axis.to_track_quat("Z", "Y")
            .to_euler()
        )

    if material is not None:
        obj.data.materials.append(material)

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    return obj


def create_segment(
    name,
    start,
    end,
    radius,
    material=None
):

    start = Vector(start)
    end = Vector(end)

    direction = end - start

    if direction.length <= 0.000001:
        raise ValueError("Invalid finger length")

    segment = create_ellipsoid(
        name,
        (start + end) / 2,
        (
            radius * 2,
            radius * 1.8,
            direction.length + radius * 2.4
        ),
        material,
        direction
    )

    segment["joint_pivot"] = list(start)

    return segment


def create_hand(
    name,
    side="Right",
    size=1.0,
    material=None
):

    if side not in ("Left", "Right"):
        raise ValueError("Invalid hand side")

    if not math.isfinite(size) or size <= 0:
        raise ValueError("Invalid hand size")

    mirror = 1 if side == "Right" else -1

    objects = []
    fingers = {}

    palm = create_ellipsoid(
        f"{name}_Palm",
        (0, 0, 0.22 * size),
        (
            0.40 * size,
            0.22 * size,
            0.43 * size
        ),
        material
    )

    objects.append(palm)

    positions = (
        -0.145,
        -0.045,
        0.055,
        0.145
    )

    for index, (finger, profile) in enumerate(
        FINGER_PROFILES.items()
    ):

        length_factor, width = profile

        length = 0.40 * length_factor * size
        radius = width * size / 2

        start = Vector((
            positions[index] * mirror * size,
            0,
            0.40 * size
        ))

        spread = (index - 1.5) * 0.045 * mirror

        direction = Vector((
            spread,
            0,
            1
        )).normalized()

        fingers[finger] = []

        for joint, ratio in enumerate(
            SEGMENT_RATIOS
        ):

            end = start + (
                direction * length * ratio
            )

            segment = create_segment(
                f"{name}_{finger}_{joint + 1}",
                start,
                end,
                radius * (1.0 - joint * 0.08),
                material
            )

            objects.append(segment)
            fingers[finger].append(segment)

            start = end

    thumb_points = [
        Vector((-0.15 * mirror, -0.025, 0.16)) * size,
        Vector((-0.26 * mirror, -0.035, 0.26)) * size,
        Vector((-0.32 * mirror, -0.025, 0.37)) * size
    ]

    fingers["Thumb"] = []

    for index in range(2):

        segment = create_segment(
            f"{name}_Thumb_{index + 1}",
            thumb_points[index],
            thumb_points[index + 1],
            (0.060 - index * 0.008) * size,
            material
        )

        objects.append(segment)
        fingers["Thumb"].append(segment)

    return {
        "palm": palm,
        "fingers": fingers,
        "objects": objects,
        "side": side,
        "size": size
    }


