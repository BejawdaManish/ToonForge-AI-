
import bpy
import sys
import math
import json

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers

from universal_facial_engine import (
    build_face,
    apply_expression,
    NEUTRAL
)

from gaze_controller_engine import GazeControllerEngine
from world_space_gaze_engine import WorldSpaceGazeEngine

OUTPUT = ROOT / "outputs/gaze"

CHARACTER = "college_student_01"

FPS = 30
SEGMENT_FRAMES = 60

TARGETS = [
    ("Forward", (0, -6, 0)),
    ("Look Left", (-0.8, -5, 0)),
    ("Look Right", (0.8, -5, 0)),
    ("Look Up", (0, -5, 0.6)),
    ("Look Down", (0, -5, -0.6)),
    ("Near Target", (0, -1.5, 0)),
    ("Upper Right", (0.7, -5, 0.5)),
    ("Return Forward", (0, -6, 0))
]


def smoothstep(t):

    return t * t * (3.0 - 2.0 * t)


def main():

    OUTPUT.mkdir(parents=True, exist_ok=True)

    path = (
        ROOT
        / "assets/characters/templates"
        / f"{CHARACTER}.blend"
    )

    bpy.ops.wm.open_mainfile(filepath=str(path))

    scene = bpy.context.scene

    scene.render.fps = FPS
    scene.frame_start = 1

    total = len(TARGETS) * SEGMENT_FRAMES

    scene.frame_end = total
    scene.frame_set(1)

    rig = build_controllers(scene)

    face = build_face(scene, rig)

    apply_expression(face, NEUTRAL)

    gaze = GazeControllerEngine(scene, rig, face)

    tracker = WorldSpaceGazeEngine(gaze)

    bpy.context.view_layer.update()

    center = sum(
        (
            ctrl.matrix_world.translation
            for ctrl in gaze.controls.values()
        ),
        Vector((0, 0, 0))
    ) / 2

    orientation = (
        rig["head"].matrix_world.to_quaternion()
    )

    target = bpy.data.objects.new(
        "Gaze_Preview_Target", None
    )

    scene.collection.objects.link(target)

    target.empty_display_type = "SPHERE"
    target.empty_display_size = 0.12

    previous = Vector(TARGETS[0][1])

    eye_checks = 0
    limited_checks = 0
    blink_frames = 0

    expected = {}

    for index, (name, offset) in enumerate(TARGETS):

        start = index * SEGMENT_FRAMES + 1

        scene.timeline_markers.new(
            name, frame=start
        )

        destination = Vector(offset)

        for local in range(SEGMENT_FRAMES):

            frame = start + local

            scene.frame_set(frame)

            progress = min(local / 20.0, 1.0)

            current = previous.lerp(
                destination,
                smoothstep(progress)
            )

            target.location = (
                center + orientation @ current
            )

            target.keyframe_insert(
                data_path="location",
                frame=frame
            )

            # Periodic blink during active gaze.

            blink = 1.0

            cycle = frame % 90

            if cycle in (0, 1, 2, 3, 4):

                blink = [
                    0.6, 0.2, 0.07, 0.2, 0.6
                ][cycle]

                blink_frames += 1

            apply_expression(
                face,
                NEUTRAL,
                blink=blink
            )

            for side in gaze.SIDES:

                eye = face["eyes"][side]["controller"]

                eye.keyframe_insert(
                    data_path="scale",
                    frame=frame
                )

            bpy.context.view_layer.update()

            states = tracker.apply(
                target.location
            )

            for side, state in states.items():

                assert state["valid"]

                assert abs(state["yaw"]) <= 12.0
                assert abs(state["pitch"]) <= 8.0

                eye_checks += 1

                if state["limited"]:

                    limited_checks += 1

            gaze.keyframe(frame)

            expected[frame] = {
                side: tuple(ctrl.rotation_euler)
                for side, ctrl in gaze.controls.items()
            }

        previous = destination

        print("GAZE SEGMENT:", name, "PASSED")

    # Verify animation playback.

    maximum_error = 0.0

    playback_checks = 0

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        bpy.context.view_layer.update()

        for side, ctrl in gaze.controls.items():

            actual = tuple(ctrl.rotation_euler)

            wanted = expected[frame][side]

            error = max(
                abs(a - b)
                for a, b in zip(actual, wanted)
            )

            maximum_error = max(
                maximum_error, error
            )

            assert error <= 0.0001

            playback_checks += 1

    # Close-up camera for eye inspection.

    camera_data = bpy.data.cameras.new(
        "Gaze_Preview_Camera"
    )

    camera = bpy.data.objects.new(
        "Gaze_Preview_Camera",
        camera_data
    )

    scene.collection.objects.link(camera)

    camera.location = center + (
        orientation @ Vector((0, -6, 0))
    )

    direction = center - camera.location

    camera.rotation_euler = (
        direction.to_track_quat("-Z", "Y")
        .to_euler()
    )

    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 1.8

    scene.camera = camera

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100

    scene.frame_set(1)

    destination = (
        OUTPUT / "world_space_gaze_preview.blend"
    )

    bpy.ops.wm.save_as_mainfile(
        filepath=str(destination)
    )

    summary = {
        "character": CHARACTER,
        "segments": len(TARGETS),
        "frames": total,
        "duration_seconds": total / FPS,
        "gaze_keyframes": total * 2,
        "eye_evaluations": eye_checks,
        "limited_evaluations": limited_checks,
        "blink_frames": blink_frames,
        "playback_checks": playback_checks,
        "maximum_playback_error": maximum_error,
        "failed": 0
    }

    report = OUTPUT / "gaze_preview_report.json"

    report.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("WORLD SPACE GAZE PREVIEW SUMMARY")
    print("=" * 60)

    for key, value in summary.items():

        print(key.upper(), ":", value)

    print("SAVED:", destination)
    print("REPORT:", report)
    print("TOONFORGE GAZE PREVIEW SUCCESS")


if __name__ == "__main__":

    main()
