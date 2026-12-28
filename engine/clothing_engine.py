
import bpy
import argparse
import sys
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/characters"
OUTPUT = ROOT / "outputs"

argv = sys.argv
argv = argv[argv.index("--") + 1:] if "--" in argv else []

parser = argparse.ArgumentParser()

parser.add_argument(
    "--outfit",
choices=["casual", "gamer", "formal", "lab_coat", "sportswear", "jacket", "doctor"],
    default="gamer"
)

parser.add_argument(
    "--hair",
    choices=["short", "side_swept", "spiky"],
    default="side_swept"
)

args = parser.parse_args(argv)

source = ASSETS / f"character_advanced_{args.hair}.blend"

if not source.exists():
    raise FileNotFoundError(source)

bpy.ops.wm.open_mainfile(filepath=str(source))

scene = bpy.context.scene


# MATERIAL ENGINE

def material(name, color, roughness=0.8):

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*color, 1)

    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness

    return mat


def recolor(name, mat):

    obj = bpy.data.objects.get(name)

    if obj and obj.type == "MESH":
        obj.data.materials.clear()
        obj.data.materials.append(mat)


def sphere(name, location, scale, mat):

    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=32,
        ring_count=24,
        location=location
    )

    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    return obj


def cord(name, points, radius, mat):

    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 4

    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)

    for point, co in zip(spline.points, points):
        point.co = (*co, 1)

    obj = bpy.data.objects.new(name, curve)
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)

    return obj


# OUTFIT CONFIGURATIONS



outfits = {
    "casual": {
        "shirt": (0.04, 0.38, 0.22),
        "pants": (0.04, 0.08, 0.18),
        "shoes": (0.9, 0.9, 0.9)
    },
    "gamer": {
        "shirt": (0.24, 0.055, 0.48),
        "pants": (0.025, 0.025, 0.04),
        "shoes": (0.12, 0.12, 0.15)
    },
    "formal": {
        "shirt": (0.92, 0.92, 0.92),
        "pants": (0.035, 0.035, 0.045),
        "shoes": (0.025, 0.025, 0.025)
    },
    "lab_coat": {
        "shirt": (0.92, 0.92, 0.92),
        "pants": (0.035, 0.07, 0.12),
        "shoes": (0.025, 0.025, 0.025)
    },
    "sportswear": {
        "shirt": (0.65, 0.025, 0.035),
        "pants": (0.025, 0.035, 0.055),
        "shoes": (0.9, 0.9, 0.9)
    },
    "jacket": {
        "shirt": (0.035, 0.10, 0.22),
        "pants": (0.12, 0.09, 0.055),
        "shoes": (0.04, 0.04, 0.04)
    },
    "doctor": {
        "shirt": (0.95, 0.95, 0.95),
        "pants": (0.035, 0.15, 0.28),
        "shoes": (0.04, 0.04, 0.04)
    }
}


config = outfits[args.outfit]

shirt = material("Outfit_Shirt", config["shirt"])
pants = material("Outfit_Pants", config["pants"])
shoes = material("Outfit_Shoes", config["shoes"])

trim = material("Outfit_Trim", (0.035, 0.035, 0.055))
white = material("Outfit_White", (0.9, 0.9, 0.9))
accent = material("Outfit_Accent", (0.05, 0.65, 0.9))


# UPDATE EXISTING CLOTHING

for name in [
    "Body",
    "Body_Outline",
    "Left_Upper_Arm",
    "Right_Upper_Arm"
]:
    recolor(name, shirt)

for name in [
    "Body_Waist",
    "Left_Leg",
    "Right_Leg"
]:
    recolor(name, pants)

for name in ["Left_Shoe", "Right_Shoe"]:
    recolor(name, shoes)

recolor("Body_Collar", trim)


# CASUAL OUTFIT

if args.outfit == "casual":

    sphere(
        "Body_Clothing_Hood",
        (0, 0.17, 2.40),
        (0.37, 0.29, 0.23),
        shirt
    )

    sphere(
        "Body_Clothing_HoodiePocket",
        (0, -0.32, 1.73),
        (0.29, 0.065, 0.14),
        shirt
    )

    sphere(
        "Body_Clothing_Waistband",
        (0, 0, 1.48),
        (0.38, 0.25, 0.055),
        trim
    )

    for sign in (-1, 1):

        cord(
            f"Body_Clothing_Drawstring_{sign}",
            [
                (sign * 0.10, -0.23, 2.40),
                (sign * 0.12, -0.34, 2.25),
                (sign * 0.10, -0.37, 2.10)
            ],
            0.012,
            white
        )

        cord(
            f"Body_Clothing_PocketSeam_{sign}",
            [
                (sign * 0.13, -0.39, 1.82),
                (sign * 0.24, -0.36, 1.70)
            ],
            0.009,
            trim
        )

        sphere(
            f"Body_Clothing_DrawstringTip_{sign}",
            (sign * 0.10, -0.37, 2.10),
            (0.015, 0.015, 0.035),
            trim
        )

    sphere(
        "Body_Clothing_ChestLogo",
        (0.23, -0.35, 2.17),
        (0.045, 0.015, 0.045),
        white
    )

    print("DETAILED CASUAL HOODIE GENERATED")

elif args.outfit == "gamer":

    # Hood behind the neck
    sphere(
        "Body_Clothing_Hood",
        (0, 0.17, 2.40),
        (0.37, 0.29, 0.23),
        shirt
    )

    # Front hoodie pocket
    sphere(
        "Body_Clothing_Pocket",
        (0, -0.29, 1.73),
        (0.30, 0.075, 0.14),
        shirt
    )

    # Hoodie drawstrings
    for sign in [-1, 1]:

        cord(
            f"Body_Clothing_Drawstring_{sign}",
            [
                (sign * 0.10, -0.23, 2.40),
                (sign * 0.12, -0.33, 2.25),
                (sign * 0.10, -0.35, 2.10)
            ],
            0.018,
            white
        )

    # Headphone earcups
    for sign in [-1, 1]:

        sphere(
            f"Head_Accessory_Headphone_{sign}",
            (sign * 0.72, 0, 3.20),
            (0.13, 0.20, 0.25),
            trim
        )

        sphere(
            f"Head_Accessory_Accent_{sign}",
            (sign * 0.82, 0, 3.20),
            (0.045, 0.14, 0.18),
            accent
        )

    # Headphone band
    points = []

    for i in range(65):

        angle = math.pi * i / 64

        points.append((
            0.75 * math.cos(angle),
            0.05,
            3.20 + 1.10 * math.sin(angle)
        ))

    cord(
        "Head_Accessory_HeadphoneBand",
        points,
        0.055,
        trim
    )


# FORMAL OUTFIT

elif args.outfit == "formal":

    for sign in (-1, 1):

        collar = sphere(
            f"Body_Clothing_FormalCollar_{sign}",
            (sign * 0.14, -0.25, 2.38),
            (0.13, 0.045, 0.075),
            shirt
        )

        collar.rotation_euler[1] = (
            math.radians(sign * 35)
        )

    sphere(
        "Body_Clothing_FormalChestPocket",
        (0.24, -0.33, 2.10),
        (0.115, 0.035, 0.095),
        shirt
    )

    cord(
        "Body_Clothing_FormalPocketSeam",
        [
            (0.13, -0.36, 2.17),
            (0.35, -0.34, 2.17)
        ],
        0.009,
        trim
    )

    cord(
        "Body_Clothing_FormalShirtSeam",
        [
            (0, -0.39, 1.86),
            (0, -0.36, 1.70),
            (0, -0.29, 1.53)
        ],
        0.009,
        trim
    )


    tie = material("Formal_Tie", (0.55, 0.025, 0.04))

    sphere(
        "Body_Clothing_TieKnot",
        (0, -0.27, 2.36),
        (0.09, 0.05, 0.08),
        tie
    )

    sphere(
        "Body_Clothing_Tie",
        (0, -0.35, 2.06),
        (0.075, 0.045, 0.28),
        tie
    )

    for i in range(3):

        sphere(
            f"Body_Clothing_Button_{i}",
            (0, -0.33, 1.80 - i * 0.09),
            (0.025, 0.025, 0.025),
            trim
        )

# LAB COAT OUTFIT

elif args.outfit in ("lab_coat", "doctor"):

    inner = material(
        "LabCoat_Inner",
        (0.035, 0.22, 0.28)
    )

    seam = material(
        "LabCoat_Seam",
        (0.55, 0.58, 0.62)
    )

    pen = material(
        "LabCoat_Pen",
        (0.025, 0.12, 0.55)
    )

    # Lower coat extension

    sphere(
        "Body_Clothing_CoatLower",
        (0, 0, 1.43),
        (0.46, 0.31, 0.32),
        shirt
    )

    # Inner shirt

    sphere(
        "Body_Clothing_InnerShirt",
        (0, -0.29, 2.26),
        (0.15, 0.07, 0.17),
        inner
    )

    # Coat lapels

    for sign in [-1, 1]:

        cord(
            f"Body_Clothing_Lapel_{sign}",
            [
                (sign * 0.17, -0.24, 2.40),
                (sign * 0.23, -0.34, 2.26),
                (sign * 0.08, -0.39, 2.05)
            ],
            0.035,
            seam
        )

    # Lower coat pockets

    for sign in [-1, 1]:

        sphere(
            f"Body_Clothing_CoatPocket_{sign}",
            (sign * 0.25, -0.29, 1.60),
            (0.13, 0.055, 0.12),
            shirt
        )

        cord(
            f"Body_Clothing_PocketSeam_{sign}",
            [
                (sign * 0.13, -0.32, 1.68),
                (sign * 0.36, -0.32, 1.68)
            ],
            0.012,
            seam
        )

    # Chest pocket

    sphere(
        "Body_Clothing_ChestPocket",
        (0.24, -0.31, 2.12),
        (0.105, 0.045, 0.09),
        shirt
    )

    # Pen

    sphere(
        "Body_Clothing_Pen",
        (0.24, -0.35, 2.22),
        (0.018, 0.018, 0.075),
        pen
    )

    # Front buttons

    for i in range(4):

        sphere(
            f"Body_Clothing_CoatButton_{i}",
            (0, -0.36, 1.98 - i * 0.13),
            (0.025, 0.025, 0.025),
            seam
        )

    print("LAB COAT GENERATED")

    # ===================================
    # DOCTOR MEDICAL ACCESSORIES
    # ===================================

    if args.outfit == "doctor":

        tube = material(
            "Doctor_Stethoscope_Tube",
            (0.025, 0.035, 0.045)
        )

        metal = material(
            "Doctor_Stethoscope_Metal",
            (0.60, 0.65, 0.70),
            roughness=0.25
        )

        badge = material(
            "Doctor_ID_White",
            (0.95, 0.95, 0.95)
        )

        blue = material(
            "Doctor_ID_Blue",
            (0.025, 0.22, 0.65)
        )

        # Stethoscope around the neck

        cord(
            "Body_Clothing_Stethoscope",
            [
                (-0.18, 0.04, 2.46),
                (-0.25, -0.20, 2.36),
                (-0.27, -0.37, 2.14),
                (-0.19, -0.43, 1.94),
                (0, -0.44, 1.87),
                (0.19, -0.43, 1.94),
                (0.27, -0.37, 2.14),
                (0.25, -0.20, 2.36),
                (0.18, 0.04, 2.46)
            ],
            0.026,
            tube
        )

        # Stethoscope chest-piece tube

        cord(
            "Body_Clothing_Stethoscope_Extension",
            [
                (0, -0.44, 1.87),
                (0.04, -0.44, 1.76),
                (0.12, -0.40, 1.70)
            ],
            0.023,
            tube
        )

        # Metallic chest piece

        sphere(
            "Body_Clothing_Stethoscope_Disc",
            (0.12, -0.43, 1.70),
            (0.075, 0.025, 0.075),
            metal
        )

        sphere(
            "Body_Clothing_Stethoscope_Center",
            (0.12, -0.455, 1.70),
            (0.045, 0.012, 0.045),
            tube
        )

        # Medical identification card

        bpy.ops.mesh.primitive_cube_add(
            size=1,
            location=(-0.24, -0.39, 2.12)
        )

        card = bpy.context.object
        card.name = "Body_Clothing_MedicalID"
        card.dimensions = (0.16, 0.035, 0.20)
        card.data.materials.append(badge)

        # ID card blue header

        bpy.ops.mesh.primitive_cube_add(
            size=1,
            location=(-0.24, -0.413, 2.18)
        )

        header = bpy.context.object
        header.name = "Body_Clothing_MedicalID_Header"
        header.dimensions = (0.13, 0.012, 0.035)
        header.data.materials.append(blue)

        # ID card attachment clip

        sphere(
            "Body_Clothing_MedicalID_Clip",
            (-0.24, -0.40, 2.24),
            (0.025, 0.015, 0.025),
            metal
        )

        # Blue inner scrubs

        inner.diffuse_color = (0.025, 0.22, 0.45, 1)

        bsdf = inner.node_tree.nodes.get(
            "Principled BSDF"
        )

        if bsdf:
            bsdf.inputs["Base Color"].default_value = (
                0.025, 0.22, 0.45, 1
            )

        print("STETHOSCOPE GENERATED")
        print("MEDICAL ID GENERATED")
        print("DOCTOR OUTFIT GENERATED")



# ===================================
# SPORTSWEAR OUTFIT
# ===================================

elif args.outfit == "sportswear":

    stripe = material(
        "Sportswear_Stripe",
        (0.92, 0.92, 0.92)
    )

    trim = material(
        "Sportswear_Trim",
        (0.025, 0.035, 0.055)
    )

    # Jersey collar

    sphere(
        "Body_Clothing_JerseyCollar",
        (0, -0.12, 2.40),
        (0.19, 0.16, 0.045),
        trim
    )

    # Jersey side stripes

    for sign in [-1, 1]:

        cord(
            f"Body_Clothing_JerseyStripe_{sign}",
            [
                (sign * 0.27, -0.23, 2.25),
                (sign * 0.36, -0.25, 2.02),
                (sign * 0.29, -0.24, 1.72)
            ],
            0.035,
            stripe
        )

    # Chest logo

    sphere(
        "Body_Clothing_SportsLogo",
        (0.22, -0.35, 2.19),
        (0.065, 0.025, 0.065),
        stripe
    )

    # Jersey number

    bpy.ops.object.text_add(
        location=(0, -0.40, 1.96)
    )

    number = bpy.context.object

    number.name = "Body_Clothing_JerseyNumber"

    number.data.body = "10"
    number.data.align_x = "CENTER"
    number.data.align_y = "CENTER"
    number.data.size = 0.32
    number.data.extrude = 0.002

    number.rotation_euler = (
        1.57079632679,
        0,
        0
    )

    number.data.materials.append(stripe)

    # Convert number into mesh for
    # body proportion compatibility.

    bpy.ops.object.convert(target="MESH")

    print("SPORTSWEAR GENERATED")
    print("JERSEY NUMBER: 10")

# ===================================
# JACKET OUTFIT
# ===================================

elif args.outfit == "jacket":

    inner = material(
        "Jacket_Inner",
        (0.85, 0.85, 0.85)
    )

    trim = material(
        "Jacket_Trim",
        (0.025, 0.035, 0.055)
    )

    metal = material(
        "Jacket_Metal",
        (0.55, 0.58, 0.62),
        roughness=0.3
    )

    # Inner T-shirt

    sphere(
        "Body_Clothing_JacketInner",
        (0, -0.32, 2.23),
        (0.13, 0.07, 0.16),
        inner
    )

    # Jacket collar

    for sign in [-1, 1]:

        cord(
            f"Body_Clothing_JacketCollar_{sign}",
            [
                (sign * 0.08, -0.23, 2.43),
                (sign * 0.20, -0.30, 2.35),
                (sign * 0.10, -0.37, 2.18)
            ],
            0.045,
            trim
        )

    # Front zipper

    cord(
        "Body_Clothing_JacketZipper",
        [
            (0, -0.39, 2.10),
            (0, -0.43, 1.95),
            (0, -0.40, 1.80),
            (0, -0.32, 1.60)
        ],
        0.015,
        metal
    )

    # Zipper pull

    sphere(
        "Body_Clothing_JacketZipperPull",
        (0, -0.43, 2.08),
        (0.025, 0.025, 0.055),
        metal
    )

    # Jacket pockets

    for sign in [-1, 1]:

        sphere(
            f"Body_Clothing_JacketPocket_{sign}",
            (sign * 0.23, -0.29, 1.75),
            (0.13, 0.06, 0.11),
            shirt
        )

        cord(
            f"Body_Clothing_JacketPocketSeam_{sign}",
            [
                (sign * 0.15, -0.36, 1.84),
                (sign * 0.29, -0.34, 1.72)
            ],
            0.018,
            trim
        )

    # Bottom waistband

    sphere(
        "Body_Clothing_JacketWaistband",
        (0, 0, 1.48),
        (0.38, 0.25, 0.075),
        trim
    )

    print("JACKET GENERATED")


# SAVE AND RENDER

destination = ASSETS / (
    f"character_{args.hair}_{args.outfit}.blend"
)

preview = OUTPUT / (
    f"character_{args.hair}_{args.outfit}_preview.png"
)

scene.render.filepath = str(preview)

bpy.ops.wm.save_as_mainfile(
    filepath=str(destination)
)

bpy.ops.render.render(write_still=True)

print("=" * 50)
print("TOONFORGE CLOTHING ENGINE SUCCESS")
print("Outfit:", args.outfit)
print("Hairstyle:", args.hair)
print("Character:", destination)
print("Preview:", preview)
print("=" * 50)
