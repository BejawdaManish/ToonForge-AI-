import bpy
import sys
import json

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from adaptive_camera_framing import adaptive_closeup

from intelligent_shot_engine import build_shot_plan

from cinematic_shot_camera_engine import (
    create_shot_cameras,
    apply_shot_plan
)

episode = ROOT / "outputs/episodes/005"

source = episode / "scenes/classroom.blend"

output = ROOT / "outputs/phase12_cinematic_shots"

output.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=str(source))

scene = bpy.context.scene

timeline = json.loads(
    (episode / "audio/timeline.json").read_text(
        encoding="utf-8-sig"
    )
)

fps = scene.render.fps / scene.render.fps_base

scene.frame_set(scene.frame_start)

bpy.context.view_layer.update()

for speaker in ("A", "B"):
    adaptive_closeup(scene, speaker)

plan = build_shot_plan(
    timeline,
    fps,
    scene.frame_start,
    scene.frame_end
)

cameras = create_shot_cameras(scene)

apply_shot_plan(scene, plan, cameras)

checks = 0

for shot in plan:

    expected = cameras[
        (shot["shot_type"], shot["speaker"])
    ]

    for frame in range(
        shot["frame"],
        shot["end_frame"] + 1
    ):

        scene.frame_set(frame)

        assert scene.camera == expected, (
            f"Camera mismatch at frame {frame}"
        )

        checks += 1

assert checks == 583
assert len(cameras) == 7
assert len(plan) == 10

scene.render.resolution_percentage = 50
scene.render.image_settings.file_format = "PNG"

previews = [
    ("medium_A", 45),
    ("close_A", 210),
    ("reaction_B", 258),
    ("close_B", 510),
    ("reaction_A", 575)
]

for name, frame in previews:

    scene.frame_set(frame)

    bpy.context.view_layer.update()

    scene.render.filepath = str(
        output / f"{name}.png"
    )

    bpy.ops.render.render(write_still=True)

    print(
        "PREVIEW:", name,
        "| FRAME:", frame,
        "| CAMERA:", scene.camera.name
    )

(output / "shot_plan.json").write_text(
    json.dumps(plan, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("TOTAL CAMERAS:", len(cameras))
print("TOTAL SHOTS:", len(plan))
print("FRAME CHECKS:", checks)
print("PREVIEW IMAGES:", len(previews))
print("FAILED: 0")
print("PRODUCTION FILES MODIFIED: 0")
print("TOONFORGE CINEMATIC SHOT TEST SUCCESS")
