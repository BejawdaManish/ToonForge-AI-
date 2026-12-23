import bpy
import sys

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from hand_geometry_engine import create_hand
from finger_controller_engine import FingerControllerEngine

OUTPUT = ROOT / "outputs/hand_geometry"
OUTPUT.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)

skin = bpy.data.materials.new("Hand_Skin")
skin.diffuse_color = (0.82, 0.53, 0.32, 1)

hand = create_hand(
    "Preview_Hand",
    side="Right",
    size=1.0,
    material=skin
)

scene = bpy.context.scene

scene.world = bpy.data.worlds.new("Preview_World")
scene.world.use_nodes = True

scene.world.node_tree.nodes[
    "Background"
].inputs[0].default_value = (0.25, 0.25, 0.25, 1)

bpy.ops.object.camera_add(
    location=(1.3, -3.5, 1.1)
)

camera = bpy.context.object

target = Vector((0, 0, 0.4))

camera.rotation_euler = (
    (target - camera.location)
    .to_track_quat("-Z", "Y")
    .to_euler()
)

camera.data.type = "ORTHO"
camera.data.ortho_scale = 1.25

scene.camera = camera

bpy.ops.object.light_add(
    type="AREA",
    location=(2, -3, 4)
)

bpy.context.object.data.energy = 350
bpy.context.object.data.shape = "DISK"
bpy.context.object.data.size = 4

scene.render.engine = "BLENDER_EEVEE_NEXT"

scene.render.resolution_x = 720
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100

scene.render.image_settings.file_format = "PNG"

scene.render.filepath = str(
    OUTPUT / "advanced_hand_preview.png"
)

controller = FingerControllerEngine(hand)

for pose in ("open", "relaxed", "fist", "pointing"):

    controller.apply(pose)

    scene.render.filepath = str(
        OUTPUT / f"hand_{pose}.png"
    )

    bpy.ops.render.render(write_still=True)

    print("GENERATED POSE:", pose)

controller.reset()

print("FINGER CONTROLLERS:", controller.statistics())

bpy.ops.wm.save_as_mainfile(
    filepath=str(OUTPUT / "articulated_hand.blend")
)

print("=" * 60)
print("TOONFORGE ADVANCED HAND GEOMETRY")
print("=" * 60)
print("PALMS:", 1)
print("DIGITS:", len(hand["fingers"]))
print("FINGER SEGMENTS:", sum(
    len(parts)
    for parts in hand["fingers"].values()
))
print("TOTAL MESHES:", len(hand["objects"]))
print("TOONFORGE HAND GEOMETRY SUCCESS")

