import bpy
import sys

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from multi_character_loader import load_character
from multi_character_controller_engine import build_actor_controllers
from multi_character_positioning_engine import arrange_line, actor_bounds
from natural_pose_engine import NaturalPoseEngine

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

actors = []

strengths = (0.0, 0.25, 0.5, 0.75, 1.0)

for index, strength in enumerate(strengths):

    actor = load_character(
        scene,
        f"Pose_{index}",
        "gamer_01"
    )

    build_actor_controllers(scene, actor)

    engine = NaturalPoseEngine(actor["rig"])

    engine.apply(strength)

    actors.append(actor)

    print("POSE CREATED:", strength)

arrange_line(actors, gap=0.6)

minimum = Vector((float("inf"),) * 3)
maximum = Vector((float("-inf"),) * 3)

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

center = (minimum + maximum) / 2

width = maximum.x - minimum.x
height = maximum.z - minimum.z

# Add labels below each character.

for actor, strength in zip(actors, strengths):

    bounds = actor_bounds(actor)

    bpy.ops.object.text_add(
        location=(
            bounds["center"].x,
            minimum.y - 0.1,
            -0.35
        )
    )

    label = bpy.context.object

    label.data.body = f"{strength:.0%}"
    label.data.align_x = "CENTER"
    label.data.size = 0.25

    label.rotation_euler = (
        1.57079632679, 0, 0
    )

# Camera

bpy.ops.object.camera_add(
    location=(
        center.x,
        minimum.y - 20,
        center.z - 0.15
    )
)

camera = bpy.context.object

target = center.copy()
target.z -= 0.15

camera.rotation_euler = (
    (target - camera.location)
    .to_track_quat("-Z", "Y")
    .to_euler()
)

camera.data.type = "ORTHO"

camera.data.ortho_scale = max(
    width * 1.15,
    (height + 0.7) * (16 / 9) * 1.15
)

scene.camera = camera

# Lighting

def add_light(location, energy, size):

    bpy.ops.object.light_add(
        type="AREA",
        location=location
    )

    light = bpy.context.object

    light.data.energy = energy
    light.data.size = size

    light.rotation_euler = (
        (center - light.location)
        .to_track_quat("-Z", "Y")
        .to_euler()
    )

add_light((-5, -8, 9), 2500, 8)
add_light((5, -6, 6), 2000, 8)
add_light((0, 5, 8), 1800, 7)

scene.world = bpy.data.worlds.new("Pose_World")
scene.world.use_nodes = True

background = scene.world.node_tree.nodes["Background"]

background.inputs[0].default_value = (
    0.15, 0.18, 0.24, 1
)

background.inputs[1].default_value = 0.6

scene.render.engine = "BLENDER_EEVEE_NEXT"

scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100

scene.render.image_settings.file_format = "PNG"

output = ROOT / "outputs/natural_pose"

output.mkdir(parents=True, exist_ok=True)

scene.render.filepath = str(
    output / "resting_pose_comparison.png"
)

bpy.ops.render.render(write_still=True)

print("\nPOSE STRENGTHS:", strengths)
print("CHARACTERS:", len(actors))
print("PREVIEW:", scene.render.filepath)
print("TOONFORGE RESTING POSE PREVIEW SUCCESS")
