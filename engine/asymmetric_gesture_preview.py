import bpy
import sys
import math

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers

from personality_engine import load_profile

from adaptive_asymmetric_gesture_engine import (
    AdaptiveAsymmetricGestureEngine
)

from asymmetric_gesture_engine import (
    AsymmetricGestureEngine
)

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

template = (
    ROOT
    / "assets/characters/templates/gamer_01.blend"
)

bpy.ops.wm.open_mainfile(
    filepath=str(template)
)

scene = bpy.context.scene

rig = build_controllers(scene)

profile = load_profile("gamer_01")

engine = AdaptiveAsymmetricGestureEngine(
    rig,
    profile
)

styles = list(
    AsymmetricGestureEngine.STYLES
)

FPS = 30
STYLE_DURATION = 3
STYLE_FRAMES = FPS * STYLE_DURATION
TRANSITION_FRAMES = 15

TOTAL_FRAMES = (
    len(styles) * STYLE_FRAMES
)

scene.frame_start = 1
scene.frame_end = TOTAL_FRAMES
scene.render.fps = FPS
scene.render.fps_base = 1

scene.timeline_markers.clear()

for index, style in enumerate(styles):

    scene.timeline_markers.new(
        style.upper(),
        frame=index * STYLE_FRAMES + 1
    )

keyframes = 0

for frame in range(1, TOTAL_FRAMES + 1):

    t = (frame - 1) / FPS

    index = (frame - 1) // STYLE_FRAMES

    local_frame = (
        (frame - 1) % STYLE_FRAMES
    )

    style = styles[index]

    if (
        index > 0
        and local_frame < TRANSITION_FRAMES
    ):

        progress = (
            local_frame / TRANSITION_FRAMES
        )

        weights = (
            AsymmetricGestureEngine.blend_weights(
                styles[index - 1],
                style,
                progress
            )
        )

    else:

        weights = (
            AsymmetricGestureEngine.get_weights(
                style
            )
        )

    engine.apply(
        "talking",
        t,
        style=style,
        weights=weights
    )

    for controller in engine.controls:

        success = controller.keyframe_insert(
            data_path="rotation_euler",
            frame=frame
        )

        if not success:
            raise RuntimeError(
                "Keyframe insertion failed"
            )

        keyframes += 1

    if local_frame == 0:

        print(
            "STYLE:",
            style,
            "| FRAME:",
            frame
        )

# Camera setup.

bpy.ops.object.camera_add(
    location=(0, -12, 2.8)
)

camera = bpy.context.object

target = Vector((0, 0, 2.0))

camera.rotation_euler = (
    target - camera.location
).to_track_quat("-Z", "Y").to_euler()

camera.data.type = "ORTHO"
camera.data.ortho_scale = 5.5

scene.camera = camera

# Lighting.

bpy.ops.object.light_add(
    type="AREA",
    location=(0, -5, 6)
)

light = bpy.context.object
light.data.energy = 1000
light.data.shape = "DISK"
light.data.size = 5

light.rotation_euler = (
    target - light.location
).to_track_quat("-Z", "Y").to_euler()

scene.render.engine = "BLENDER_EEVEE_NEXT"

scene.render.resolution_x = 720
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100

scene.frame_set(1)

bpy.ops.object.select_all(action="DESELECT")

for screen in bpy.data.screens:

    for area in screen.areas:

        if area.type == "VIEW_3D":

            space = area.spaces.active

            space.overlay.show_overlays = False

            space.shading.type = "MATERIAL"

            space.region_3d.view_perspective = (
                "CAMERA"
            )

destination = (
    OUTPUT / "asymmetric_gesture_preview.blend"
)

bpy.context.preferences.filepaths.save_version = 0

bpy.ops.wm.save_as_mainfile(
    filepath=str(destination)
)

print("\n" + "=" * 60)
print("ASYMMETRIC GESTURE PREVIEW SUMMARY")
print("=" * 60)

print("CHARACTER: gamer_01")
print("STYLES:", len(styles))
print("FRAMES:", TOTAL_FRAMES)
print("FPS:", FPS)
print("DURATION:", TOTAL_FRAMES / FPS)
print("GESTURE KEYFRAMES:", keyframes)
print("TRANSITIONS:", len(styles) - 1)
print("SAVED:", destination)

print("TOONFORGE ASYMMETRIC PREVIEW SUCCESS")
