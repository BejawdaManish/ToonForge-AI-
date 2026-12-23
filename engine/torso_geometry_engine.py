import math

from body_profile_engine import validate_body_profile


TORSO_RINGS = (
    (1.34, 0.26, 0.19),
    (1.40, 0.37, 0.24),
    (1.52, 0.40, 0.27),
    (1.68, 0.43, 0.30),
    (1.86, 0.47, 0.32),
    (2.04, 0.50, 0.32),
    (2.20, 0.51, 0.29),
    (2.30, 0.46, 0.25),
    (2.38, 0.34, 0.21),
    (2.44, 0.20, 0.17),
    (2.48, 0.17, 0.15),
)


def build_torso_geometry(profile, segments=48):

    validate_body_profile(profile)

    if type(segments) is not int or segments < 16:
        raise ValueError("At least 16 segments required")

    vertices = []
    faces = []

    for z, width, depth in TORSO_RINGS:

        if z <= 1.68:
            width *= profile["waist_width"]

        elif z <= 2.04:
            width *= profile["chest_width"]

        elif z <= 2.38:
            width *= profile["shoulder_width"]

        depth *= profile["torso_depth"]

        for i in range(segments):

            angle = 2 * math.pi * i / segments

            x = width * math.cos(angle)
            y = depth * math.sin(angle)

            vertices.append((x, y, z))

    for ring in range(len(TORSO_RINGS) - 1):

        for i in range(segments):

            a = ring * segments + i
            b = ring * segments + (i + 1) % segments

            c = b + segments
            d = a + segments

            faces.append((a, b, c, d))

    faces.append(tuple(reversed(range(segments))))

    start = (len(TORSO_RINGS) - 1) * segments

    faces.append(tuple(
        start + i for i in range(segments)
    ))

    return vertices, faces


def create_torso_mesh(name, profile, material=None):

    import bpy

    vertices, faces = build_torso_geometry(profile)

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
        "Torso_Surface_Smoothing",
        "SUBSURF"
    )

    modifier.levels = 1
    modifier.render_levels = 2

    return obj
