
import bpy
import math
import argparse
import sys
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/characters"
OUTPUT = ROOT / "outputs"

# Command-line arguments
argv = sys.argv
argv = argv[argv.index("--") + 1:] if "--" in argv else []

parser = argparse.ArgumentParser()
parser.add_argument(
    "--style",
    choices=["short", "side_swept", "spiky"],
    default="side_swept"
)
parser.add_argument(
    "--color",
    choices=["black", "brown", "blonde"],
    default="black"
)
args = parser.parse_args(argv)

SOURCE = ASSETS / "character_advanced_01.blend"

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))

scene = bpy.context.scene

# ===================================
# HAIR MATERIAL
# ===================================

colors = {
    "black": (0.018, 0.012, 0.009),
    "brown": (0.16, 0.065, 0.025),
    "blonde": (0.65, 0.39, 0.10)
}

color = colors[args.color]

hair_mat = bpy.data.materials.new("Hair_Material")
hair_mat.use_nodes = True
hair_mat.diffuse_color = (*color, 1)

shader = hair_mat.node_tree.nodes.get("Principled BSDF")
shader.inputs["Base Color"].default_value = (*color, 1)
shader.inputs["Roughness"].default_value = 0.78
shader.inputs["Specular IOR Level"].default_value = 0.22

# ===================================
# REMOVE PREVIOUS HAIR
# ===================================

for obj in list(scene.objects):
    if obj.name.startswith("Head_Hair_"):
        bpy.data.objects.remove(obj, do_unlink=True)

# ===================================
# HAIR GEOMETRY
# ===================================

def hair_piece(name, location, scale, rotation=(0, 0, 0)):

    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=32,
        ring_count=24,
        location=location
    )

    obj = bpy.context.object
    obj.name = "Head_Hair_" + name
    obj.scale = scale

    obj.rotation_euler = tuple(
        math.radians(v) for v in rotation
    )

    obj.data.materials.append(hair_mat)

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    return obj


# ===================================
# SCALP CAP WITH CUSTOM HAIRLINE
# ===================================

def create_scalp():

    vertices = [(0, -0.015, 4.03)]
    faces = []

    segments = 64
    rings = 24

    for r in range(1, rings + 1):

        for i in range(segments):

            phi = 2 * math.pi * i / segments

            front = (1 - math.sin(phi)) / 2

            # Higher hairline at the front,
            # lower coverage at the back.
            limit = 1.95 - 1.12 * front

            theta = limit * r / rings

            x = 0.70 * math.sin(theta) * math.cos(phi)

            y = (
                -0.015
                + 0.535 * math.sin(theta) * math.sin(phi)
            )

            z = 3.2 + 0.83 * math.cos(theta)

            vertices.append((x, y, z))

    for i in range(segments):

        faces.append((
            0,
            1 + i,
            1 + (i + 1) % segments
        ))

    for r in range(rings - 1):

        for i in range(segments):

            a = 1 + r * segments + i
            b = 1 + r * segments + (i + 1) % segments

            c = b + segments
            d = a + segments

            faces.append((a, d, c, b))

    mesh = bpy.data.meshes.new("Hair_Scalp_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()

    obj = bpy.data.objects.new(
        "Head_Hair_Scalp",
        mesh
    )

    scene.collection.objects.link(obj)
    obj.data.materials.append(hair_mat)

    for polygon in mesh.polygons:
        polygon.use_smooth = True

    solidify = obj.modifiers.new(
        "Hair_Thickness",
        "SOLIDIFY"
    )

    solidify.thickness = 0.025

    return obj


create_scalp()

# ===================================
# SHORT HAIRSTYLE
# ===================================

if args.style == "short":

    for i in range(9):

        x = (i - 4) * 0.115

        hair_piece(
            f"Short_{i}",
            (
                x,
                -0.22,
                3.94 - abs(x) * 0.28
            ),
            (0.105, 0.29, 0.105),
            (15, -22 + i * 4, -12)
        )

    for i in range(7):

        x = (i - 3) * 0.14

        hair_piece(
            f"CrownLayer_{i}",
            (
                x,
                0.02,
                3.99 - abs(x) * 0.24
            ),
            (0.12, 0.25, 0.10),
            (8, -15, -10)
        )

elif args.style == "side_swept":

    hair_piece(
        "Sweep_Main",
        (-0.08, -0.10, 3.98),
        (0.55, 0.38, 0.18),
        (0, -12, 0)
    )

    for i in range(8):

        hair_piece(
            f"Sweep_{i}",
            (
                -0.38 + i * 0.105,
                -0.30,
                3.99 - i * 0.021
            ),
            (0.24, 0.18, 0.095),
            (5, -32, -20)
        )

    for i in range(5):

        hair_piece(
            f"Sweep_Crown_{i}",
            (
                -0.28 + i * 0.14,
                0.04,
                4.02 - i * 0.018
            ),
            (0.22, 0.24, 0.085),
            (5, -25, -15)
        )



elif args.style == "spiky":

    for i in range(7):

        x = (i - 3) * 0.16

        hair_piece(
            f"Spike_{i}",
            (x, -0.13, 4.03 - abs(x) * 0.25),
            (0.12, 0.17, 0.30),
            (-15, (i - 3) * 12, 0)
        )

# ===================================
# SAVE AND RENDER
# ===================================

# Continuous sculpted hairstyle
if args.style in ("short", "side_swept"):

    pieces = [
        obj for obj in scene.objects
        if obj.name.startswith("Head_Hair_")
        and obj.name != "Head_Hair_Scalp"
        and obj.type == "MESH"
    ]

    if pieces:

        bpy.ops.object.select_all(action="DESELECT")

        for obj in pieces:
            obj.select_set(True)

        bpy.context.view_layer.objects.active = pieces[0]

        bpy.ops.object.join()

        hair = bpy.context.object
        hair.name = "Head_Hair_Sculpted"

        bpy.ops.object.transform_apply(
            location=False,
            rotation=True,
            scale=True
        )

        remesh = hair.modifiers.new(
            "Continuous_Hair_Surface",
            "REMESH"
        )

        remesh.mode = "VOXEL"
        remesh.voxel_size = 0.018

        bpy.ops.object.modifier_apply(
            modifier=remesh.name
        )

        smooth = hair.modifiers.new(
            "Hair_Surface_Smoothing",
            "SMOOTH"
        )

        smooth.factor = 0.65
        smooth.iterations = 12

        bpy.ops.object.modifier_apply(
            modifier=smooth.name
        )

        for polygon in hair.data.polygons:
            polygon.use_smooth = True

        print("CONTINUOUS HAIRSTYLE GENERATED")


destination = ASSETS / (
    f"character_advanced_{args.style}.blend"
)

preview = OUTPUT / (
    f"character_{args.style}_preview.png"
)

scene.render.filepath = str(preview)

bpy.ops.wm.save_as_mainfile(
    filepath=str(destination)
)

bpy.ops.render.render(write_still=True)

print("=" * 50)
print("TOONFORGE HAIR ENGINE SUCCESS")
print("Style:", args.style)
print("Color:", args.color)
print("Character:", destination)
print("Preview:", preview)
print("=" * 50)
