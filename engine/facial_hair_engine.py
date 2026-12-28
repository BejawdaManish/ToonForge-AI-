
import bpy
import math

from accessory_engine import create_material


SUPPORTED_STYLES = {
    "none",
    "moustache",
    "goatee",
    "short_beard",
    "full_beard",
    "stubble"
}


def create_facial_hair(
    style="short_beard",
    color=(0.035, 0.022, 0.015)
):

    if style not in SUPPORTED_STYLES:
        raise ValueError(
            f"Unsupported facial hair: {style}"
        )

    if style == "none":
        print("FACIAL HAIR DISABLED")
        return []

    mat = create_material(
        "Facial_Hair_Material",
        color
    )

    objects = []

    def hair_piece(
        name,
        location,
        scale,
        rotation=0
    ):

        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=24,
            ring_count=16,
            location=location
        )

        obj = bpy.context.object

        obj.name = "Head_FacialHair_" + name
        obj.scale = scale
        obj.rotation_euler[1] = math.radians(rotation)

        obj.data.materials.append(mat)

        for polygon in obj.data.polygons:
            polygon.use_smooth = True

        objects.append(obj)

        return obj

    # ===================================
    # MOUSTACHE
    # ===================================

    def moustache():

        for side, sign in [
            ("Left", -1),
            ("Right", 1)
        ]:

            hair_piece(
                "Moustache_" + side,
                (sign * 0.115, -0.515, 3.015),
                (0.125, 0.065, 0.035),
                sign * 12
            )

    # ===================================
    # GOATEE
    # ===================================

    def goatee():

        moustache()

        hair_piece(
            "Goatee",
            (0, -0.345, 2.665),
            (0.15, 0.13, 0.15)
        )

    # ===================================
    # BEARD
    # ===================================

    def beard(full=False):

        moustache()

        vertices = []
        faces = []

        segments = 80
        rows = 12

        for i in range(segments + 1):

            angle = math.pi * i / segments

            for j in range(rows + 1):

                t = j / rows

                outer = 0.998
                inner = 0.72 if full else 0.83
                radius = outer + (inner - outer) * t

                x = 0.67 * radius * math.cos(angle)
                z = 3.2 - 0.78 * radius * math.sin(angle)

                surface = max(
                    0.0,
                    1.0
                    - (x / 0.67) ** 2
                    - ((z - 3.2) / 0.78) ** 2
                )

                y = (
                    -0.045
                    - 0.49 * math.sqrt(surface)
                    - 0.009
                )

                vertices.append((x, y, z))

        for i in range(segments):

            for j in range(rows):

                a = i * (rows + 1) + j
                b = a + rows + 1

                faces.append(
                    (a, b, b + 1, a + 1)
                )

        mesh = bpy.data.meshes.new(
            "Continuous_Beard_Mesh"
        )

        mesh.from_pydata(vertices, [], faces)
        mesh.update()

        obj = bpy.data.objects.new(
            "Head_FacialHair_Beard",
            mesh
        )

        bpy.context.scene.collection.objects.link(obj)

        obj.data.materials.append(mat)

        for polygon in mesh.polygons:
            polygon.use_smooth = True

        thickness = obj.modifiers.new(
            "Beard_Thickness",
            "SOLIDIFY"
        )

        thickness.thickness = 0.006

        objects.append(obj)

        print("CONTINUOUS BEARD GENERATED")


    def stubble():

        index = 0

        for row in range(5):

            z = 2.65 + row * 0.075

            for col in range(-8, 9):

                x = col * 0.055

                # Keep the mouth area clear.
                if abs(x) < 0.26 and z > 2.76:
                    continue

                surface = (
                    1
                    - (x / 0.67) ** 2
                    - ((z - 3.2) / 0.78) ** 2
                )

                if surface <= 0:
                    continue

                y = -0.045 - 0.49 * math.sqrt(surface)

                hair_piece(
                    f"Stubble_{index}",
                    (x, y, z),
                    (0.018, 0.018, 0.018)
                )

                index += 1

    def smooth_beard():

        beard_parts = [
            obj for obj in objects
            if "Moustache" not in obj.name
        ]

        if not beard_parts:
            return

        bpy.ops.object.select_all(action="DESELECT")

        for obj in beard_parts:
            obj.select_set(True)

        bpy.context.view_layer.objects.active = beard_parts[0]

        bpy.ops.object.join()

        merged = bpy.context.object
        merged.name = "Head_FacialHair_Beard"

        bpy.ops.object.transform_apply(
            location=False,
            rotation=True,
            scale=True
        )

        remesh = merged.modifiers.new(
            "Beard_Union", "REMESH"
        )

        remesh.mode = "VOXEL"
        remesh.voxel_size = 0.018
        remesh.use_smooth_shade = True

        bpy.ops.object.modifier_apply(
            modifier=remesh.name
        )

        smooth = merged.modifiers.new(
            "Beard_Smoothing", "SMOOTH"
        )

        smooth.factor = 0.65
        smooth.iterations = 8

        bpy.ops.object.modifier_apply(
            modifier=smooth.name
        )

        for polygon in merged.data.polygons:
            polygon.use_smooth = True

        objects[:] = [
            obj for obj in objects
            if obj == merged or obj not in beard_parts
        ] if len(beard_parts) == 1 else [
            obj for obj in bpy.context.scene.objects
            if obj.name.startswith("Head_FacialHair_")
        ]

        print("BEARD GEOMETRY SMOOTHED")


  
    # ===================================
    # STYLE SELECTION
    # ===================================

    if style == "moustache":
        moustache()

    elif style == "goatee":
        goatee()

    elif style == "short_beard":
        beard(full=False)


    elif style == "full_beard":
        beard(full=True)


    elif style == "stubble":
        stubble()

    print("=" * 45)
    print("FACIAL HAIR CREATED:", style)
    print("FACIAL HAIR COMPONENTS:", len(objects))
    print("=" * 45)

    return objects
