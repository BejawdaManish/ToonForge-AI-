import math


SHOE_PROFILE = (
    (-0.50, 0.20, 0.30),
    (-0.47, 0.65, 0.42),
    (-0.38, 0.92, 0.50),
    (-0.22, 1.00, 0.58),
    (-0.05, 0.94, 0.75),
    ( 0.10, 0.82, 1.00),
    ( 0.25, 0.78, 0.96),
    ( 0.40, 0.76, 0.88),
    ( 0.47, 0.55, 0.72),
    ( 0.50, 0.20, 0.40),
)


def build_shoe_geometry(
    length=0.62,
    width=0.38,
    height=0.28,
    segments=32,
):

    for value in (length, width, height):
        if not math.isfinite(value) or value <= 0:
            raise ValueError("Invalid shoe dimensions")

    if not isinstance(segments, int) or segments < 8:
        raise ValueError("Invalid segment count")

    vertices = []
    faces = []

    for position, width_scale, height_scale in SHOE_PROFILE:

        y = position * length

        for index in range(segments):

            angle = 2 * math.pi * index / segments

            x = (
                width * 0.5
                * width_scale
                * math.cos(angle)
            )

            z = (
                height * height_scale
                * (0.5 + 0.5 * math.sin(angle))
            )

            vertices.append((x, y, z))

    for ring in range(len(SHOE_PROFILE) - 1):

        for index in range(segments):

            next_index = (index + 1) % segments

            a = ring * segments + index
            b = ring * segments + next_index
            c = (ring + 1) * segments + next_index
            d = (ring + 1) * segments + index

            faces.append((a, b, c, d))

    faces.append(tuple(
        reversed(range(segments))
    ))

    last = (len(SHOE_PROFILE) - 1) * segments

    faces.append(tuple(
        last + i for i in range(segments)
    ))

    # Ensure outward-facing normals.
    faces = [tuple(reversed(face)) for face in faces]

    return vertices, faces


def create_shoe_mesh(
    name,
    length=0.62,
    width=0.38,
    height=0.28,
    material=None,
):

    import bpy

    vertices, faces = build_shoe_geometry(
        length=length,
        width=width,
        height=height
    )

    mesh = bpy.data.meshes.new(name + "_Mesh")

    mesh.from_pydata(vertices, [], faces)
    mesh.update()

    if mesh.validate(verbose=False):
        bpy.data.meshes.remove(mesh)
        raise RuntimeError("Invalid shoe geometry")

    obj = bpy.data.objects.new(name, mesh)

    bpy.context.collection.objects.link(obj)

    for polygon in mesh.polygons:
        polygon.use_smooth = True

    if material is not None:
        mesh.materials.append(material)

    subdivision = obj.modifiers.new(
        name="Footwear_Surface_Smoothing",
        type="SUBSURF"
    )

    subdivision.levels = 1
    subdivision.render_levels = 2

    obj["footwear_component"] = "upper"
    obj["shoe_length"] = length
    obj["shoe_width"] = width
    obj["shoe_height"] = height

    return obj


def build_sole_geometry(
    length=0.63,
    width=0.39,
    height=0.075,
    segments=48,
):

    for value in (length, width, height):
        if not math.isfinite(value) or value <= 0:
            raise ValueError("Invalid sole dimensions")

    if not isinstance(segments, int) or segments < 12:
        raise ValueError("Invalid segment count")

    vertices = []
    faces = []

    rings = (
        (0.00, 0.94),
        (0.15, 1.00),
        (0.85, 1.00),
        (1.00, 0.94),
    )

    for level, scale in rings:

        for index in range(segments):

            angle = 2.0 * math.pi * index / segments

            y = (
                length * 0.5
                * math.sin(angle)
                * scale
            )

            front = (
                1.0 - math.sin(angle)
            ) * 0.5

            width_factor = 0.80 + 0.20 * front

            x = (
                width * 0.5
                * math.cos(angle)
                * width_factor
                * scale
            )

            toe_curve = (
                height * 0.25
                * max(0.0, -math.sin(angle)) ** 6
            )

            heel_curve = (
                height * 0.08
                * max(0.0, math.sin(angle)) ** 6
            )

            z = (
                height * level
                + toe_curve
                + heel_curve
            )

            vertices.append((x, y, z))

    for ring in range(len(rings) - 1):

        for index in range(segments):

            next_index = (index + 1) % segments

            a = ring * segments + index
            b = ring * segments + next_index
            c = (ring + 1) * segments + next_index
            d = (ring + 1) * segments + index

            faces.append((a, b, c, d))

    faces.append(tuple(
        reversed(range(segments))
    ))

    last = (len(rings) - 1) * segments

    faces.append(tuple(
        last + i for i in range(segments)
    ))

    return vertices, faces


def create_sole_mesh(
    name,
    length=0.63,
    width=0.39,
    height=0.075,
    material=None,
):

    import bpy

    vertices, faces = build_sole_geometry(
        length=length,
        width=width,
        height=height
    )

    mesh = bpy.data.meshes.new(name + "_Mesh")

    mesh.from_pydata(vertices, [], faces)
    mesh.update()

    if mesh.validate(verbose=False):
        bpy.data.meshes.remove(mesh)
        raise RuntimeError("Invalid sole geometry")

    obj = bpy.data.objects.new(name, mesh)

    bpy.context.collection.objects.link(obj)

    for polygon in mesh.polygons:
        polygon.use_smooth = True

    if material is not None:
        mesh.materials.append(material)

    bevel = obj.modifiers.new(
        "Sole_Edge_Smoothing",
        "BEVEL"
    )

    bevel.width = height * 0.08
    bevel.segments = 3

    obj["footwear_component"] = "sole"

    return obj


def create_advanced_footwear(
    side,
    length=0.62,
    width=0.38,
    height=0.28,
    sole_height=0.075,
    upper_material=None,
    sole_material=None,
):

    if side not in ("Left", "Right"):
        raise ValueError("Invalid footwear side")

    upper = create_shoe_mesh(
        name=f"{side}_Advanced_Shoe",
        length=length,
        width=width,
        height=height,
        material=upper_material
    )

    sole = create_sole_mesh(
        name=f"{side}_Advanced_Sole",
        length=length * 1.025,
        width=width * 1.04,
        height=sole_height,
        material=sole_material
    )

    upper.location.z = sole_height * 0.72

    return {
        "side": side,
        "upper": upper,
        "sole": sole,
        "objects": [upper, sole],
        "length": length,
        "width": width,
        "height": height,
        "sole_height": sole_height
    }


FOOTWEAR_STYLES = {

    "sneakers": {
        "length": 1.00,
        "width": 1.00,
        "height": 0.95,
        "sole_height": 0.075,
    },

    "formal": {
        "length": 1.08,
        "width": 0.90,
        "height": 0.78,
        "sole_height": 0.045,
    },

    "athletic": {
        "length": 1.04,
        "width": 1.05,
        "height": 1.00,
        "sole_height": 0.095,
    },

    "boots": {
        "length": 1.02,
        "width": 1.08,
        "height": 1.35,
        "sole_height": 0.10,
    },

    "casual": {
        "length": 1.00,
        "width": 0.98,
        "height": 0.88,
        "sole_height": 0.065,
    }
}


CHARACTER_FOOTWEAR = {

    "athlete_01": "athletic",
    "businessman_01": "formal",
    "college_student_01": "sneakers",
    "developer_01": "casual",
    "doctor_01": "formal",
    "gamer_01": "sneakers",
    "scientist_01": "formal",
    "student_01": "sneakers",
    "tall_student_01": "sneakers",
    "teacher_01": "formal",
    "traveller_01": "boots"
}


def resolve_footwear_style(character):

    if character not in CHARACTER_FOOTWEAR:
        raise ValueError(
            f"Unknown character: {character}"
        )

    style = CHARACTER_FOOTWEAR[character]

    return {
        "character": character,
        "style": style,
        "parameters": FOOTWEAR_STYLES[style].copy()
    }


def create_character_footwear(
    character,
    side,
    length=0.62,
    width=0.38,
    height=0.28,
    upper_material=None,
    sole_material=None,
):

    profile = resolve_footwear_style(character)

    p = profile["parameters"]

    footwear = create_advanced_footwear(
        side=side,
        length=length * p["length"],
        width=width * p["width"],
        height=height * p["height"],
        sole_height=p["sole_height"] * length / 0.62,
        upper_material=upper_material,
        sole_material=sole_material
    )

    footwear["character"] = character
    footwear["style"] = profile["style"]

    for obj in footwear["objects"]:

        obj["footwear_style"] = profile["style"]
        obj["character_id"] = character

    return footwear
