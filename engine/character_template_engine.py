from mathutils import Matrix, Vector
import bpy
import sys
import json
import argparse
import re

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ENGINE = ROOT / "engine"
sys.path.insert(0, str(ENGINE))
from accessory_engine import create_glasses, create_backpack
from facial_hair_engine import create_facial_hair
from character_validator import validate_character
CONFIG = ROOT / "config/characters"
ASSETS = ROOT / "assets/characters/templates"
OUTPUT = ROOT / "outputs/character_templates"

ASSETS.mkdir(parents=True, exist_ok=True)
OUTPUT.mkdir(parents=True, exist_ok=True)

# ===================================
# COMMAND LINE
# ===================================

argv = sys.argv
argv = argv[argv.index("--") + 1:] if "--" in argv else []

parser = argparse.ArgumentParser()

parser.add_argument(
    "--template",
    default="gamer"
)

parser.add_argument(
    "--no-preview",
    action="store_true"
)

args = parser.parse_args(argv)

# ===================================
# LOAD CONFIGURATION
# ===================================

if not re.fullmatch(r"[A-Za-z0-9_-]+", args.template):
    raise ValueError("Invalid template name")

config_path = CONFIG / f"{args.template}.json"

if not config_path.exists():
    raise FileNotFoundError(config_path)

config = json.loads(
    config_path.read_text(encoding="utf-8-sig")
)
# ===================================
# CENTRALIZED SCHEMA VALIDATION
# ===================================

validation_errors = validate_character(config)

if validation_errors:

    print("CHARACTER VALIDATION FAILED")

    for error in validation_errors:
        print("ERROR:", error)

    raise ValueError("Invalid character configuration")

print("CHARACTER VALIDATION PASSED")

character_id = config["id"]

if not re.fullmatch(r"[A-Za-z0-9_-]+", character_id):
    raise ValueError("Invalid character ID")

body_config = config["body"]
hair_config = config["hair"]
clothing_config = config["clothing"]

hair_style = hair_config["style"]

if hair_style not in {
    "short", "side_swept", "spiky"
}:
    raise ValueError("Unsupported hairstyle")
outfit_mapping = {
    "hoodie": "gamer",
    "gamer": "gamer",
    "casual": "casual",
    "formal": "formal",
    "lab_coat": "lab_coat",
    "sportswear": "sportswear",
    "jacket": "jacket",
    "doctor": "doctor"
}
outfit = outfit_mapping.get(
    clothing_config["style"]
)

if outfit is None:
    raise ValueError("Unsupported clothing style")
accessories = config.get("accessories", [])

allowed_accessories = {
    "headphones",
    "round_glasses",
    "rectangular_glasses",
    "backpack"
}

unsupported = set(accessories) - allowed_accessories

if unsupported:
    raise ValueError(
        f"Unsupported accessories: {unsupported}"
    )

if "headphones" in accessories and outfit != "gamer":
    raise ValueError(
        "Headphones currently require gamer outfit"
    )

print("SELECTED ACCESSORIES:", accessories)

# Body proportions will be implemented
# separately in Phase 10.7.3.

height_scale = float(
    body_config.get("height_scale", 1.0)
)

width_scale = float(
    body_config.get("width_scale", 1.0)
)

head_scale = float(
    body_config.get("head_scale", 1.0)
)

for name, value in {
    "height_scale": height_scale,
    "width_scale": width_scale,
    "head_scale": head_scale
}.items():

    if not 0.7 <= value <= 1.4:
        raise ValueError(
            f"{name} must be between 0.7 and 1.4"
        )

print("BODY HEIGHT:", height_scale)
print("BODY WIDTH:", width_scale)
print("HEAD SIZE:", head_scale)

# ===================================
# REUSE EXISTING ENGINE CODE
# ===================================

def execute_section(filename, start, end, context):

    path = ENGINE / filename

    source = path.read_text(
        encoding="utf-8-sig"
    )

    start_index = (
        source.index(start)
        if start else 0
    )

    end_index = source.index(
        end, start_index
    )

    section = source[start_index:end_index]

    context["__file__"] = str(path)
    context["__name__"] = "__main__"

    exec(
        compile(section, str(path), "exec"),
        context
    )


# ===================================
# GENERATE BASE CHARACTER
# ===================================

# Start from a clean scene.

bpy.ops.wm.read_factory_settings(
    use_empty=True
)

# Ensure the scene has a world.

if bpy.context.scene.world is None:

    bpy.context.scene.world = (
        bpy.data.worlds.new("Template World")
    )

execute_section(
    "advanced_character_engine.py",
    None,
    'preview = OUTPUT / "advanced_character_preview.png"',
    {}
)

print("BASE CHARACTER GENERATED")

# ===================================
# GENERATE HAIR
# ===================================

import math

from mathutils import Vector
from types import SimpleNamespace

scene = bpy.context.scene

hair_context = {
    "bpy": bpy,
    "math": math,
    "Vector": Vector,
    "scene": scene,
    "args": SimpleNamespace(
        style=hair_style,
        color="black"
    )
}

execute_section(
    "hair_engine.py",
    "colors = {",
    "destination = ASSETS /",
    hair_context
)

print("HAIR GENERATED:", hair_style)

# ===================================
# GENERATE CLOTHING
# ===================================

clothing_context = {
    "bpy": bpy,
    "math": math,
    "scene": scene,
    "args": SimpleNamespace(
        outfit=outfit,
        hair=hair_style
    )
}

execute_section(
    "clothing_engine.py",
    "def material(",
    "destination = ASSETS /",
    clothing_context
)

print("CLOTHING GENERATED:", outfit)

# ===================================
# HEX COLOR CONVERSION
# ===================================

def hex_to_linear(value):

    value = value.lstrip("#")

    if not re.fullmatch(
        r"[0-9A-Fa-f]{6}", value
    ):
        raise ValueError(
            f"Invalid HEX color: {value}"
        )

    rgb = [
        int(value[i:i+2], 16) / 255.0
        for i in (0, 2, 4)
    ]

    def linear(c):

        if c <= 0.04045:
            return c / 12.92

        return ((c + 0.055) / 1.055) ** 2.4

    return tuple(linear(c) for c in rgb)


def update_material(name, color):

    mat = bpy.data.materials.get(name)

    if mat is None:
        raise RuntimeError(
            f"Material not found: {name}"
        )

    mat.diffuse_color = (*color, 1)

    if mat.use_nodes:

        shader = mat.node_tree.nodes.get(
            "Principled BSDF"
        )

        if shader:

            shader.inputs[
                "Base Color"
            ].default_value = (*color, 1)

    print("MATERIAL UPDATED:", name)


# ===================================
# CUSTOM SKIN COLOR
# ===================================

skin_color = hex_to_linear(
    body_config["skin_color"]
)

update_material(
    "Skin",
    skin_color
)

update_material(
    "Skin Shadow",
    tuple(c * 0.65 for c in skin_color)
)
# ===================================
# CUSTOM EYE COLOR
# ===================================

face_config = config.get("face", {})

eye_color = face_config.get("eye_color")

if eye_color is not None:

    update_material(
        "Brown Iris",
        hex_to_linear(eye_color)
    )

    print("EYE COLOR APPLIED:", eye_color)

else:

    print("DEFAULT EYE COLOR PRESERVED")
# ===================================
# CUSTOM HAIR COLOR
# ===================================

update_material(
    "Hair_Material",
    hex_to_linear(hair_config["color"])
)

# ===================================
# CUSTOM CLOTHING COLORS
# ===================================

primary = hex_to_linear(
    clothing_config["primary_color"]
)

secondary = hex_to_linear(
    clothing_config["secondary_color"]
)

update_material(
    "Outfit_Shirt",
    primary
)

update_material(
    "Outfit_Pants",
    secondary
)

# ===================================
# ACCESSORY CONTROL
# ===================================

if "headphones" not in accessories:

    for obj in list(scene.objects):

        if obj.name.startswith(
            "Head_Accessory_"
        ):

            bpy.data.objects.remove(
                obj,
                do_unlink=True
            )

    print("HEADPHONES DISABLED")

else:

    print("HEADPHONES ENABLED")
# ===================================
# GLASSES CUSTOMIZATION
# ===================================

if (
    "round_glasses" in accessories
    and "rectangular_glasses" in accessories
):
    raise ValueError(
        "Select only one glasses style"
    )

if "round_glasses" in accessories:

    create_glasses("round")

elif "rectangular_glasses" in accessories:

    create_glasses("rectangular")

else:

    print("GLASSES DISABLED")
# ===================================
# BACKPACK CUSTOMIZATION
# ===================================

if "backpack" in accessories:

    create_backpack()

else:

    print("BACKPACK DISABLED")
# ===================================
# FACIAL HAIR CUSTOMIZATION
# ===================================

face_config = config.get("face", {})

facial_hair_style = face_config.get(
    "facial_hair", "none"
)

facial_hair_color = face_config.get(
    "facial_hair_color",
    config.get("hair", {}).get("color", "#30251F")
)

create_facial_hair(
    style=facial_hair_style,
    color=hex_to_linear(facial_hair_color)
)
# ===================================
# BODY PROPORTION CUSTOMIZATION
# ===================================

def is_head_component(obj):

    name = obj.name

    return (
        name == "Head"
        or name.startswith("Head_")
        or name.startswith("Left_Eye")
        or name.startswith("Right_Eye")
        or name in {
            "Left_Pupil",
            "Right_Pupil",
            "Mouth",
            "Tongue"
        }
    )


character_objects = [
    obj for obj in scene.objects
    if obj.type in {"MESH", "CURVE"}
    and obj.name != "Ground"
]

head_pivot = Vector((0, 0, 2.65))

# Scale the complete character around
# the ground origin.

body_transform = Matrix.Diagonal((
    width_scale,
    width_scale,
    height_scale,
    1.0
))

# Scale the head around the neck pivot.

head_transform = (
    Matrix.Translation(head_pivot)
    @ Matrix.Scale(head_scale, 4)
    @ Matrix.Translation(-head_pivot)
)

bpy.context.view_layer.update()

original_matrices = {
    obj.name: obj.matrix_world.copy()
    for obj in character_objects
}

for obj in character_objects:

    if obj.parent is not None:
        raise RuntimeError(
            f"Unexpected parent: {obj.name}"
        )

    transform = body_transform

    if is_head_component(obj):

        transform = (
            body_transform @ head_transform
        )

    # Bake the affine transformation into
    # geometry to preserve rotated limbs.

    obj.data = obj.data.copy()

    obj.data.transform(
        transform @ original_matrices[obj.name]
    )

    obj.matrix_world = Matrix.Identity(4)

bpy.context.view_layer.update()

# Store transformed animation pivot positions
# for future animation engine integration.

scene["head_pivot"] = list(
    body_transform @ head_pivot
)

for side, sign in [
    ("Left", -1),
    ("Right", 1)
]:

    pivots = {
        "shoulder": (sign * 0.4, 0, 2.3),
        "elbow": (sign * 0.85, 0, 1.85),
        "wrist": (sign * 0.7, 0, 1.45)
    }

    for joint, position in pivots.items():

        scene[f"{side}_{joint}_pivot"] = list(
            body_transform @ Vector(position)
        )

print("BODY PROPORTIONS APPLIED")
print("SCALED OBJECTS:", len(character_objects))
print("HEAD PIVOT:", list(scene["head_pivot"]))


# ===================================
# CHARACTER METADATA
# ===================================

scene["character_id"] = character_id

scene["character_name"] = config["name"]

scene["character_template"] = json.dumps(
    config
)

scene["character_version"] = config.get(
    "version", "1.0"
)

# ===================================
# VERIFY REQUIRED OBJECTS
# ===================================

required = [
    "Head",
    "Body",
    "Neck_Mesh",
    "Left_Eye",
    "Right_Eye",
    "Left_Pupil",
    "Right_Pupil",
    "Mouth",
    "Tongue",
    "Head_Left_Eyebrow",
    "Head_Right_Eyebrow",
    "Left_Upper_Arm",
    "Right_Upper_Arm",
    "Left_Forearm",
    "Right_Forearm",
    "Left_Hand",
    "Right_Hand",
    "Head_Hair_Scalp"
]

for name in required:

    if bpy.data.objects.get(name) is None:

        raise RuntimeError(
            f"Required object missing: {name}"
        )

print("REQUIRED OBJECTS VERIFIED:", len(required))

# ===================================
# RENDER SETTINGS
# ===================================

scene.render.engine = "BLENDER_EEVEE_NEXT"

scene.render.resolution_x = 360
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100

scene.render.fps = 30

scene.camera.data.ortho_scale = 7.2

scene.render.image_settings.file_format = "PNG"

# ===================================
# SAVE CHARACTER
# ===================================

destination = ASSETS / f"{character_id}.blend"

preview = OUTPUT / f"{character_id}_preview.png"

scene.render.filepath = str(preview)

# Avoid creating unnecessary .blend1 backups.

bpy.context.preferences.filepaths.save_version = 0

bpy.ops.wm.save_as_mainfile(
    filepath=str(destination)
)

if not args.no_preview:

    bpy.ops.render.render(
        write_still=True
    )

print("=" * 50)
print("TOONFORGE CHARACTER TEMPLATE SUCCESS")
print("Character ID:", character_id)
print("Character:", config["name"])
print("Hair:", hair_style)
print("Outfit:", outfit)
print("Objects:", len(scene.objects))
print("Saved:", destination)

if not args.no_preview:
    print("Preview:", preview)

print("=" * 50)
