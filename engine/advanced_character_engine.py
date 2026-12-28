
import bpy
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/characters"
OUTPUT = ROOT / "outputs"

ASSETS.mkdir(parents=True, exist_ok=True)
OUTPUT.mkdir(parents=True, exist_ok=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)


# ===================================
# MATERIAL ENGINE
# ===================================

def material(name, color, roughness=0.65):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*color, 1)

    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness

    return mat


skin = material("Skin", (0.72, 0.42, 0.25))
skin_dark = material("Skin Shadow", (0.48, 0.24, 0.13))
white = material("Eye White", (0.98, 0.98, 0.98))
black = material("Pupil Black", (0.015, 0.015, 0.02))
iris = material("Brown Iris", (0.20, 0.09, 0.035))
shirt = material("Blue Shirt", (0.035, 0.22, 0.65))
shirt_dark = material("Shirt Trim", (0.02, 0.10, 0.32))
pants = material("Dark Denim", (0.035, 0.055, 0.10))
shoe = material("Sneaker", (0.85, 0.87, 0.90))
sole = material("Shoe Sole", (0.12, 0.13, 0.15))
mouth = material("Mouth", (0.10, 0.025, 0.025))
tongue = material("Tongue", (0.80, 0.12, 0.20))
ground_mat = material("Studio Ground", (0.24, 0.30, 0.40))


# ===================================
# GEOMETRY ENGINE
# ===================================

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


def limb(name, start, end, radius, mat):
    start = Vector(start)
    end = Vector(end)

    direction = end - start

    obj = sphere(
        name,
        (start + end) / 2,
        (radius, radius, direction.length / 2 + radius * 0.4),
        mat
    )

    obj.rotation_euler = direction.to_track_quat(
        "Z", "Y"
    ).to_euler()

    return obj


# ===================================
# HEAD AND FACE
# ===================================

sphere(
    "Head_Outline",
    (0, 0, 3.2),
    (0.68, 0.49, 0.79),
    skin_dark
)

sphere(
    "Head",
    (0, -0.045, 3.2),
    (0.67, 0.49, 0.78),
    skin
)

for side, sign in [("Left", -1), ("Right", 1)]:

    x = sign * 0.25

    sphere(
        f"{side}_Eye",
        (x, -0.465, 3.32),
        (0.175, 0.045, 0.205),
        skin_dark
    )

    sphere(
        f"{side}_Eye_White",
        (x, -0.490, 3.32),
        (0.145, 0.040, 0.175),
        white
    )

    sphere(
        f"{side}_Eye_Iris",
        (x, -0.528, 3.32),
        (0.085, 0.016, 0.115),
        iris
    )

    sphere(
        f"{side}_Pupil",
        (x, -0.543, 3.32),
        (0.048, 0.010, 0.078),
        black
    )

    sphere(
        f"{side}_Eye_Highlight",
        (x - 0.025, -0.553, 3.37),
        (0.021, 0.008, 0.024),
        white
    )

    sphere(
        f"Head_{side}_Eyebrow",
        (x, -0.49, 3.63),
        (0.165, 0.040, 0.032),
        black
    )

    sphere(
        f"Head_{side}_Ear",
        (sign * 0.66, 0, 3.18),
        (0.15, 0.12, 0.23),
        skin
    )

    sphere(
        f"Head_{side}_Inner_Ear",
        (sign * 0.69, -0.10, 3.18),
        (0.075, 0.035, 0.13),
        skin_dark
    )


sphere(
    "Head_Nose",
    (0, -0.525, 3.13),
    (0.095, 0.085, 0.115),
    skin
)

sphere(
    "Mouth",
    (0, -0.49, 2.91),
    (0.22, 0.075, 0.085),
    mouth
)

sphere(
    "Tongue",
    (0, -0.55, 2.88),
    (0.10, 0.025, 0.035),
    tongue
)


# ===================================
# BODY
# ===================================

sphere(
    "Neck_Mesh",
    (0, 0, 2.47),
    (0.19, 0.18, 0.30),
    skin
)

sphere(
    "Body_Outline",
    (0, 0, 1.95),
    (0.51, 0.31, 0.62),
    shirt_dark
)

sphere(
    "Body",
    (0, -0.035, 1.95),
    (0.50, 0.32, 0.61),
    shirt
)

sphere(
    "Body_Collar",
    (0, -0.05, 2.40),
    (0.24, 0.21, 0.085),
    shirt_dark
)

sphere(
    "Body_Waist",
    (0, 0, 1.40),
    (0.36, 0.25, 0.16),
    pants
)


# ===================================
# ARMS AND LEGS
# ===================================

for side, sign in [("Left", -1), ("Right", 1)]:

    shoulder = (sign * 0.4, 0, 2.3)
    elbow = (sign * 0.85, 0, 1.85)
    wrist = (sign * 0.7, 0, 1.45)

    limb(
        f"{side}_Upper_Arm",
        shoulder,
        elbow,
        0.155,
        shirt
    )

    limb(
        f"{side}_Forearm",
        elbow,
        wrist,
        0.115,
        skin
    )

    sphere(
        f"{side}_Hand",
        (sign * 0.7, 0, 1.36),
        (0.14, 0.12, 0.17),
        skin
    )

    limb(
        f"{side}_Leg",
        (sign * 0.24, 0, 1.35),
        (sign * 0.24, 0, 0.25),
        0.16,
        pants
    )

    sphere(
        f"{side}_Shoe",
        (sign * 0.24, -0.13, 0.15),
        (0.19, 0.31, 0.14),
        shoe
    )

    sphere(
        f"{side}_Shoe_Sole",
        (sign * 0.24, -0.13, 0.065),
        (0.195, 0.315, 0.055),
        sole
    )


# ===================================
# STUDIO ENVIRONMENT
# ===================================

bpy.ops.mesh.primitive_plane_add(
    size=200,
    location=(0, 0, 0)
)

ground = bpy.context.object
ground.name = "Ground"
ground.data.materials.append(ground_mat)


# ===================================
# CAMERA
# ===================================

bpy.ops.object.camera_add(
    location=(0, -10, 3.0)
)

camera = bpy.context.object
camera.name = "Main_Camera"

camera.rotation_euler = (
    Vector((0, 0, 2.0)) - camera.location
).to_track_quat("-Z", "Y").to_euler()

camera.data.type = "ORTHO"
camera.data.ortho_scale = 5.2

scene = bpy.context.scene
scene.camera = camera


# ===================================
# LIGHTING
# ===================================

def area_light(name, location, power, size, color):
    bpy.ops.object.light_add(
        type="AREA",
        location=location
    )

    light = bpy.context.object
    light.name = name
    light.data.energy = power
    light.data.shape = "DISK"
    light.data.size = size
    light.data.color = color

    light.rotation_euler = (
        Vector((0, 0, 2)) - light.location
    ).to_track_quat("-Z", "Y").to_euler()


area_light(
    "Key_Light",
    (-3, -4, 6),
    650, 5,
    (1.0, 0.88, 0.76)
)

area_light(
    "Fill_Light",
    (3, -3, 4),
    350, 4,
    (0.76, 0.86, 1.0)
)

area_light(
    "Rim_Light",
    (0, 3, 5),
    550, 3,
    (1.0, 1.0, 1.0)
)


# ===================================
# RENDER SETTINGS
# ===================================

scene.render.engine = "BLENDER_EEVEE_NEXT"

scene.render.resolution_x = 540
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.render.fps = 30

scene.world.color = (0.25, 0.25, 0.25)
scene.view_settings.view_transform = "AgX"

scene.render.image_settings.file_format = "PNG"

preview = OUTPUT / "advanced_character_preview.png"
destination = ASSETS / "character_advanced_01.blend"

scene.render.filepath = str(preview)

bpy.ops.wm.save_as_mainfile(
    filepath=str(destination)
)

bpy.ops.render.render(write_still=True)

print("=" * 50)
print("TOONFORGE ADVANCED CHARACTER SUCCESS")
print("Character:", destination)
print("Preview:", preview)
print("=" * 50)
