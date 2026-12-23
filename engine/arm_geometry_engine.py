import math


ARM_PROFILES = {

    "upper_arm": (
        (0.00, 0.35),
        (0.06, 0.70),
        (0.15, 0.95),
        (0.28, 1.00),
        (0.45, 0.96),
        (0.62, 0.87),
        (0.78, 0.78),
        (0.90, 0.72),
        (0.97, 0.50),
        (1.00, 0.30),
    ),

    "forearm": (
        (0.00, 0.35),
        (0.06, 0.70),
        (0.15, 0.95),
        (0.28, 1.00),
        (0.45, 0.91),
        (0.62, 0.80),
        (0.78, 0.68),
        (0.90, 0.58),
        (0.97, 0.48),
        (1.00, 0.35),
    ),
}


def build_arm_geometry(
    segment_type,
    length=0.60,
    radius=0.15,
    depth_ratio=0.90,
    thickness=1.0,
    segments=32,
):

    if segment_type not in ARM_PROFILES:
        raise ValueError("Unknown arm segment")

    for value in (
        length, radius, depth_ratio, thickness
    ):
        if (
            type(value) not in (int, float)
            or not math.isfinite(value)
            or value <= 0
        ):
            raise ValueError("Invalid arm dimensions")

    if type(segments) is not int or segments < 16:
        raise ValueError("Invalid segment count")

    rings = ARM_PROFILES[segment_type]

    vertices = []
    faces = []

    for position, width in rings:

        z = position * length

        r = radius * width * thickness

        for i in range(segments):

            angle = 2 * math.pi * i / segments

            vertices.append((
                r * math.cos(angle),
                r * depth_ratio * math.sin(angle),
                z,
            ))

    for ring in range(len(rings) - 1):

        for i in range(segments):

            a = ring * segments + i
            b = ring * segments + (i + 1) % segments

            faces.append((
                a, b, b + segments, a + segments
            ))

    faces.append(tuple(reversed(range(segments))))

    start = (len(rings) - 1) * segments

    faces.append(tuple(
        start + i for i in range(segments)
    ))

    return vertices, faces


def create_arm_mesh(
    name,
    segment_type,
    material=None,
    **kwargs,
):

    import bpy

    vertices, faces = build_arm_geometry(
        segment_type, **kwargs
    )

    mesh = bpy.data.meshes.new(name + "_Mesh")

    mesh.from_pydata(vertices, [], faces)
    mesh.validate()
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)

    bpy.context.collection.objects.link(obj)

    if material is not None:
        mesh.materials.append(material)

    for polygon in mesh.polygons:
        polygon.use_smooth = True

    modifier = obj.modifiers.new(
        "Arm_Surface_Smoothing",
        "SUBSURF"
    )

    modifier.levels = 1
    modifier.render_levels = 2

    return obj
