<CodeBlock language="python" editable>
import bpy
import math
from pathlib import Path

Project paths
ROOT = Path(file).resolve().parents[1]
OUTPUT = ROOT / "outputs"
ASSETS = ROOT / "assets" / "characters"

OUTPUT.mkdir(parents=True, exist_ok=True)
ASSETS.mkdir(parents=True, exist_ok=True)
Clear default scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
Create materials
def material(name, color):
mat = bpy.data.materials.new(name)
mat.diffuse_color = (*color, 1.0)
mat.use_nodes = True

shader = mat.node_tree.nodes.get("Principled BSDF")
shader.inputs["Base Color"].default_value = (*color, 1.0)
shader.inputs["Roughness"].default_value = 0.8

return mat

white = material("Skin", (0.95, 0.95, 0.9))
black = material("Outline", (0.015, 0.015, 0.02))
blue = material("Blue Shirt", (0.04, 0.32, 0.85))
red = material("Tongue", (0.9, 0.12, 0.2))
ground_mat = material("Ground", (0.45, 0.62, 0.72))
Create sphere
def sphere(name, location, scale, mat):
bpy.ops.mesh.primitive_uv_sphere_add(
segments=32,
ring_count=16,
location=location
)

obj = bpy.context.object
obj.name = name
obj.scale = scale
obj.data.materials.append(mat)

for polygon in obj.data.polygons:
polygon.use_smooth = True

return obj
Create limbs
def limb(name, start, end, radius, mat):
from mathutils import Vector

start = Vector(start)
end = Vector(end)

direction = end - start
midpoint = (start + end) / 2

bpy.ops.mesh.primitive_cylinder_add(
vertices=24,
radius=radius,
depth=direction.length,
location=midpoint
)

obj = bpy.context.object
obj.name = name

obj.rotation_euler = direction.to_track_quat(
"Z", "Y"
).to_euler()

obj.data.materials.append(mat)

return obj
Head
sphere(
"Head_Outline",
(0, 0, 3.2),
(0.88, 0.43, 0.88),
black
)

sphere(
"Head",
(0, -0.035, 3.2),
(0.83, 0.43, 0.83),
white
)
Eyes
for side, x in [("Left", -0.27), ("Right", 0.27)]:

sphere(
f"{side}_Eye",
(x, -0.44, 3.32),
(0.16, 0.065, 0.23),
black
)

sphere(
f"{side}_Eye_White",
(x, -0.49, 3.32),
(0.125, 0.045, 0.19),
white
)

sphere(
f"{side}_Pupil",
(x + 0.02, -0.53, 3.31),
(0.065, 0.035, 0.10),
black
)
Mouth
mouth = sphere(
"Mouth",
(0, -0.45, 2.94),
(0.25, 0.06, 0.12),
black
)

sphere(
"Tongue",
(0, -0.505, 2.89),
(0.12, 0.025, 0.04),
red
)
Body
sphere(
"Body_Outline",
(0, 0, 1.95),
(0.53, 0.31, 0.72),
black
)

sphere(
"Body",
(0, -0.025, 1.95),
(0.48, 0.31, 0.67),
blue
)
Arms
limb(
"Left_Upper_Arm",
(-0.4, 0, 2.3),
(-0.85, 0, 1.85),
0.065,
black
)

limb(
"Left_Forearm",
(-0.85, 0, 1.85),
(-0.7, 0, 1.45),
0.065,
black
)

limb(
"Right_Upper_Arm",
(0.4, 0, 2.3),
(0.85, 0, 1.85),
0.065,
black
)

limb(
"Right_Forearm",
(0.85, 0, 1.85),
(0.7, 0, 1.45),
0.065,
black
)
Hands
sphere("Left_Hand", (-0.7, 0, 1.4),
(0.12, 0.12, 0.12), white)

sphere("Right_Hand", (0.7, 0, 1.4),
(0.12, 0.12, 0.12), white)
Legs
for side, x in [("Left", -0.24), ("Right", 0.24)]:

limb(
f"{side}_Leg",
(x, 0, 1.35),
(x, 0, 0.25),
0.075,
black
)

sphere(
f"{side}_Shoe",
(x, -0.12, 0.15),
(0.16, 0.25, 0.12),
black
)
Ground
bpy.ops.mesh.primitive_plane_add(
size=200,
location=(0, 0, 0)
)

ground = bpy.context.object
ground.name = "Ground"
ground.data.materials.append(ground_mat)
Camera
from mathutils import Vector

bpy.ops.object.camera_add(
location=(0, -10, 3.5)
)

camera = bpy.context.object
camera.name = "Main_Camera"

target = Vector((0, 0, 2.0))
direction = target - camera.location

camera.rotation_euler = direction.to_track_quat(
"-Z", "Y"
).to_euler()

camera.data.type = "ORTHO"
camera.data.ortho_scale = 5.2

bpy.context.scene.camera = camera
Lighting
def area_light(name, location, power, size):
bpy.ops.object.light_add(
type="AREA",
location=location
)

light = bpy.context.object
light.name = name
light.data.energy = power
light.data.shape = "DISK"
light.data.size = size

direction = Vector((0, 0, 2)) - light.location
light.rotation_euler = direction.to_track_quat(
"-Z", "Y"
).to_euler()

area_light("Key_Light", (-3, -4, 6), 700, 5)
area_light("Fill_Light", (3, -2, 4), 350, 4)
area_light("Back_Light", (0, 3, 5), 500, 3)
Render settings
scene = bpy.context.scene

scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 540
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.render.fps = 30

scene.world.color = (0.3, 0.3, 0.3)

scene.view_settings.view_transform = "Standard"

scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(
OUTPUT / "character_preview.png"
)
Save reusable Blender scene
bpy.ops.wm.save_as_mainfile(
filepath=str(ASSETS / "character_01.blend")
)
Render character preview
bpy.ops.render.render(write_still=True)

print("=" * 50)
print("TOONFORGE CHARACTER GENERATED SUCCESSFULLY")
print("Preview:", OUTPUT / "character_preview.png")
print("Blender file:", ASSETS / "character_01.blend")
print("=" * 50)
</CodeBlock>