import bpy
import sys

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from multi_character_loader import load_character

from multi_character_controller_engine import (
    build_actor_controllers
)

from multi_character_positioning_engine import (
    arrange_line
)

from personality_engine import load_profile

from body_controller_engine import (
    build_body_controllers
)

from adaptive_asymmetric_gesture_engine import (
    AdaptiveAsymmetricGestureEngine
)

from adaptive_weight_shift_engine import (
    AdaptiveWeightShiftEngine
)

from torso_motion_engine import TorsoMotionEngine


OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

actors = []
gesture_engines = []
posture_engines = []

profile = load_profile("gamer_01")

for actor_id in ("A", "B"):

    actor = load_character(
        scene,
        actor_id,
        "gamer_01"
    )

    build_actor_controllers(scene, actor)

    gestures = AdaptiveAsymmetricGestureEngine(
        actor["rig"],
        profile
    )

    build_body_controllers(
        scene,
        actor["rig"],
        actor=actor
    )

    posture = AdaptiveWeightShiftEngine(
        actor["rig"],
        profile
    )

    actors.append(actor)
    gesture_engines.append(gestures)
    posture_engines.append(posture)


arrange_line(actors, gap=2.5)

FPS = 30
SEGMENT_FRAMES = 120
TRANSITION_FRAMES = 18

motions = (
    "idle",
    "talking",
    "happy",
    "angry",
    "confused",
    "listen_neutral"
)

styles = (
    "subtle",
    "right_dominant",
    "left_dominant",
    "right_dominant",
    "left_dominant",
    "subtle"
)

TOTAL_FRAMES = (
    len(motions) * SEGMENT_FRAMES
)

scene.frame_start = 1
scene.frame_end = TOTAL_FRAMES
scene.render.fps = FPS
scene.render.fps_base = 1

scene.timeline_markers.clear()

for index, motion in enumerate(motions):

    scene.timeline_markers.new(
        motion.upper(),
        frame=index * SEGMENT_FRAMES + 1
    )

gesture_keys = 0
torso_keys = 0
limited_samples = 0

for frame in range(1, TOTAL_FRAMES + 1):

    t = (frame - 1) / FPS

    index = (
        (frame - 1) // SEGMENT_FRAMES
    )

    local_frame = (
        (frame - 1) % SEGMENT_FRAMES
    )

    motion = motions[index]
    style = styles[index]

    transitioning = (
        index > 0
        and local_frame < TRANSITION_FRAMES
    )

    if transitioning:

        p = local_frame / TRANSITION_FRAMES

        weight = p ** 3 * (
            p * (6 * p - 15) + 10
        )

    else:

        weight = 1.0

    for actor_index in range(2):

        gestures = gesture_engines[actor_index]

        posture = posture_engines[actor_index]

        shift_strength = (
            0.0 if actor_index == 0 else 1.0
        )

        if transitioning:

            gestures.apply(
                motions[index - 1],
                t,
                style=styles[index - 1]
            )

            outgoing = {
                obj.name: tuple(obj.rotation_euler)
                for obj in gestures.controls
            }

        gestures.apply(
            motion,
            t,
            style=style
        )

        if transitioning:

            for obj in gestures.controls:

                incoming = tuple(
                    obj.rotation_euler
                )

                obj.rotation_euler = tuple(
                    a + (b - a) * weight
                    for a, b in zip(
                        outgoing[obj.name],
                        incoming
                    )
                )

        for obj in gestures.controls:

            obj.keyframe_insert(
                data_path="rotation_euler",
                frame=frame
            )

            gesture_keys += 1

        result = posture.evaluate(
            motion,
            t,
            shift_strength=shift_strength
        )

        if result["limited"]:
            limited_samples += 1

        rotation = result["rotation"]

        if transitioning:

            previous = posture.evaluate(
                motions[index - 1],
                t,
                shift_strength=shift_strength
            )

            rotation = TorsoMotionEngine.blend(
                previous["rotation"],
                rotation,
                p
            )

        posture.torso.rotation_euler = rotation

        posture.torso.keyframe_insert(
            data_path="rotation_euler",
            frame=frame
        )

        torso_keys += 1

    bpy.context.view_layer.update()

    if local_frame == 0:

        print(
            "MOTION:",
            motion,
            "| FRAME:",
            frame
        )


# Ground

bpy.ops.mesh.primitive_plane_add(
    size=200,
    location=(0, 0, -0.015)
)

ground = bpy.context.object
ground.name = "Preview_Ground"

material = bpy.data.materials.new(
    "Preview_Ground_Material"
)

material.diffuse_color = (
    0.18, 0.20, 0.24, 1.0
)

ground.data.materials.append(material)


# Camera

bpy.ops.object.camera_add(
    location=(0, -16, 3.4)
)

camera = bpy.context.object

target = Vector((0, 0, 2.0))

camera.rotation_euler = (
    target - camera.location
).to_track_quat("-Z", "Y").to_euler()

camera.data.type = "ORTHO"
camera.data.ortho_scale = 10.0

scene.camera = camera


# Lighting

for location, energy, size in [
    ((-4, -5, 7), 1200, 5),
    ((4, -3, 5), 800, 4),
    ((0, 4, 6), 1000, 4)
]:

    bpy.ops.object.light_add(
        type="AREA",
        location=location
    )

    light = bpy.context.object

    light.data.energy = energy
    light.data.size = size

    light.rotation_euler = (
        target - light.location
    ).to_track_quat("-Z", "Y").to_euler()


# Comparison labels

for actor, label in zip(
    actors,
    (
        "WITHOUT WEIGHT SHIFT",
        "WITH WEIGHT SHIFT"
    )
):

    x = actor["rig"]["root"].location.x

    bpy.ops.object.text_add(
        location=(x, -0.8, 0.25)
    )

    text = bpy.context.object

    text.data.body = label
    text.data.align_x = "CENTER"
    text.data.size = 0.17

    text.rotation_euler = (
        camera.location - text.location
    ).to_track_quat("Z", "Y").to_euler()


scene.render.engine = "BLENDER_EEVEE_NEXT"

scene.render.resolution_x = 1280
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
    OUTPUT / "weight_shift_comparison.blend"
)

bpy.context.preferences.filepaths.save_version = 0

bpy.ops.wm.save_as_mainfile(
    filepath=str(destination)
)

print("\n" + "=" * 60)
print("WEIGHT SHIFT PREVIEW SUMMARY")
print("=" * 60)

print("CHARACTERS:", len(actors))
print("MOTIONS:", len(motions))
print("FRAMES:", TOTAL_FRAMES)
print("FPS:", FPS)
print("DURATION:", TOTAL_FRAMES / FPS)
print("GESTURE KEYFRAMES:", gesture_keys)
print("TORSO KEYFRAMES:", torso_keys)
print("TOTAL KEYFRAMES:", gesture_keys + torso_keys)
print("TRANSITIONS:", len(motions) - 1)
print("LIMITED SAMPLES:", limited_samples)
print("SAVED:", destination)

print("TOONFORGE WEIGHT SHIFT PREVIEW SUCCESS")
