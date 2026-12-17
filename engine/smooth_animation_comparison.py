import bpy
import sys
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))

from multi_character_loader import load_character
from multi_character_controller_engine import build_actor_controllers
from multi_character_positioning_engine import align_to_ground
from unified_personality_engine import animate_personality
from personality_engine import load_profile
from dialogue_sync_engine import load_audio_data

output = ROOT / "outputs/natural_pose/comparison"
output.mkdir(parents=True, exist_ok=True)

manifest, timeline, cues, audio_path = load_audio_data("test")

def point_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat(
        "-Z", "Y"
    ).to_euler()

def add_light(name, location, energy, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size

    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)

    obj.location = location
    point_at(obj, (0, 0, 2))

for natural in (False, True):

    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene

    mode = "smooth_v2" if natural else "natural_baseline"

    actor = load_character(
        scene, "A", "gamer_01"
    )

    build_actor_controllers(scene, actor)
    align_to_ground(actor)

    profile = load_profile("gamer_01")

    animate_personality(
        scene,
        actor["rig"],
        actor["face"],
        actor["mouth_rig"],
        manifest,
        timeline,
        cues,
        "A",
        profile,
        natural_pose=True,
        smooth_transitions=natural
    )

    camera_data = bpy.data.cameras.new("Camera")
    camera = bpy.data.objects.new("Camera", camera_data)

    scene.collection.objects.link(camera)

    camera.location = (0, -12, 2.8)
    point_at(camera, (0, 0, 2.0))

    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 5.5

    scene.camera = camera

    scene.world = bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True

    scene.world.node_tree.nodes[
        "Background"
    ].inputs[0].default_value = (
        0.18, 0.18, 0.18, 1
    )

    add_light("Key", (-4, -6, 7), 1200, 5)
    add_light("Fill", (4, -4, 5), 700, 4)
    add_light("Rim", (0, 3, 6), 1000, 3)

    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"


    from dialogue_sync_engine import attach_audio

    attach_audio(scene, audio_path, manifest["total_frames"])

    scene.frame_set(1)

    preview_output = (
        Path(__file__).resolve().parents[1]
        / "outputs/smooth_transitions/visual_comparison"
    )

    preview_output.mkdir(
        parents=True,
        exist_ok=True
    )

    for screen in bpy.data.screens:

        for area in screen.areas:

            if area.type == "VIEW_3D":

                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.shading.type = "MATERIAL"
                area.spaces.active.overlay.show_overlays = False

    filepath = preview_output / f"{mode}.blend"

    bpy.ops.wm.save_as_mainfile(
        filepath=str(filepath)
    )

    print("PREVIEW SAVED:", filepath)

print("TOONFORGE SMOOTH COMPARISON SUCCESS")
