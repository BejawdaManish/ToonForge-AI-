
import bpy
import math
import json
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
TIMELINE = ROOT / "outputs/conversation_audio/timeline.json"


def create_camera(scene, name, location, target, scale):
    data = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, data)
    scene.collection.objects.link(cam)

    cam.location = location
    cam.rotation_euler = (
        Vector(target) - cam.location
    ).to_track_quat("-Z", "Y").to_euler()

    data.type = "ORTHO"
    data.ortho_scale = scale
    data.clip_end = 1000

    return cam


def head_position(prefix):
    rig = bpy.data.objects[f"{prefix}_ToonForge_Rig"]
    bone = rig.pose.bones["Head"]

    return rig.matrix_world @ bone.head


def add_cut(scene, name, frame, camera):
    marker = scene.timeline_markers.new(
        name, frame=int(frame)
    )
    marker.camera = camera


def animate_zoom(camera, start, end, scale):
    base_location = camera.location.copy()

    camera.location = base_location
    camera.keyframe_insert(
        data_path="location", frame=start
    )

    camera.data.ortho_scale = scale
    camera.data.keyframe_insert(
        data_path="ortho_scale", frame=start
    )

    camera.location = base_location + Vector(
        (0.06, 0, 0.04)
    )

    camera.keyframe_insert(
        data_path="location", frame=end
    )

    camera.data.ortho_scale = scale * 0.95

    camera.data.keyframe_insert(
        data_path="ortho_scale", frame=end
    )

    camera.location = base_location


def setup_cinematic_camera(scene):

    if not TIMELINE.exists():
        raise FileNotFoundError(
            "Dialogue timeline missing. "
            "Run conversation_engine.py first."
        )

    dialogue = json.loads(
        TIMELINE.read_text(encoding="utf-8")
    )

    fps = scene.render.fps / scene.render.fps_base

    scene.frame_set(scene.frame_start)

    a = head_position("A")
    b = head_position("B")

    vertical = (
        scene.render.resolution_y >
        scene.render.resolution_x
    )

    close_scale = 4.5 if vertical else 3.8
    reaction_scale = 5.0 if vertical else 4.0

    # Remove old camera markers.
    for marker in list(scene.timeline_markers):
        if marker.camera:
            scene.timeline_markers.remove(marker)

    # Remove previous cinematic cameras.
    for obj in list(scene.objects):
        if (
            obj.type == "CAMERA"
            and obj.name.startswith("TF_Cam_")
        ):
            bpy.data.objects.remove(
                obj, do_unlink=True
            )

    # Wide establishing camera.
    wide = create_camera(
        scene,
        "TF_Cam_Wide",
        (0, -13, 3.6),
        (0, 1, 2.25),
        9.5 if vertical else 10.0
    )

    # Individual speaker cameras.
    cameras = {}

    for speaker, head, offset in [
        ("A", a, -0.35),
        ("B", b, 0.35)
    ]:
        target = head + Vector((0, 0, 0.15))

        cameras[speaker] = create_camera(
            scene,
            f"TF_Cam_Close_{speaker}",
            target + Vector((offset, -8, 0.25)),
            target,
            close_scale
        )

    # Reaction camera.
    reaction_target = b + Vector((0, 0, 0.45))

    reaction = create_camera(
        scene,
        "TF_Cam_Reaction",
        reaction_target + Vector((0.2, -7, 0.1)),
        reaction_target,
        reaction_scale
    )

    scene.camera = wide

    add_cut(
        scene,
        "Establishing Shot",
        scene.frame_start,
        wide
    )

    # Automatic dialogue-based camera switching.
    for i, line in enumerate(dialogue):

        speaker = line["speaker"]

        start = (
            math.ceil(line["start"] * fps)
            + scene.frame_start
        )

        end = (
            math.ceil(line["end"] * fps)
            + scene.frame_start - 1
        )

        end = min(end, scene.frame_end)

        # Preserve the opening wide shot.
        if i == 0:
            start = max(
                start,
                scene.frame_start + 15
            )

        if end <= start:
            continue

        camera = cameras[speaker]

        add_cut(
            scene,
            f"Dialogue_{i}_{speaker}",
            start,
            camera
        )

        animate_zoom(
            camera,
            start,
            end,
            close_scale
        )

        print(
            f"CAMERA CUT: {speaker} "
            f"frames {start}-{end}"
        )

    # Final reaction shot.
    if dialogue and dialogue[-1]["speaker"] == "A":

        reaction_start = (
            math.ceil(dialogue[-1]["end"] * fps)
            + scene.frame_start
        )

        if reaction_start < scene.frame_end:

            add_cut(
                scene,
                "Final Reaction",
                reaction_start,
                reaction
            )

            print(
                "REACTION CUT:",
                reaction_start
            )

    print(
        "REACTION CAMERA SCALE:",
        reaction.data.ortho_scale
    )

    print(
        "REACTION CAMERA LOCATION:",
        reaction.location
    )

    scene.frame_set(scene.frame_start)
    scene.camera = wide

    print("TOONFORGE CINEMATIC CAMERA SUCCESS")
