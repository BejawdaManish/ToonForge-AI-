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
from adaptive_camera_framing import adaptive_closeup


def setup_legacy_camera(scene, config):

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

    actors = sorted(
        obj.name.removesuffix("__Head_Motion_Controller")
        for obj in scene.objects
        if obj.name.endswith("__Head_Motion_Controller")
    )

    if not 1 <= len(actors) <= 5:
        raise RuntimeError("Invalid character configuration")

    if not set(speakers) <= set(actors):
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

    # Adaptive cinematic framing V3.

    scene.frame_set(scene.frame_start)
    bpy.context.view_layer.update()

    for speaker in actors:

        adaptive_closeup(scene, speaker)

    bpy.context.view_layer.update()

    # Validate generated cameras.

    expected_names = {"Production_Wide"} | {
        f"Production_Close_{actor}"
        for actor in actors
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
        "camera_version": "V3",
        "actor_count": len(actors),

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
                "ortho_scale": camera.data.ortho_scale,
            "projection": camera.data.type,
            "lens": camera.data.lens
            }
            for camera in cameras
        ]
    }

    return report




def setup_solo_scene_camera(scene, config, story):

    import math
    from mathutils import Vector, Matrix

    actor = story["scene_characters"][0]

    root = scene.objects[f"{actor}__Root_Controller"]
    head = scene.objects[f"{actor}__Head"]

    first = scene.frame_start
    last = scene.frame_end
    total = last - first + 1

    environment = story["environment"]
    outdoor = environment in ("street", "park")

    placement_report = None

    if environment == "street":

        if root.parent is not None:
            raise RuntimeError("Unexpected root parent")

        original = {}

        for frame in range(first, last + 1):
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            original[frame] = root.matrix_world.translation.copy()

        scene.frame_set(first)

        placement = bpy.data.objects.new(
            f"Scene_Placement_{actor}", None
        )

        scene.collection.objects.link(placement)

        root.parent = placement
        root.matrix_parent_inverse = Matrix.Identity(4)

        placement.rotation_euler.z = math.radians(90)
        placement.location = (-0.8, 3.7, 0.0)

        rotation = Matrix.Rotation(
            math.radians(90), 3, "Z"
        )

        maximum_error = 0.0

        for frame in range(first, last + 1):

            scene.frame_set(frame)
            bpy.context.view_layer.update()

            actual = root.matrix_world.translation

            expected = (
                rotation @ original[frame]
                + placement.location
            )

            error = (actual - expected).length

            maximum_error = max(maximum_error, error)

            if error > 0.0001:
                raise RuntimeError("Trajectory changed")

            if not 2.2 < actual.y < 5.2:
                raise RuntimeError("Sidewalk placement failed")

        placement_report = {
            "sidewalk": True,
            "maximum_error": maximum_error
        }

    for marker in list(scene.timeline_markers):
        if marker.camera:
            scene.timeline_markers.remove(marker)

    if outdoor and total >= 60:

        profiles = [
            ("Wide", 0.00, (3, -10, 2.5), 8.5),
            ("Front", 0.27, (8, -4, 1.2), 5.8),
            ("Close", 0.53, (8, -3, 0.3), 3.2),
            ("Rear", 0.73, (-6, -7, 1.8), 6.5)
        ]

    elif total >= 30:

        profiles = [
            ("Wide", 0.00, (0.5, -8, 1.6), 6.0),
            ("Close", 0.32, (0.3, -7, 0.3), 3.2)
        ]

    else:

        profiles = [
            ("Wide", 0.00, (0.5, -8, 1.6), 6.0)
        ]

    cuts = []
    cameras = []
    shot_plan = []

    for index, profile in enumerate(profiles):

        label, fraction, offset, scale = profile

        start = first + int(total * fraction)

        end = (
            first + int(total * profiles[index + 1][1]) - 1
            if index + 1 < len(profiles)
            else last
        )

        name = f"Production_Solo_{label}"

        existing = scene.objects.get(name)

        if existing:
            bpy.data.objects.remove(existing, do_unlink=True)

        data = bpy.data.cameras.new(name)
        camera = bpy.data.objects.new(name, data)

        scene.collection.objects.link(camera)

        data.type = "ORTHO"
        data.ortho_scale = scale

        for frame in range(start, end + 1):

            scene.frame_set(frame)
            bpy.context.view_layer.update()

            evaluated = head.evaluated_get(
                bpy.context.evaluated_depsgraph_get()
            )

            points = [
                evaluated.matrix_world @ Vector(corner)
                for corner in evaluated.bound_box
            ]

            center = sum(
                points, Vector((0, 0, 0))
            ) / len(points)

            target = center.copy()

            if outdoor:

                position = root.matrix_world.translation

                target.x = position.x + 0.20
                target.y = position.y

            target.z *= (
                0.92 if label == "Close" else 0.60
            )

            camera.location = target + Vector(offset)

            camera.rotation_euler = (
                target - camera.location
            ).to_track_quat("-Z", "Y").to_euler()

            camera.keyframe_insert(
                data_path="location", frame=frame
            )

            camera.keyframe_insert(
                data_path="rotation_euler", frame=frame
            )

        marker = scene.timeline_markers.new(
            name, frame=start
        )

        marker.camera = camera

        cuts.append({
            "name": name,
            "frame": start,
            "camera": camera.name
        })

        cameras.append({
            "name": camera.name,
            "location": list(camera.location),
            "rotation": list(camera.rotation_euler),
            "projection": data.type,
            "ortho_scale": data.ortho_scale,
            "lens": data.lens
        })

        shot_plan.append({
            "camera": camera.name,
            "start_frame": start,
            "end_frame": end
        })

        print("SOLO SHOT:", name, start, end)

    scene.frame_set(first)
    scene.camera = scene.objects[cameras[0]["name"]]

    covered = sum(
        shot["end_frame"] - shot["start_frame"] + 1
        for shot in shot_plan
    )

    if covered != total:
        raise RuntimeError("Camera coverage mismatch")

    return {
        "episode": config.episode_id,
        "camera_version": "MULTISCENE_SOLO_V1",
        "environment": environment,
        "placement": placement_report,
        "cuts": cuts,
        "cameras": cameras,
        "shot_plan": shot_plan,
        "summary": {
            "frames": total,
            "cameras": len(cameras),
            "total_markers": len(cuts),
            "total_shots": len(shot_plan),
            "frame_checks": covered,
            "failed": 0
        }
    }


def setup_episode_camera(scene, config):

    story = json.loads(
        config.story.read_text(encoding="utf-8-sig")
    )

    if (
        story.get("scene_mode") is True
        and len(story["scene_characters"]) == 1
    ):
        return setup_solo_scene_camera(
            scene, config, story
        )


    from unified_cinematic_camera_engine import (
        integrate_cinematic_cameras
    )

    from camera_report_validator import (
        validate_camera_report
    )

    report = setup_legacy_camera(scene, config)

    timeline = json.loads(
        (config.audio / "timeline.json").read_text(
            encoding="utf-8-sig"
        )
    )

    fps = scene.render.fps / scene.render.fps_base

    import os

    if os.getenv("TOONFORGE_PERSPECTIVE_CAMERA", "0") == "1":

        story = json.loads(
            (config.audio.parent / "story.json").read_text(
                encoding="utf-8-sig"
            )
        )

        dialogue = story["dialogue"]

        if len(dialogue) != len(timeline):
            raise RuntimeError("Story timeline count mismatch")

        for line, direction in zip(timeline, dialogue):

            if line["speaker"] != direction["speaker"]:
                raise RuntimeError("Story speaker mismatch")

            line["camera"] = direction.get("camera", "auto")
            line["action"] = direction.get("action", "talk")

    result = integrate_cinematic_cameras(
        scene,
        timeline,
        fps
    )

    cameras = result["cameras"]
    plan = result["shot_plan"]
    movements = result["motion_plan"]

    markers = sorted(
        (
            marker for marker in scene.timeline_markers
            if marker.camera
        ),
        key=lambda marker: marker.frame
    )

    perspective = all(
        camera.data.type == "PERSP"
        for camera in cameras.values()
    )

    report["camera_version"] = (
        "V5" if perspective else "V4"
    )

    report["summary"].update({
        "cameras": len(cameras),
        "total_markers": len(markers),
        "total_shots": len(plan),
        "dynamic_shots": len(movements),
        "static_shots": len(plan) - len(movements),
        "frame_checks": result["frame_checks"],
        "failed": 0
    })

    report["shot_plan"] = plan
    report["motion_plan"] = movements

    report["cuts"] = [
        {
            "name": marker.name,
            "frame": marker.frame,
            "camera": marker.camera.name
        }
        for marker in markers
    ]

    report["cameras"] = [
        {
            "name": camera.name,
            "location": list(camera.location),
            "rotation": list(camera.rotation_euler),
            "ortho_scale": camera.data.ortho_scale,
            "projection": camera.data.type,
            "lens": camera.data.lens
        }
        for camera in cameras.values()
    ]

    validate_camera_report(report)

    print("CAMERA VERSION:", report["camera_version"])
    print("CINEMATIC REPORT VALIDATION: PASSED")

    return report


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--episode",
        required=True
    )

    parser.add_argument(
        "--language",
        choices=["en", "hi"],
        default="en"
    )

    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1:]
        if "--" in sys.argv else []
    )

    config = ProductionConfig(
        episode_id=args.episode,
        language=args.language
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
