import bpy
import sys
import math

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from adaptive_gesture_engine import (
    resolve_controllers,
    measure_proportions
)

from universal_gesture_library import (
    UniversalGestureLibrary
)

SOURCE = (
    ROOT / "assets/characters/templates/athlete_01.blend"
)

OUTPUT = ROOT / "outputs/adaptive_gestures"

OUTPUT.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))

scene = bpy.context.scene

scene.frame_set(scene.frame_start)

rig = resolve_controllers(scene)

proportions = measure_proportions(rig)

library = UniversalGestureLibrary(
    rig,
    proportions
)

GESTURES = [
    "talking",
    "angry",
    "confused",
    "happy",
    "surprised",
    "sad",
    "idle",
    "listen_neutral",
    "listen_confused",
    "listen_surprised",
    "listen_defensive",
    "listen_happy",
    "listen_sad"
]

FPS = 30
FRAMES_PER_GESTURE = 60

scene.render.fps = FPS
scene.render.fps_base = 1.0
scene.frame_start = 1
scene.frame_end = len(GESTURES) * FRAMES_PER_GESTURE

scene.timeline_markers.clear()

expected = {}
keyframes = 0

for index, gesture in enumerate(GESTURES):

    start = index * FRAMES_PER_GESTURE + 1

    scene.timeline_markers.new(
        gesture,
        frame=start
    )

    for offset in range(FRAMES_PER_GESTURE):

        frame = start + offset

        t = offset / FPS

        weight = min(
            1.0,
            offset / 10.0,
            (FRAMES_PER_GESTURE - 1 - offset) / 10.0
        )

        strength = weight * weight * (3 - 2 * weight)

        library.apply(
            gesture,
            t,
            strength,
            adaptive=True
        )

        expected[frame] = {}

        for controller in rig["controls"]:

            expected[frame][controller.name] = tuple(
                controller.rotation_euler
            )

            success = controller.keyframe_insert(
                data_path="rotation_euler",
                frame=frame
            )

            if not success:
                raise RuntimeError(
                    f"Keyframe failed: {controller.name}"
                )

            keyframes += 1

    print("ANIMATED:", gesture)


scene.frame_set(1)

target = OUTPUT / "adaptive_gesture_preview.blend"

bpy.ops.wm.save_as_mainfile(
    filepath=str(target)
)

# Reopen the saved file and verify playback.

bpy.ops.wm.open_mainfile(
    filepath=str(target)
)

scene = bpy.context.scene

maximum_error = 0.0
playback_checks = 0

for frame, controllers in expected.items():

    scene.frame_set(frame)

    for name, rotation in controllers.items():

        obj = scene.objects[name]

        actual = tuple(obj.rotation_euler)

        error = max(
            abs(a - b)
            for a, b in zip(actual, rotation)
        )

        maximum_error = max(
            maximum_error,
            error
        )

        if error > 0.0001:
            raise RuntimeError(
                f"Playback mismatch: {name}, {frame}"
            )

        playback_checks += 1

print("\n" + "=" * 60)
print("TOONFORGE ADAPTIVE ANIMATION SUMMARY")
print("=" * 60)

print("CHARACTER: athlete_01")
print("GESTURES:", len(GESTURES))
print("TOTAL FRAMES:", scene.frame_end)
print("KEYFRAME INSERTIONS:", keyframes)
print("PLAYBACK CHECKS:", playback_checks)
print("MAXIMUM PLAYBACK ERROR:", maximum_error)
print("DURATION:", scene.frame_end / FPS, "seconds")
print("OUTPUT:", target)
print("TOONFORGE ADAPTIVE ANIMATION SUCCESS")
