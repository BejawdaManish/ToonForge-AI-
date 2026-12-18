import bpy
import sys
import math
import json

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

from body_controller_engine import (
    build_body_controllers
)

from personality_engine import load_profile

from adaptive_context_gesture_engine import (
    AdaptiveContextGestureEngine
)

from unified_personality_body_language_engine import (
    UnifiedPersonalityBodyLanguageEngine
)

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(
    use_empty=True
)

scene = bpy.context.scene

FPS = 30
SEGMENT_SECONDS = 3
SEGMENT_FRAMES = FPS * SEGMENT_SECONDS

CHARACTERS = [
    ("A", "gamer_01", "ENERGETIC"),
    ("B", "doctor_01", "CALM"),
    ("C", "teacher_01", "STRICT")
]

DIALOGUES = [
    ("Greeting", "Hello everyone!"),
    ("Question", "What are you doing?"),
    ("Explanation", "Let me explain."),
    ("Direction", "Look over there."),
    ("Excitement", "This is amazing!"),
    ("Disagreement", "I disagree."),
    ("Surprise", "I can't believe it!"),
    ("Gratitude", "Thank you."),
    ("Farewell", "See you tomorrow.")
]

actors = []
engines = []

for actor_id, character_id, label in CHARACTERS:

    actor = load_character(
        scene,
        actor_id,
        character_id
    )

    build_actor_controllers(
        scene,
        actor
    )

    rig = actor["rig"]

    profile = load_profile(
        character_id
    )

    gestures = AdaptiveContextGestureEngine(
        rig,
        profile
    )

    build_body_controllers(
        scene,
        rig,
        actor=actor
    )

    engine = UnifiedPersonalityBodyLanguageEngine(
        rig,
        profile,
        gestures
    )

    engine.reset()

    actors.append(actor)
    engines.append(engine)

    print(
        "CHARACTER READY:",
        character_id,
        profile.type
    )


arrange_line(
    actors,
    gap=2.0
)

bpy.context.view_layer.update()


def create_text(name, text, location, size):

    curve = bpy.data.curves.new(
        name,
        type="FONT"
    )

    curve.body = text
    curve.align_x = "CENTER"
    curve.size = size

    obj = bpy.data.objects.new(
        name,
        curve
    )

    scene.collection.objects.link(obj)

    obj.location = location

    obj.rotation_euler = (
        math.radians(90),
        0,
        0
    )

    return obj


for actor, character in zip(
    actors,
    CHARACTERS
):

    root = actor["rig"]["root"]

    create_text(
        character[0] + "_Label",
        character[2],
        (root.location.x, -0.5, -0.35),
        0.30
    )


title = create_text(
    "Preview_Title",
    "PERSONALITY BODY LANGUAGE",
    (0, 0, 4.5),
    0.36
)

scene.render.fps = FPS

scene.frame_start = 1

scene.frame_end = (
    len(DIALOGUES)
    * 2
    * SEGMENT_FRAMES
)

gesture_keys = 0
torso_keys = 0

segment_index = 0

for role in ("speaker", "listener"):

    for label, dialogue in DIALOGUES:

        first_frame = (
            segment_index
            * SEGMENT_FRAMES
            + 1
        )

        scene.timeline_markers.new(
            f"{role.upper()} - {label}",
            frame=first_frame
        )

        for sample in range(SEGMENT_FRAMES):

            frame = first_frame + sample

            t = sample / FPS

            scene.frame_set(frame)

            for engine in engines:

                engine.apply(
                    dialogue,
                    t,
                    role=role,
                    base_duration=1.5,
                    strength=1.0
                )

                for controller in engine.controls:

                    controller.keyframe_insert(
                        data_path="rotation_euler",
                        frame=frame
                    )

                    gesture_keys += 1

                engine.torso.keyframe_insert(
                    data_path="rotation_euler",
                    frame=frame
                )

                torso_keys += 1

        print(
            "SEGMENT COMPLETE:",
            role,
            label
        )

        segment_index += 1


# Ground

bpy.ops.mesh.primitive_plane_add(
    size=200,
    location=(0, 0, -0.5)
)

ground = bpy.context.object
ground.name = "Ground"

material = bpy.data.materials.new(
    "Preview_Ground"
)

material.diffuse_color = (
    0.18, 0.20, 0.24, 1.0
)

ground.data.materials.append(
    material
)


# Camera

bpy.ops.object.camera_add(
    location=(0, -22, 3.5)
)

camera = bpy.context.object

target = Vector((0, 0, 2.0))

camera.rotation_euler = (
    target - camera.location
).to_track_quat(
    "-Z", "Y"
).to_euler()

camera.data.type = "ORTHO"

root_positions = [
    actor["rig"]["root"].location.x
    for actor in actors
]

camera.data.ortho_scale = max(
    12.0,
    max(root_positions)
    - min(root_positions)
    + 5.0
)

scene.camera = camera


# Lighting

for name, location, power, size in (
    ("Key", (0, -7, 8), 2200, 8),
    ("Fill", (-7, -4, 5), 1400, 6),
    ("Rim", (5, 5, 7), 1800, 6)
):

    bpy.ops.object.light_add(
        type="AREA",
        location=location
    )

    light = bpy.context.object
    light.name = name
    light.data.energy = power
    light.data.shape = "DISK"
    light.data.size = size

    light.rotation_euler = (
        Vector((0, 0, 2))
        - light.location
    ).to_track_quat(
        "-Z", "Y"
    ).to_euler()


scene.render.engine = "BLENDER_EEVEE_NEXT"

scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100

scene.frame_set(1)

for screen in bpy.data.screens:

    for area in screen.areas:

        if area.type == "VIEW_3D":

            area.spaces.active.region_3d.view_perspective = (
                "CAMERA"
            )

            area.spaces.active.overlay.show_overlays = False

            area.spaces.active.shading.type = (
                "MATERIAL"
            )


blend_path = (
    OUTPUT
    / "personality_body_language_preview.blend"
)

bpy.ops.wm.save_as_mainfile(
    filepath=str(blend_path)
)

summary = {
    "characters": len(actors),
    "personalities": 3,
    "dialogue_contexts": len(DIALOGUES),
    "roles": 2,
    "segments": segment_index,
    "fps": FPS,
    "frames": scene.frame_end,
    "duration_seconds": scene.frame_end / FPS,
    "gesture_keys": gesture_keys,
    "torso_keys": torso_keys,
    "total_keyframe_insertions":
        gesture_keys + torso_keys,
    "blend_file": str(blend_path)
}

report = (
    OUTPUT
    / "personality_visual_preview_report.json"
)

report.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("PERSONALITY VISUAL PREVIEW SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE PERSONALITY VISUAL PREVIEW SUCCESS")
