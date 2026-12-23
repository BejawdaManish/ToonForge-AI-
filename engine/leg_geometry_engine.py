import math


LEG_PROFILES = {
    "thigh": (
        (0.00, 0.48),
        (0.04, 0.78),
        (0.12, 0.96),
        (0.25, 1.00),
        (0.40, 0.96),
        (0.55, 0.88),
        (0.70, 0.76),
        (0.85, 0.65),
        (0.96, 0.55),
        (1.00, 0.35),
    ),
    "calf": (
        (0.00, 0.38),
        (0.05, 0.65),
        (0.15, 0.88),
        (0.30, 1.00),
        (0.42, 0.94),
        (0.58, 0.78),
        (0.72, 0.61),
        (0.86, 0.46),
        (0.96, 0.40),
        (1.00, 0.28),
    ),
}


def build_leg_geometry(
    segment_type,
    length=0.65,
    radius=0.16,
    depth_ratio=0.95,
    thickness=1.0,
    segments=32,
):

    if segment_type not in LEG_PROFILES:
        raise ValueError(
            f"Unknown leg segment: {segment_type}"
        )

    for value in (
        length, radius, depth_ratio, thickness
    ):
        if not math.isfinite(value) or value <= 0:
            raise ValueError("Invalid geometry parameter")

    if not isinstance(segments, int) or segments < 8:
        raise ValueError("At least 8 segments required")

    profile = LEG_PROFILES[segment_type]

    vertices = []
    faces = []

    for position, scale in profile:

        z = -position * length

        rx = radius * scale * thickness
        ry = rx * depth_ratio

        if segment_type == "calf":
            center_y = (
                0.10 * radius
                * math.sin(math.pi * position)
            )
        else:
            center_y = 0.0

        for index in range(segments):

            angle = 2.0 * math.pi * index / segments

            vertices.append((
                rx * math.cos(angle),
                center_y + ry * math.sin(angle),
                z
            ))

    for ring in range(len(profile) - 1):

        for index in range(segments):

            next_index = (index + 1) % segments

            a = ring * segments + index
            b = ring * segments + next_index
            c = (ring + 1) * segments + next_index
            d = (ring + 1) * segments + index

            faces.append((a, d, c, b))

    faces.append(tuple(range(segments)))

    bottom = (len(profile) - 1) * segments

    faces.append(tuple(
        bottom + i
        for i in reversed(range(segments))
    ))

    return vertices, faces


def create_leg_mesh(
    name,
    segment_type,
    length=0.65,
    radius=0.16,
    depth_ratio=0.95,
    thickness=1.0,
    segments=32,
    material=None,
):

    import bpy

    vertices, faces = build_leg_geometry(
        segment_type,
        length,
        radius,
        depth_ratio,
        thickness,
        segments
    )

    mesh = bpy.data.meshes.new(name + "_Mesh")

    mesh.from_pydata(vertices, [], faces)
    mesh.update()

    if mesh.validate(verbose=False):
        bpy.data.meshes.remove(mesh)
        raise RuntimeError("Invalid generated leg mesh")

    obj = bpy.data.objects.new(name, mesh)

    bpy.context.collection.objects.link(obj)

    for polygon in mesh.polygons:
        polygon.use_smooth = True

    if material is not None:
        mesh.materials.append(material)

    subdivision = obj.modifiers.new(
        name="Leg_Surface_Smoothing",
        type="SUBSURF"
    )

    subdivision.levels = 1
    subdivision.render_levels = 2

    obj["leg_segment"] = segment_type
    obj["segment_length"] = length
    obj["segment_radius"] = radius
    obj["segment_thickness"] = thickness

    return obj


def create_leg(
    side,
    thigh_length=0.65,
    calf_length=0.60,
    thigh_radius=0.17,
    calf_radius=0.14,
    thickness=1.0,
    material=None,
):

    if side not in ("Left", "Right"):
        raise ValueError("Invalid leg side")

    thigh = create_leg_mesh(
        f"{side}_Thigh",
        "thigh",
        length=thigh_length,
        radius=thigh_radius,
        thickness=thickness,
        material=material
    )

    calf = create_leg_mesh(
        f"{side}_Calf",
        "calf",
        length=calf_length,
        radius=calf_radius,
        thickness=thickness,
        material=material
    )

    calf.location.z = -thigh_length

    return {
        "side": side,
        "thigh": thigh,
        "calf": calf,
        "hip": (0.0, 0.0, 0.0),
        "knee": (0.0, 0.0, -thigh_length),
        "ankle": (
            0.0,
            0.0,
            -(thigh_length + calf_length)
        ),
        "total_length": thigh_length + calf_length
    }


def create_knee_joint(
    name,
    radius=0.10,
    depth_ratio=0.95,
    material=None,
):

    import bpy

    if not math.isfinite(radius) or radius <= 0:
        raise ValueError("Invalid knee radius")

    if not math.isfinite(depth_ratio) or depth_ratio <= 0:
        raise ValueError("Invalid knee depth")

    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=32,
        ring_count=16
    )

    obj = bpy.context.object
    obj.name = name

    obj.scale = (
        radius,
        radius * depth_ratio,
        radius * 1.15
    )

    bpy.ops.object.transform_apply(
        location=False,
        rotation=False,
        scale=True
    )

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    if material is not None:
        obj.data.materials.append(material)

    obj["leg_segment"] = "knee"
    obj["joint_radius"] = radius

    return obj


def create_articulated_leg(
    side,
    thigh_length=0.65,
    calf_length=0.60,
    thigh_radius=0.17,
    calf_radius=0.14,
    thickness=1.0,
    material=None,
):

    leg = create_leg(
        side=side,
        thigh_length=thigh_length,
        calf_length=calf_length,
        thigh_radius=thigh_radius,
        calf_radius=calf_radius,
        thickness=thickness,
        material=material
    )

    knee_radius = max(
        thigh_radius * 0.55,
        calf_radius * 0.65
    ) * thickness

    knee = create_knee_joint(
        name=f"{side}_Knee",
        radius=knee_radius,
        material=material
    )

    knee.location = leg["knee"]

    leg["knee_mesh"] = knee

    leg["objects"] = [
        leg["thigh"],
        knee,
        leg["calf"]
    ]

    leg["knee_radius"] = knee_radius

    return leg


LEG_PROPORTIONS = {
    "balanced": {
        "thigh_ratio": 0.52,
        "thigh_radius": 1.00,
        "calf_radius": 1.00,
    },
    "slim": {
        "thigh_ratio": 0.53,
        "thigh_radius": 0.95,
        "calf_radius": 0.92,
    },
    "athletic": {
        "thigh_ratio": 0.52,
        "thigh_radius": 1.08,
        "calf_radius": 1.06,
    },
    "broad": {
        "thigh_ratio": 0.51,
        "thigh_radius": 1.06,
        "calf_radius": 1.03,
    },
    "compact": {
        "thigh_ratio": 0.50,
        "thigh_radius": 1.00,
        "calf_radius": 0.98,
    },
}


def resolve_leg_proportions(
    character,
    total_length=1.228,
    base_radius=0.16,
):

    from body_profile_engine import resolve_body_profile

    for value in (total_length, base_radius):
        if not math.isfinite(value) or value <= 0:
            raise ValueError("Invalid leg dimensions")

    profile = resolve_body_profile(character)

    profile_name = profile["name"]

    parameters = profile["parameters"]

    proportions = LEG_PROPORTIONS[profile_name]

    thigh_ratio = proportions["thigh_ratio"]

    thigh_length = total_length * thigh_ratio

    calf_length = total_length - thigh_length

    return {
        "character": character,
        "profile": profile_name,
        "thigh_length": thigh_length,
        "calf_length": calf_length,
        "thigh_radius": (
            base_radius
            * proportions["thigh_radius"]
        ),
        "calf_radius": (
            base_radius
            * 0.82
            * proportions["calf_radius"]
        ),
        "thickness": parameters["leg_thickness"],
        "total_length": total_length
    }


def create_profile_leg(
    character,
    side,
    total_length=1.228,
    base_radius=0.16,
    material=None,
):

    proportions = resolve_leg_proportions(
        character,
        total_length,
        base_radius
    )

    leg = create_articulated_leg(
        side=side,
        thigh_length=proportions["thigh_length"],
        calf_length=proportions["calf_length"],
        thigh_radius=proportions["thigh_radius"],
        calf_radius=proportions["calf_radius"],
        thickness=proportions["thickness"],
        material=material
    )

    leg["profile"] = proportions["profile"]
    leg["character"] = character
    leg["proportions"] = proportions

    for obj in leg["objects"]:
        obj["body_profile"] = proportions["profile"]

    return leg
