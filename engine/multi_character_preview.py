import bpy
import sys
import runpy

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from adaptive_collision_engine import (
    arrange_animation_safe,
    verify_animation_spacing
)

from multi_character_positioning_engine import actor_bounds

context = runpy.run_path(
    str(ROOT / "engine/test_three_character_audio.py")
)

scene = context["scene"]
actors = context["actors"]

arrange_animation_safe(
    scene,
    actors,
    safety_gap=0.25
)

spacing = verify_animation_spacing(
    scene,
    actors
)

assert spacing["collision_frames"] == 0

minimum = Vector((float("inf"),) * 3)
maximum = Vector((float("-inf"),) * 3)

for frame in range(
    scene.frame_start,
    scene.frame_end + 1
):

    scene.frame_set(frame)

    for actor in actors:

        bounds = actor_bounds(actor)

        for axis in range(3):

            minimum[axis] = min(
                minimum[axis],
                bounds["minimum"][axis]
            )

            maximum[axis] = max(
                maximum[axis],
                bounds["maximum"][axis]
            )

scene.frame_set(1)

center = (minimum + maximum) / 2
width = maximum.x - minimum.x
height = maximum.z - minimum.z

# Ground

bpy.ops.mesh.primitive_plane_add(
    size=200,
    location=(0, 0, -0.025)
)

ground = bpy.context.object
ground.name = "Preview_Ground"

material = bpy.data.materials.new(
    "Studio_Ground"
)

material.diffuse_color = (
    0.12, 0.16, 0.23, 1
)

ground.data.materials.append(material)

# Camera

bpy.ops.object.camera_add(
    location=(
        center.x,
        minimum.y - 20,
        center.z
    )
)

camera = bpy.context.object
camera.name = "Multi_Character_Camera"

direction = center - camera.location

camera.rotation_euler = (
    direction.to_track_quat("-Z", "Y").to_euler()
)

camera.data.type = "ORTHO"

camera.data.ortho_scale = max(
    width * 1.18,
    height * (16 / 9) * 1.18
)

scene.camera = camera

# Studio lighting

def add_light(name, location, energy, size):

    bpy.ops.object.light_add(
        type="AREA",
        location=location
    )

    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size

    light.rotation_euler = (
        (center - light.location)
        .to_track_quat("-Z", "Y")
        .to_euler()
    )


add_light(
    "Key_Light",
    (-5, -8, 9),
    2200,
    7
)

add_light(
    "Fill_Light",
    (5, -6, 6),
    1400,
    6
)

add_light(
    "Rim_Light",
    (0, 5, 8),
    1800,
    5
)

scene.world = bpy.data.worlds.new(
    "Preview_World"
)

scene.world.use_nodes = True

scene.world.node_tree.nodes[
    "Background"
].inputs[0].default_value = (
    0.18, 0.22, 0.30, 1
)

scene.world.node_tree.nodes[
    "Background"
].inputs[1].default_value = 0.5

scene.render.engine = "BLENDER_EEVEE_NEXT"

scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100

scene.render.image_settings.file_format = "PNG"

output = ROOT / "outputs/multi_character"
output.mkdir(parents=True, exist_ok=True)

blend_path = output / "multi_character_preview.blend"
image_path = output / "multi_character_preview.png"

scene.render.filepath = str(image_path)

scene.frame_set(45)

for screen in bpy.data.screens:

    for area in screen.areas:

        if area.type == "VIEW_3D":

            area.spaces.active.region_3d.view_perspective = (
                "CAMERA"
            )

bpy.ops.wm.save_as_mainfile(
    filepath=str(blend_path)
)

bpy.ops.render.render(write_still=True)

print("\n" + "=" * 60)
print("MULTI CHARACTER VISUAL PREVIEW")
print("=" * 60)

print("ACTORS:", len(actors))
print("FRAMES:", scene.frame_end)
print("FPS:", scene.render.fps)
print("COLLISION FRAMES:", spacing["collision_frames"])
print("BLEND FILE:", blend_path)
print("PREVIEW IMAGE:", image_path)

print("TOONFORGE VISUAL PREVIEW SUCCESS")
