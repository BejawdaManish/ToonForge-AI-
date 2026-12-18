import bpy
import sys
import math

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from multi_character_loader import (
    load_character
)

from multi_character_controller_engine import (
    build_actor_controllers
)

from multi_character_positioning_engine import (
    arrange_line
)

from personality_engine import load_profile

from adaptive_asymmetric_gesture_engine import (
    AdaptiveAsymmetricGestureEngine
)

from adaptive_context_gesture_engine import (
    AdaptiveContextGestureEngine
)

from context_gesture_transition_engine import (
    ContextGestureTransitionEngine
)

from body_controller_engine import (
    build_body_controllers
)

from adaptive_weight_shift_engine import (
    AdaptiveWeightShiftEngine
)

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(
    use_empty=True
)

scene = bpy.context.scene

FPS = 30

FRAMES_PER_CONTEXT = 90

TRANSITION_FRAMES = 9

DIALOGUES = [
    ("Hello everyone!", "greeting"),
    ("What are you doing?", "question"),
    ("Let me explain.", "explanation"),
    ("Look over there.", "direction"),
    ("I agree.", "agreement"),
    ("I disagree.", "disagreement"),
    ("I'm not sure.", "uncertainty"),
    ("This is amazing!", "excitement"),
    ("I can't believe it!", "surprise"),
    ("This is very important.", "emphasis"),
    ("I'm sorry.", "apology"),
    ("Thank you.", "gratitude"),
    ("I went to college.", "neutral"),
    ("", "listening"),
    ("See you tomorrow.", "farewell")
]

scene.render.fps = FPS

scene.frame_start = 1

scene.frame_end = (
    len(DIALOGUES) * FRAMES_PER_CONTEXT
)

actor_a = load_character(
    scene,
    "A",
    "gamer_01"
)

actor_b = load_character(
    scene,
    "B",
    "gamer_01"
)

build_actor_controllers(
    scene,
    actor_a
)

build_actor_controllers(
    scene,
    actor_b
)

profile = load_profile("gamer_01")

baseline = AdaptiveAsymmetricGestureEngine(
    actor_a["rig"],
    profile
)

enhanced = AdaptiveContextGestureEngine(
    actor_b["rig"],
    profile
)

build_body_controllers(
    scene,
    actor_a["rig"],
    actor=actor_a
)

build_body_controllers(
    scene,
    actor_b["rig"],
    actor=actor_b
)

posture_a = AdaptiveWeightShiftEngine(
    actor_a["rig"],
    profile
)

posture_b = AdaptiveWeightShiftEngine(
    actor_b["rig"],
    profile
)

arrange_line(
    [actor_a, actor_b],
    gap=2.5
)

gesture_keys = 0
torso_keys = 0
transition_samples = 0

duration = FRAMES_PER_CONTEXT / FPS


def settings(context):

    return {
        "role": (
            "listener"
            if context == "listening"
            else "speaker"
        ),
        "preferred_side": "right",
        "strength": 1.0,
        "duration": duration
    }


for index, (dialogue, context) in enumerate(
    DIALOGUES
):

    first_frame = (
        index * FRAMES_PER_CONTEXT + 1
    )

    scene.timeline_markers.new(
        context.upper(),
        frame=first_frame
    )

    print("ANIMATING:", context)

    for local_frame in range(
        FRAMES_PER_CONTEXT
    ):

        frame = first_frame + local_frame

        scene.frame_set(frame)

        t = local_frame / FPS

        global_time = (frame - 1) / FPS

        baseline.apply(
            "talking",
            global_time,
            style="balanced",
            strength=0.65
        )

        if (
            index > 0
            and local_frame < TRANSITION_FRAMES
        ):

            previous_dialogue, previous_context = (
                DIALOGUES[index - 1]
            )

            ContextGestureTransitionEngine.apply(
                enhanced,
                previous_dialogue,
                dialogue,
                duration - (
                    TRANSITION_FRAMES / FPS
                ) + t,
                t,
                t,
                transition_duration=(
                    TRANSITION_FRAMES / FPS
                ),
                outgoing_settings=settings(
                    previous_context
                ),
                incoming_settings=settings(
                    context
                )
            )

            transition_samples += 1

        else:

            enhanced.apply(
                dialogue,
                t,
                **settings(context)
            )

        posture_a.apply(
            "talking",
            global_time
        )

        posture_b.apply(
            "talking",
            global_time
        )

        for engine in (
            baseline,
            enhanced
        ):

            for controller in engine.controls:

                controller.keyframe_insert(
                    data_path="rotation_euler",
                    frame=frame
                )

                gesture_keys += 1

        for actor in (
            actor_a,
            actor_b
        ):

            actor["rig"]["torso"].keyframe_insert(
                data_path="rotation_euler",
                frame=frame
            )

            torso_keys += 1


# Create ground.

bpy.ops.mesh.primitive_plane_add(
    size=200,
    location=(0, 0, -0.015)
)

ground = bpy.context.object
ground.name = "Ground"

material = bpy.data.materials.new(
    "Preview Ground"
)

material.diffuse_color = (
    0.12, 0.14, 0.18, 1
)

ground.data.materials.append(material)


# Create comparison labels.

def add_label(text, x, z, size):

    curve = bpy.data.curves.new(
        text,
        type="FONT"
    )

    curve.body = text
    curve.align_x = "CENTER"
    curve.size = size

    obj = bpy.data.objects.new(
        text,
        curve
    )

    scene.collection.objects.link(obj)

    obj.location = (x, -0.8, z)

    obj.rotation_euler = (
        math.radians(90),
        0,
        0
    )

    return obj


add_label(
    "BASELINE",
    actor_a["rig"]["root"].location.x,
    4.4,
    0.28
)

add_label(
    "CONTEXT AWARE",
    actor_b["rig"]["root"].location.x,
    4.4,
    0.28
)


# Add camera.

bpy.ops.object.camera_add(
    location=(0, -18, 3.5)
)

camera = bpy.context.object

target = Vector((0, 0, 2.3))

camera.rotation_euler = (
    target - camera.location
).to_track_quat(
    "-Z", "Y"
).to_euler()

camera.data.type = "ORTHO"

camera.data.ortho_scale = 11

scene.camera = camera


# Add studio lighting.

def add_light(name, location, energy, size):

    data = bpy.data.lights.new(
        name,
        type="AREA"
    )

    data.energy = energy
    data.shape = "DISK"
    data.size = size

    light = bpy.data.objects.new(
        name,
        data
    )

    scene.collection.objects.link(light)

    light.location = location

    light.rotation_euler = (
        Vector((0, 0, 2))
        - light.location
    ).to_track_quat(
        "-Z", "Y"
    ).to_euler()


add_light(
    "Key Light",
    (-5, -6, 8),
    1500,
    5
)

add_light(
    "Fill Light",
    (5, -4, 6),
    1000,
    5
)

add_light(
    "Rim Light",
    (0, 4, 7),
    1200,
    4
)

scene.render.engine = (
    "BLENDER_EEVEE_NEXT"
)

scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100

scene.frame_set(1)

for screen in bpy.data.screens:

    for area in screen.areas:

        if area.type == "VIEW_3D":

            space = area.spaces.active

            space.shading.type = "MATERIAL"

            space.overlay.show_overlays = False

            space.region_3d.view_perspective = (
                "CAMERA"
            )

path = (
    OUTPUT
    / "context_gesture_comparison.blend"
)

bpy.ops.wm.save_as_mainfile(
    filepath=str(path)
)

print("\n" + "=" * 60)
print("CONTEXT GESTURE PREVIEW SUMMARY")
print("=" * 60)

print("CHARACTERS:", 2)
print("CONTEXTS:", len(DIALOGUES))
print("FRAMES:", scene.frame_end)
print("FPS:", FPS)
print("DURATION:", scene.frame_end / FPS)
print("GESTURE_KEYS:", gesture_keys)
print("TORSO_KEYS:", torso_keys)
print("TOTAL_KEYS:", gesture_keys + torso_keys)
print("TRANSITIONS:", len(DIALOGUES) - 1)
print("TRANSITION_SAMPLES:", transition_samples)
print("OUTPUT:", path)

print("TOONFORGE CONTEXT GESTURE PREVIEW SUCCESS")
