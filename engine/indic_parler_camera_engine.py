import bpy
import math
import json

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

TIMELINE = (
    ROOT / "outputs/universal_audio/story_hi_parler/timeline.json"
)


def create_camera(scene, name, target, offset, scale):

    data = bpy.data.cameras.new(name)
    camera = bpy.data.objects.new(name, data)

    scene.collection.objects.link(camera)

    camera.location = target + Vector(offset)

    camera.rotation_euler = (
        target - camera.location
    ).to_track_quat("-Z", "Y").to_euler()

    data.type = "ORTHO"
    data.ortho_scale = scale
    data.clip_end = 1000

    return camera


def add_cut(scene, name, frame, camera):

    marker = scene.timeline_markers.new(
        name,
        frame=int(frame)
    )

    marker.camera = camera


def setup_production_camera(scene):

    dialogue = json.loads(
        TIMELINE.read_text(encoding="utf-8-sig")
    )

    fps = scene.render.fps / scene.render.fps_base

    scene.frame_set(scene.frame_start)
    bpy.context.view_layer.update()

    for marker in list(scene.timeline_markers):
        if marker.camera:
            scene.timeline_markers.remove(marker)

    heads = {}

    actors = sorted(
        obj.name.removesuffix("__Head_Motion_Controller")
        for obj in scene.objects
        if obj.name.endswith("__Head_Motion_Controller")
    )

    if not actors:
        raise RuntimeError("No scene characters found")

    for speaker in actors:

        name = f"{speaker}__Head_Motion_Controller"

        obj = bpy.data.objects.get(name)

        if obj is None:
            raise RuntimeError(
                f"Missing head controller: {name}"
            )

        heads[speaker] = (
            obj.matrix_world.translation.copy()
        )

    center = sum(
        heads.values(),
        Vector((0, 0, 0))
    ) / len(heads)

    vertical = (
        scene.render.resolution_y
        > scene.render.resolution_x
    )

    spread = (
        max(p.x for p in heads.values())
        - min(p.x for p in heads.values())
    )

    wide_scale = max(
        7.0,
        spread + 3.5
    )

    if vertical:
        required_width = spread + 3.2

        wide_scale = max(
            7.0,
            required_width * 16 / 9
        )

    wide_target = Vector((
        center.x,
        center.y,
        2.0
    ))

    wide = create_camera(
        scene,
        "Production_Wide",
        wide_target,
        (0, -14, 4.5),
        wide_scale
    )

    cameras = {}

    for speaker, head in heads.items():

        target = head - Vector((0, 0, 0.45))

        offset_x = (
            -0.8 if speaker == "A" else 0.8
        )

        cameras[speaker] = create_camera(
            scene,
            f"Production_Close_{speaker}",
            target,
            (offset_x, -8, 0.25),
            4.8 if vertical else 5.5
        )

        print(
            "CAMERA CREATED:",
            speaker,
            tuple(round(v, 3) for v in head)
        )

    scene.camera = wide

    add_cut(
        scene,
        "Establishing",
        scene.frame_start,
        wide
    )

    cuts = 0

    for index, line in enumerate(dialogue):

        speaker = line["speaker"]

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

        add_cut(
            scene,
            f"Dialogue_{index}_{speaker}",
            start,
            cameras[speaker]
        )

        cuts += 1

        print(
            "CAMERA CUT:",
            speaker,
            "START:", start,
            "END:", end
        )

    scene.frame_set(scene.frame_start)
    scene.camera = wide

    print("=" * 60)
    print("PRODUCTION CAMERA SUMMARY")
    print("CHARACTERS:", len(heads))
    print("CAMERAS:", len(cameras) + 1)
    print("DIALOGUE CUTS:", cuts)
    print("VERTICAL:", vertical)
    print("TOONFORGE PRODUCTION CAMERA SUCCESS")