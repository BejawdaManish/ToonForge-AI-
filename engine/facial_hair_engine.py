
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

        for side, sign in [
            ("Left", -1),
            ("Right", 1)
        ]:

            hair_piece(
                "Sideburn_" + side,
                (sign * 0.55, -0.16, 3.04),
                (0.085, 0.15, 0.23),
                sign * 10
            )

            hair_piece(
                "Cheek_" + side,
                (sign * 0.43, -0.28, 2.88),
                (0.16, 0.15, 0.19),
                sign * 25
            )

            hair_piece(
                "Jaw_" + side,
                (sign * 0.25, -0.30, 2.69),
                (0.20, 0.15, 0.13),
                sign * 20
            )

        hair_piece(
            "Chin",
            (0, -0.28, 2.59 if full else 2.66),
            (
                0.29 if full else 0.23,
                0.18,
                0.25 if full else 0.14
            )
        )

    # ===================================
    # STUBBLE
    # ===================================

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
        smooth_beard()

    elif style == "full_beard":
        beard(full=True)
        smooth_beard()

    elif style == "stubble":
        stubble()

    print("=" * 45)
    print("FACIAL HAIR CREATED:", style)
    print("FACIAL HAIR COMPONENTS:", len(objects))
    print("=" * 45)

    return objects

