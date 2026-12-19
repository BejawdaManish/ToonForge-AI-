import bpy
import sys
import json
import math
from mathutils import Vector
import argparse

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from production_config import ProductionConfig

import indic_parler_camera_engine as camera_engine


def setup_episode_camera(scene, config):

    timeline_path = config.audio / "timeline.json"

    timeline = json.loads(
        timeline_path.read_text(encoding="utf-8-sig")
    )

    manifest = json.loads(
        (config.audio / "audio_manifest.json").read_text(
            encoding="utf-8-sig"
        )
    )

    fps = scene.render.fps / scene.render.fps_base

    total_frames = (
        scene.frame_end - scene.frame_start + 1
    )

    if total_frames != manifest["total_frames"]:
        raise RuntimeError("Frame count mismatch")

    if fps != manifest["fps"]:
        raise RuntimeError("FPS mismatch")

    if len(timeline) != manifest["total_lines"]:
        raise RuntimeError("Dialogue count mismatch")

    speakers = sorted({
        line["speaker"] for line in timeline
    })

    if speakers != ["A", "B"]:
        raise RuntimeError("Invalid speaker configuration")

    print("=" * 60)
    print("TOONFORGE EPISODE CAMERA ENGINE")
    print("=" * 60)

    print("EPISODE:", config.episode_id)
    print("FRAMES:", total_frames)
    print("DIALOGUES:", len(timeline))

    scene.render.resolution_x = config.resolution[0]
    scene.render.resolution_y = config.resolution[1]
    scene.render.resolution_percentage = 100

    # Remove previous camera markers.

    for marker in list(scene.timeline_markers):

        if marker.camera:
            scene.timeline_markers.remove(marker)

    # Remove previous production cameras.

    for obj in list(scene.objects):

        if (
            obj.type == "CAMERA"
            and obj.name.startswith("Production_")
        ):

            bpy.data.objects.remove(
                obj, do_unlink=True
            )

    # Reuse existing cinematic camera logic
    # with the current episode timeline.

    original_timeline = camera_engine.TIMELINE

    try:

        camera_engine.TIMELINE = timeline_path

        camera_engine.setup_production_camera(scene)

    finally:

        camera_engine.TIMELINE = original_timeline

    # Cinematic framing V2.

    scene.frame_set(scene.frame_start)
    bpy.context.view_layer.update()

    for speaker in ("A", "B"):

        head = scene.objects.get(
            f"{speaker}__Head_Motion_Controller"
        )

        camera = scene.objects.get(
            f"Production_Close_{speaker}"
        )

        if head is None or camera is None:
            raise RuntimeError(
                f"Missing camera or head: {speaker}"
            )

        position = (
            head.matrix_world.translation.copy()
        )

        target = position - Vector(
            (0, 0, 0.35)
        )

        offset_x = (
            -0.35 if speaker == "A" else 0.35
        )

        camera.location = target + Vector(
            (offset_x, -8.0, 0.15)
        )

        camera.rotation_euler = (
            target - camera.location
        ).to_track_quat("-Z", "Y").to_euler()

        camera.data.ortho_scale = (
            2.8 if config.vertical else 3.2
        )

        print(
            "CINEMATIC FRAMING:",
            speaker,
            "SCALE:",
            camera.data.ortho_scale
        )

    bpy.context.view_layer.update()

    # Validate generated cameras.

    expected_names = {
        "Production_Wide",
        "Production_Close_A",
        "Production_Close_B"
    }

    cameras = [
        obj for obj in scene.objects
        if obj.type == "CAMERA"
        and obj.name in expected_names
    ]

    if {obj.name for obj in cameras} != expected_names:
        raise RuntimeError("Missing production cameras")

    markers = sorted(
        [
            marker
            for marker in scene.timeline_markers
            if marker.camera
        ],
        key=lambda marker: marker.frame
    )

    if not markers:
        raise RuntimeError("No camera markers")

    if markers[0].frame != scene.frame_start:
        raise RuntimeError("Missing establishing shot")

    if markers[0].camera.name != "Production_Wide":
        raise RuntimeError("Invalid establishing camera")

    marker_frames = [
        marker.frame for marker in markers
    ]

    if len(marker_frames) != len(set(marker_frames)):
        raise RuntimeError("Duplicate camera cuts")

    for marker in markers:

        if not (
            scene.frame_start
            <= marker.frame
            <= scene.frame_end
        ):
            raise RuntimeError("Camera cut outside timeline")

    # Verify dialogue-specific camera cuts.

    expected_cuts = {}

    for index, line in enumerate(timeline):

        start = (
            math.ceil(line["start"] * fps)
            + scene.frame_start
        )

        end = min(
            scene.frame_end,
            math.ceil(line["end"] * fps)
            + scene.frame_start - 1
        )

        if index == 0:

            start = max(
                start,
                scene.frame_start + 12
            )

        if end <= start:
            continue

        expected_cuts[start] = (
            f"Production_Close_{line['speaker']}"
        )

    actual_cuts = {
        marker.frame: marker.camera.name
        for marker in markers[1:]
    }

    if actual_cuts != expected_cuts:
        raise RuntimeError("Dialogue camera cut mismatch")

    # Verify active camera at every frame.

    current_index = 0
    frame_checks = 0

    for frame in range(
        scene.frame_start,
        scene.frame_end + 1
    ):

        while (
            current_index + 1 < len(markers)
            and markers[current_index + 1].frame <= frame
        ):

            current_index += 1

        scene.frame_set(frame)

        expected = markers[current_index].camera

        if scene.camera != expected:
            raise RuntimeError(
                f"Camera switching failed at frame {frame}"
            )

        frame_checks += 1

    scene.frame_set(scene.frame_start)

    scene.camera = markers[0].camera

    report = {

        "episode": config.episode_id,
        "camera_version": "V2",

        "summary": {
            "cameras": len(cameras),
            "dialogue_cuts": len(expected_cuts),
            "total_markers": len(markers),
            "frame_checks": frame_checks,
            "fps": fps,
            "resolution": list(config.resolution),
            "vertical": config.vertical,
            "failed": 0
        },

        "cuts": [
            {
                "name": marker.name,
                "frame": marker.frame,
                "camera": marker.camera.name
            }
            for marker in markers
        ],

        "cameras": [
            {
                "name": camera.name,
                "location": list(camera.location),
                "rotation": list(camera.rotation_euler),
                "ortho_scale": camera.data.ortho_scale
            }
            for camera in cameras
        ]
    }

    return report


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--episode",
        required=True
    )

    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1:]
        if "--" in sys.argv else []
    )

    config = ProductionConfig(
        episode_id=args.episode,
        language="en"
    )

    config.prepare()

    source = config.animation / "conversation.blend"

    destination = (
        config.animation / "cinematic_conversation.blend"
    )

    report_path = (
        config.reports / "camera_report.json"
    )

    report_path.unlink(missing_ok=True)

    if not source.is_file():
        raise FileNotFoundError(source)

    bpy.ops.wm.open_mainfile(
        filepath=str(source)
    )

    scene = bpy.context.scene

    if scene.get("toonforge_episode") != config.episode_id:
        raise RuntimeError("Episode mismatch")

    report = setup_episode_camera(
        scene,
        config
    )

    bpy.context.preferences.filepaths.save_version = 0

    bpy.ops.wm.save_as_mainfile(
        filepath=str(destination)
    )

    report["blend"] = str(destination)

    temporary = report_path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    temporary.replace(report_path)

    print("=" * 60)
    print("EPISODE CAMERA SUMMARY")
    print("=" * 60)

    for key, value in report["summary"].items():

        print(key.upper(), ":", value)

    print("BLEND:", destination)
    print("REPORT:", report_path)
    print("TOONFORGE EPISODE CAMERA SUCCESS")


if __name__ == "__main__":
    main()